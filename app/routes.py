import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session, joinedload

from . import export
from .comparison import compare_prices
from .data import comparison_summary, get_asset, get_assets_list, get_events_list, resolve_comparison_refs
from .database import ISOLATION_LEVELS, db_with_isolation, get_db
from .models import Comparison, User
from .schemas import CompareRequest, CompareResult, ComparisonSummary, SaveRequest, Token, UserCreate, UserOut
from .security import create_token, get_current_user, hash_password, verify_password

router = APIRouter()


# --- auth ---

@router.post("/auth/register", response_model=UserOut)
def register(data: UserCreate, db: Session = Depends(get_db)):
    if db.query(User).filter(User.username == data.username).first():
        raise HTTPException(status_code=400, detail="Uzytkownik juz istnieje")
    user = User(username=data.username, hashed_password=hash_password(data.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/auth/login", response_model=Token)
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == form.username).first()
    if not user or not verify_password(form.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Bledny login lub haslo")
    return Token(access_token=create_token(user.username))


@router.get("/auth/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


# --- slowniki ---

@router.get("/assets")
def assets(db: Session = Depends(get_db)):
    return get_assets_list(db)


@router.get("/events")
def events(db: Session = Depends(get_db)):
    return get_events_list(db)


@router.get("/isolation-levels")
def isolation_levels():
    return ISOLATION_LEVELS


# --- porownanie ---

@router.post("/compare", response_model=CompareResult)
async def compare(
    req: CompareRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    asset = get_asset(db, req.asset)
    if not asset:
        raise HTTPException(status_code=422, detail=f"Nieznany asset: {req.asset}")
    req.symbol = asset["symbol"]
    try:
        return await compare_prices(req, db)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))


@router.post("/export/json")
def export_json(result: CompareResult, user: User = Depends(get_current_user)):
    return Response(
        content=export.to_json(result),
        media_type="application/json",
        headers={"Content-Disposition": "attachment; filename=comparison.json"},
    )


@router.post("/export/xml")
def export_xml(result: CompareResult, user: User = Depends(get_current_user)):
    return Response(
        content=export.to_xml(result),
        media_type="application/xml",
        headers={"Content-Disposition": "attachment; filename=comparison.xml"},
    )


@router.post("/save", response_model=ComparisonSummary)
def save(payload: SaveRequest, user: User = Depends(get_current_user)):
    result = payload.result
    level = payload.isolation_level.upper()

    with db_with_isolation(level) as session:
        asset_row, event_row = resolve_comparison_refs(session, result)
        row = Comparison(
            owner_id=user.id,
            asset_id=asset_row.id if asset_row else None,
            event_id=event_row.id if event_row else None,
            interval=result.interval,
            start_date=result.start_date,
            end_date=result.end_date,
            payload=json.dumps(result.model_dump(), ensure_ascii=False),
            isolation_level=level,
        )
        session.add(row)
        session.flush()
        row.asset = asset_row
        row.event = event_row
        return comparison_summary(row)


@router.get("/comparisons", response_model=list[ComparisonSummary])
def list_comparisons(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(Comparison)
        .options(joinedload(Comparison.asset), joinedload(Comparison.event))
        .filter(Comparison.owner_id == user.id)
        .order_by(Comparison.created_at.desc())
        .all()
    )
    return [comparison_summary(row) for row in rows]


@router.get("/comparisons/{comparison_id}", response_model=CompareResult)
def get_comparison(comparison_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = (
        db.query(Comparison)
        .filter(Comparison.id == comparison_id, Comparison.owner_id == user.id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Nie znaleziono")
    return CompareResult(**json.loads(row.payload))
