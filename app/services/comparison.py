from datetime import date, datetime, time, timedelta, timezone

from ..schemas import (
    CompareRequest,
    CompareResult,
    ComparisonStats,
    PricePoint,
)
from . import clients, events


def _to_ms(d: date, end_of_day: bool = False) -> int:
    t = time(23, 59, 59) if end_of_day else time(0, 0, 0)
    dt = datetime.combine(d, t, tzinfo=timezone.utc)
    return int(dt.timestamp() * 1000)


def resolve_range(req: CompareRequest) -> tuple[date, date, str | None]:
    """Ustala zakres dat na podstawie jawnych dat lub wybranego wydarzenia."""
    if req.event_id:
        event = events.get_event(req.event_id)
        if event is None:
            raise ValueError(f"Nieznane wydarzenie: {req.event_id}")
        center: date = event["date"]
        start = center - timedelta(days=req.window_days)
        end = center + timedelta(days=req.window_days)
        return start, end, event["label"]

    if req.start_date and req.end_date:
        if req.start_date > req.end_date:
            raise ValueError("start_date nie moze byc pozniejsze niz end_date")
        return req.start_date, req.end_date, None

    raise ValueError(
        "Podaj albo (start_date i end_date), albo event_id z window_days."
    )


def _avg(values: list[float]) -> float | None:
    return round(sum(values) / len(values), 6) if values else None


async def build_comparison(req: CompareRequest) -> CompareResult:
    start, end, label = resolve_range(req)
    start_ms = _to_ms(start)
    end_ms = _to_ms(end, end_of_day=True)

    coincap = await clients.fetch_coincap_history(req.asset, req.interval, start_ms, end_ms)
    binance = await clients.fetch_binance_history(req.symbol, req.interval, start_ms, end_ms)

    keys = sorted(set(coincap) | set(binance))

    series: list[PricePoint] = []
    abs_diffs: list[float] = []
    pct_diffs: list[float] = []
    coincap_vals: list[float] = []
    binance_vals: list[float] = []
    matched = 0

    for key in keys:
        cc = coincap.get(key)
        bn = binance.get(key)
        abs_diff = pct_diff = None
        if cc is not None and bn is not None:
            matched += 1
            abs_diff = round(abs(cc - bn), 6)
            base = (cc + bn) / 2
            pct_diff = round((abs_diff / base) * 100, 4) if base else None
            abs_diffs.append(abs_diff)
            if pct_diff is not None:
                pct_diffs.append(pct_diff)
        if cc is not None:
            coincap_vals.append(cc)
        if bn is not None:
            binance_vals.append(bn)

        series.append(
            PricePoint(
                timestamp=key,
                coincap_price=cc,
                binance_price=bn,
                abs_diff=abs_diff,
                pct_diff=pct_diff,
            )
        )

    stats = ComparisonStats(
        points=len(keys),
        matched_points=matched,
        avg_abs_diff=_avg(abs_diffs),
        avg_pct_diff=_avg(pct_diffs),
        max_abs_diff=round(max(abs_diffs), 6) if abs_diffs else None,
        coincap_avg=_avg(coincap_vals),
        binance_avg=_avg(binance_vals),
    )

    return CompareResult(
        asset=req.asset,
        symbol=req.symbol,
        interval=req.interval,
        start_date=start.isoformat(),
        end_date=end.isoformat(),
        event_label=label,
        stats=stats,
        series=series,
    )
