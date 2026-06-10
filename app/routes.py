import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from . import export
from .comparison import compare_prices
from .data import ASSETS, get_asset, get_events_list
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
def assets():
    return ASSETS


@router.get("/events")
def events():
    return get_events_list()


@router.get("/isolation-levels")
def isolation_levels():
    return ISOLATION_LEVELS


# --- porownanie ---

@router.post("/compare", response_model=CompareResult)
async def compare(req: CompareRequest, user: User = Depends(get_current_user)):
    asset = get_asset(req.asset)
    if asset:
        req.symbol = asset["symbol"]
    try:
        return await compare_prices(req)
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
        row = Comparison(
            owner_id=user.id,
            asset=result.asset,
            symbol=result.symbol,
            interval=result.interval,
            start_date=result.start_date,
            end_date=result.end_date,
            event_label=result.event_label,
            payload=json.dumps(result.model_dump(), ensure_ascii=False),
            isolation_level=level,
        )
        session.add(row)
        session.flush()
        row_id = row.id
        created_at = row.created_at.isoformat() if row.created_at else ""

    return ComparisonSummary(
        id=row_id,
        asset=result.asset,
        symbol=result.symbol,
        interval=result.interval,
        start_date=result.start_date,
        end_date=result.end_date,
        event_label=result.event_label,
        isolation_level=level,
        created_at=created_at,
    )


@router.get("/comparisons", response_model=list[ComparisonSummary])
def list_comparisons(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(Comparison)
        .filter(Comparison.owner_id == user.id)
        .order_by(Comparison.created_at.desc())
        .all()
    )
    return [
        ComparisonSummary(
            id=r.id,
            asset=r.asset,
            symbol=r.symbol,
            interval=r.interval,
            start_date=r.start_date,
            end_date=r.end_date,
            event_label=r.event_label,
            isolation_level=r.isolation_level,
            created_at=r.created_at.isoformat() if r.created_at else "",
        )
        for r in rows
    ]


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
