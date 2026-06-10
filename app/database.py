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


def init_db():
    from . import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
