from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy.orm import Session

from . import clients
from .data import get_asset, get_event
from .schemas import CompareRequest, CompareResult, ComparisonStats, PricePoint


def date_to_ms(d, end_of_day=False):
    t = time(23, 59, 59) if end_of_day else time(0, 0, 0)
    dt = datetime.combine(d, t, tzinfo=timezone.utc)
    return int(dt.timestamp() * 1000)


def get_date_range(req, db: Session):
    if req.event_id:
        event = get_event(db, req.event_id)
        if not event:
            raise ValueError(f"Nieznane wydarzenie: {req.event_id}")
        center = date.fromisoformat(event["date"])
        return (
            center - timedelta(days=req.window_days),
            center + timedelta(days=req.window_days),
            event["label"],
        )

    if req.start_date and req.end_date:
        if req.start_date > req.end_date:
            raise ValueError("Data poczatkowa nie moze byc pozniejsza niz koncowa")
        return req.start_date, req.end_date, None

    raise ValueError("Podaj zakres dat albo wydarzenie")


def average(values):
    if not values:
        return None
    return round(sum(values) / len(values), 6)


def same_price(cc, bn):
    return round(cc, 4) == round(bn, 4)


async def compare_prices(req, db: Session):
    start, end, label = get_date_range(req, db)
    start_ms = date_to_ms(start)
    end_ms = date_to_ms(end, end_of_day=True)

    coincap = await clients.fetch_coincap(req.asset, req.interval, start_ms, end_ms)
    binance = await clients.fetch_binance(req.symbol, req.interval, start_ms, end_ms)

    if not coincap and not binance:
        asset_info = get_asset(db, req.asset)
        name = asset_info["name"] if asset_info else req.asset
        raise ValueError(f"Brak danych w tym okresie czasu dla {name}")

    all_keys = sorted(set(coincap.keys()) | set(binance.keys()))

    series = []
    abs_diffs = []
    pct_diffs = []
    cc_vals = []
    bn_vals = []
    matched = 0
    both_count = 0
    min_abs_diff = None
    min_abs_diff_date = None
    max_abs_diff = None
    max_abs_diff_date = None
    max_pct_diff = None
    max_pct_diff_date = None

    for key in all_keys:
        cc = coincap.get(key)
        bn = binance.get(key)
        abs_diff = None
        pct_diff = None

        if cc is not None and bn is not None:
            both_count += 1
            abs_diff = round(abs(cc - bn), 6)
            mid = (cc + bn) / 2
            pct_diff = round(abs_diff / mid * 100, 4) if mid else None
            abs_diffs.append(abs_diff)
            if pct_diff is not None:
                pct_diffs.append(pct_diff)

            if same_price(cc, bn):
                matched += 1

            if min_abs_diff is None or abs_diff < min_abs_diff:
                min_abs_diff = abs_diff
                min_abs_diff_date = key
            if max_abs_diff is None or abs_diff > max_abs_diff:
                max_abs_diff = abs_diff
                max_abs_diff_date = key
            if pct_diff is not None and (max_pct_diff is None or pct_diff > max_pct_diff):
                max_pct_diff = pct_diff
                max_pct_diff_date = key

        if cc is not None:
            cc_vals.append(cc)
        if bn is not None:
            bn_vals.append(bn)

        series.append(PricePoint(
            timestamp=key,
            coincap_price=cc,
            binance_price=bn,
            abs_diff=abs_diff,
            pct_diff=pct_diff,
        ))

    stats = ComparisonStats(
        points=len(all_keys),
        matched_points=matched,
        match_rate_pct=round(matched / both_count * 100, 2) if both_count else None,
        avg_abs_diff=average(abs_diffs),
        avg_pct_diff=average(pct_diffs),
        min_abs_diff=min_abs_diff,
        min_abs_diff_date=min_abs_diff_date,
        max_abs_diff=max_abs_diff,
        max_abs_diff_date=max_abs_diff_date,
        max_pct_diff=max_pct_diff,
        max_pct_diff_date=max_pct_diff_date,
        coincap_avg=average(cc_vals),
        binance_avg=average(bn_vals),
    )

    return CompareResult(
        asset=req.asset,
        symbol=req.symbol,
        interval=req.interval,
        start_date=start.isoformat(),
        end_date=end.isoformat(),
        event_id=req.event_id,
        event_label=label,
        stats=stats,
        series=series,
    )
