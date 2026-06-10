"""Prosty test czy aplikacja dziala (Binance na zywo, CoinCap zamockowany)."""
import asyncio
import json

from app.database import db_with_isolation, init_db
from app.models import Comparison, User
from app.schemas import CompareRequest
from app.security import hash_password
from app import clients, comparison, export


async def fake_coincap(asset, interval, start_ms, end_ms):
    binance = await clients.fetch_binance("BTCUSDT", interval, start_ms, end_ms)
    return {k: round(v * 1.001, 2) for k, v in binance.items()}


async def main():
    init_db()

    print("Binance...")
    bn = await clients.fetch_binance("BTCUSDT", "d1", 1667779200000, 1668384000000)
    print(f"  {len(bn)} swiec")
    assert bn

    print("Porownanie...")
    clients.fetch_coincap = fake_coincap
    req = CompareRequest(asset="bitcoin", symbol="BTCUSDT", interval="d1", event_id="ftx_collapse", window_days=7)
    result = await comparison.compare_prices(req)
    print(f"  punkty: {result.stats.points}, wspolne: {result.stats.matched_points}")

    print("Eksport...")
    json.loads(export.to_json(result))
    assert "<comparison" in export.to_xml(result)
    print("  JSON i XML OK")

    print("Baza...")
    with db_with_isolation("READ COMMITTED") as s:
        user = User(username="smoke", hashed_password=hash_password("x"))
        s.add(user)
        s.flush()
        uid = user.id

    with db_with_isolation("SERIALIZABLE") as s:
        s.add(Comparison(
            owner_id=uid, asset="bitcoin", symbol="BTCUSDT", interval="d1",
            start_date=result.start_date, end_date=result.end_date,
            event_label=result.event_label,
            payload=json.dumps(result.model_dump()),
            isolation_level="SERIALIZABLE",
        ))

    print("WSZYSTKO OK")


if __name__ == "__main__":
    asyncio.run(main())
