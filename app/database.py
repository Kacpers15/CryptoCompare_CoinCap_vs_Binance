from contextlib import contextmanager

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from .config import DATABASE_URL

ISOLATION_LEVELS = [
    "READ UNCOMMITTED",
    "READ COMMITTED",
    "REPEATABLE READ",
    "SERIALIZABLE",
]

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def db_with_isolation(level):
    level = level.upper()
    if level not in ISOLATION_LEVELS:
        raise ValueError(f"Zly poziom izolacji: {level}")

    conn = engine.connect().execution_options(isolation_level=level)
    session = SessionLocal(bind=conn)
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
        conn.close()


def seed_reference_data():
    from .models import Asset, Event
    from .seed_data import ASSETS, EVENTS

    session = SessionLocal()
    try:
        if session.query(Asset).count() == 0:
            for row in ASSETS:
                session.add(
                    Asset(
                        coincap_id=row["id"],
                        binance_symbol=row["symbol"],
                        name=row["name"],
                    )
                )
        if session.query(Event).count() == 0:
            for key, row in EVENTS.items():
                session.add(
                    Event(
                        event_key=key,
                        label=row["label"],
                        event_date=row["date"],
                    )
                )
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def init_db():
    from . import models
    Base.metadata.create_all(bind=engine)
    seed_reference_data()
