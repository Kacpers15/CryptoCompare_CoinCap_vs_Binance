from datetime import date
from typing import Optional

from pydantic import BaseModel, Field


# ---------- Auth ----------
class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=4, max_length=128)


class UserOut(BaseModel):
    id: int
    username: str

    model_config = {"from_attributes": True}


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ---------- Porownanie ----------
class CompareRequest(BaseModel):
    asset: str = Field(default="bitcoin", description="Identyfikator CoinCap, np. 'bitcoin'")
    symbol: str = Field(default="BTCUSDT", description="Symbol pary na Binance, np. 'BTCUSDT'")
    interval: str = Field(default="d1", description="Interwal CoinCap (m1..d1); mapowany na Binance")

    # Opcja 1: jawny zakres dat
    start_date: Optional[date] = None
    end_date: Optional[date] = None

    # Opcja 2: wydarzenie +- okno dni
    event_id: Optional[str] = None
    window_days: int = Field(default=7, ge=1, le=60)


class PricePoint(BaseModel):
    timestamp: str
    coincap_price: Optional[float] = None
    binance_price: Optional[float] = None
    abs_diff: Optional[float] = None
    pct_diff: Optional[float] = None


class ComparisonStats(BaseModel):
    points: int
    matched_points: int
    avg_abs_diff: Optional[float] = None
    avg_pct_diff: Optional[float] = None
    max_abs_diff: Optional[float] = None
    coincap_avg: Optional[float] = None
    binance_avg: Optional[float] = None


class CompareResult(BaseModel):
    asset: str
    symbol: str
    interval: str
    start_date: str
    end_date: str
    event_label: Optional[str] = None
    stats: ComparisonStats
    series: list[PricePoint]


class SaveRequest(BaseModel):
    result: CompareResult
    isolation_level: str = Field(
        default="READ COMMITTED",
        description="READ UNCOMMITTED | READ COMMITTED | REPEATABLE READ | SERIALIZABLE",
    )


class ComparisonSummary(BaseModel):
    id: int
    asset: str
    symbol: str
    interval: str
    start_date: str
    end_date: str
    event_label: Optional[str]
    isolation_level: str
    created_at: str
