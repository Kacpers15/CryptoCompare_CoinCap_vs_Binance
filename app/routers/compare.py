import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import ISOLATION_LEVELS, get_db, session_with_isolation
from ..deps import get_current_user
from ..models import Comparison, User
from ..schemas import (
    CompareRequest,
    CompareResult,
    ComparisonSummary,
    SaveRequest,
)
from ..services import assets, clients, comparison, events, exporter

router = APIRouter(tags=["compare"])


@router.get("/assets")
def get_assets() -> list[dict]:
    """Predefiniowana lista kryptowalut (mapowanie CoinCap id <-> Binance symbol)."""
    return assets.list_assets()


@router.get("/events")
def get_events() -> list[dict]:
    """Lista predefiniowanych wydarzen, wokol ktorych mozna zbudowac okno czasowe."""
    return events.list_events()


@router.get("/isolation-levels")
def get_isolation_levels() -> list[str]:
    return list(ISOLATION_LEVELS)


@router.post("/compare", response_model=CompareResult)
async def compare(
    req: CompareRequest,
    _: User = Depends(get_current_user),
) -> CompareResult:
    # Jesli aktywo pochodzi z predefiniowanej listy, wymus poprawny symbol Binance.
    known = assets.get_asset(req.asset)
    if known:
        req.symbol = known["symbol"]
    try:
        return await comparison.build_comparison(req)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except (clients.CoinCapError, clients.BinanceError) as exc:
        raise HTTPException(status_code=502, detail=str(exc))


@router.post("/export/json")
async def export_json(result: CompareResult, _: User = Depends(get_current_user)) -> Response:
    content = exporter.to_json(result)
    return Response(
        content=content,
        media_type="application/json",
        headers={"Content-Disposition": "attachment; filename=comparison.json"},
    )


@router.post("/export/xml")
async def export_xml(result: CompareResult, _: User = Depends(get_current_user)) -> Response:
    content = exporter.to_xml(result)
    return Response(
        content=content,
        media_type="application/xml",
        headers={"Content-Disposition": "attachment; filename=comparison.xml"},
    )


@router.post("/save", response_model=ComparisonSummary)
async def save_to_db(
    payload: SaveRequest,
    current_user: User = Depends(get_current_user),
) -> ComparisonSummary:
    """Zapis wyniku do bazy danych przez ORM na wybranym poziomie izolacji."""
    result = payload.result
    try:
        with session_with_isolation(payload.isolation_level) as session:
            record = Comparison(
                owner_id=current_user.id,
                asset=result.asset,
                symbol=result.symbol,
                interval=result.interval,
                start_date=result.start_date,
                end_date=result.end_date,
                event_label=result.event_label,
                payload=json.dumps(result.model_dump(), ensure_ascii=False),
                isolation_level=payload.isolation_level.upper(),
            )
            session.add(record)
            session.flush()
            summary = ComparisonSummary(
                id=record.id,
                asset=record.asset,
                symbol=record.symbol,
                interval=record.interval,
                start_date=record.start_date,
                end_date=record.end_date,
                event_label=record.event_label,
                isolation_level=record.isolation_level,
                created_at="",
            )
        return summary
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@router.get("/comparisons", response_model=list[ComparisonSummary])
def list_comparisons(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ComparisonSummary]:
    rows = db.scalars(
        select(Comparison)
        .where(Comparison.owner_id == current_user.id)
        .order_by(Comparison.created_at.desc())
    ).all()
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
def get_comparison(
    comparison_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CompareResult:
    record = db.scalar(
        select(Comparison).where(
            Comparison.id == comparison_id,
            Comparison.owner_id == current_user.id,
        )
    )
    if record is None:
        raise HTTPException(status_code=404, detail="Nie znaleziono porownania")
    return CompareResult(**json.loads(record.payload))
