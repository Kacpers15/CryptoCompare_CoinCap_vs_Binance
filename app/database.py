from contextlib import contextmanager
from typing import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from .config import get_settings

settings = get_settings()

# Poziomy izolacji transakcji obslugiwane przez SQLAlchemy.
# Uwaga: SQLite realnie wspiera tylko SERIALIZABLE oraz READ UNCOMMITTED,
# natomiast PostgreSQL wspiera wszystkie cztery (patrz README).
ISOLATION_LEVELS = (
    "READ UNCOMMITTED",
    "READ COMMITTED",
    "REPEATABLE READ",
    "SERIALIZABLE",
)

_connect_args = {}
if settings.database_url.startswith("sqlite"):
    # Pozwala uzywac polaczenia w wielu watkach (uvicorn).
    _connect_args = {"check_same_thread": False}

engine = create_engine(
    settings.database_url,
    connect_args=_connect_args,
    echo=False,
    future=True,
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

# Poziomy izolacji faktycznie obslugiwane przez dany dialekt bazy.
# SQLite realnie wspiera tylko READ UNCOMMITTED i SERIALIZABLE,
# wiec pozostale poziomy mapujemy na najblizszy obslugiwany (SERIALIZABLE).
_SUPPORTED_BY_DIALECT = {
    "sqlite": {"READ UNCOMMITTED", "SERIALIZABLE"},
}


def effective_isolation_level(requested: str) -> str:
    """Zwraca poziom faktycznie ustawiany na polaczeniu dla danego backendu."""
    supported = _SUPPORTED_BY_DIALECT.get(engine.dialect.name)
    if supported is None or requested in supported:
        return requested
    # Najbezpieczniejszy fallback: SERIALIZABLE.
    return "SERIALIZABLE"


class Base(DeclarativeBase):
    pass


def get_db() -> Iterator[Session]:
    """Zaleznosc FastAPI dostarczajaca sesje bazodanowa."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def session_with_isolation(isolation_level: str) -> Iterator[Session]:
    """Tworzy sesje, ktora wykonuje transakcje na wskazanym poziomie izolacji.

    Poziom izolacji jest ustawiany na poziomie polaczenia przez
    `execution_options(isolation_level=...)`, dzieki czemu mozemy w sposob
    kontrolowany demonstrowac roznice miedzy READ UNCOMMITTED, READ COMMITTED,
    REPEATABLE READ i SERIALIZABLE.
    """
    level = isolation_level.upper()
    if level not in ISOLATION_LEVELS:
        raise ValueError(
            f"Nieobslugiwany poziom izolacji: {isolation_level}. "
            f"Dozwolone: {', '.join(ISOLATION_LEVELS)}"
        )

    connection = engine.connect().execution_options(
        isolation_level=effective_isolation_level(level)
    )
    session = Session(bind=connection, future=True)
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
        connection.close()


def init_db() -> None:
    """Tworzy tabele na podstawie modeli ORM."""
    from . import models  # noqa: F401  (rejestracja modeli)

    Base.metadata.create_all(bind=engine)
