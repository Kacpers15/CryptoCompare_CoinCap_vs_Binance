from datetime import date
from typing import Optional

from pydantic import BaseModel


class UserCreate(BaseModel):
    username: str
    password: str


class UserOut(BaseModel):
    id: int
    username: str

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class CompareRequest(BaseModel):
    asset: str = "bitcoin"
    symbol: str = "BTCUSDT"
    interval: str = "d1"
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    event_id: Optional[str] = None
    window_days: int = 7


class PricePoint(BaseModel):
    timestamp: str
    coincap_price: Optional[float] = None
    binance_price: Optional[float] = None
    abs_diff: Optional[float] = None
    pct_diff: Optional[float] = None


class ComparisonStats(BaseModel):
    points: int
    matched_points: int
    match_rate_pct: Optional[float] = None
    avg_abs_diff: Optional[float] = None
    avg_pct_diff: Optional[float] = None
    min_abs_diff: Optional[float] = None
    min_abs_diff_date: Optional[str] = None
    max_abs_diff: Optional[float] = None
    max_abs_diff_date: Optional[str] = None
    max_pct_diff: Optional[float] = None
    max_pct_diff_date: Optional[str] = None
    coincap_avg: Optional[float] = None
    binance_avg: Optional[float] = None


class CompareResult(BaseModel):
    asset: str
    symbol: str
    interval: str
    start_date: str
    end_date: str
    event_id: Optional[str] = None
    event_label: Optional[str] = None
    stats: ComparisonStats
    series: list[PricePoint]


class SaveRequest(BaseModel):
    result: CompareResult
    isolation_level: str = "READ COMMITTED"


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
