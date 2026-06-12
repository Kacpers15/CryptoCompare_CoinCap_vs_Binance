import json

from sqlalchemy.orm import Session

from .models import Asset, Comparison, Event
from .schemas import CompareResult, ComparisonSummary


def asset_to_dict(row: Asset):
    return {"id": row.coincap_id, "symbol": row.binance_symbol, "name": row.name}


def event_to_dict(row: Event):
    return {"id": row.event_key, "label": row.label, "date": row.event_date.isoformat()}


def get_asset(db: Session, asset_id: str):
    row = db.query(Asset).filter(Asset.coincap_id == asset_id).first()
    return asset_to_dict(row) if row else None


def get_assets_list(db: Session):
    rows = db.query(Asset).order_by(Asset.name).all()
    return [asset_to_dict(row) for row in rows]


def get_event(db: Session, event_key: str):
    row = db.query(Event).filter(Event.event_key == event_key).first()
    return event_to_dict(row) if row else None


def get_events_list(db: Session):
    rows = db.query(Event).order_by(Event.event_date).all()
    return [event_to_dict(row) for row in rows]


def resolve_comparison_refs(db: Session, result: CompareResult):
    asset_row = db.query(Asset).filter(Asset.coincap_id == result.asset).first()
    event_row = None
    if result.event_id:
        event_row = db.query(Event).filter(Event.event_key == result.event_id).first()
    return asset_row, event_row


def comparison_summary(row: Comparison) -> ComparisonSummary:
    if row is None:
        raise ValueError("Brak zapisanego porownania")

    payload = json.loads(row.payload)
    if row.asset:
        asset = row.asset.coincap_id
        symbol = row.asset.binance_symbol
    else:
        asset = payload["asset"]
        symbol = payload["symbol"]

    event_label = row.event.label if row.event else payload.get("event_label")

    return ComparisonSummary(
        id=row.id,
        asset=asset,
        symbol=symbol,
        interval=row.interval,
        start_date=row.start_date,
        end_date=row.end_date,
        event_label=event_label,
        isolation_level=row.isolation_level,
        created_at=row.created_at.isoformat() if row.created_at else "",
    )
