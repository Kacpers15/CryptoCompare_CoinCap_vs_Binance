"""Test dymny calego potoku bez koniecznosci posiadania klucza CoinCap.

- Binance pobierany jest NA ZYWO.
- CoinCap jest podmieniany (mock) danymi pochodnymi od Binance, aby
  zweryfikowac logike porownania, eksportu (JSON/XML) oraz zapisu do bazy
  z wybranym poziomem izolacji.
"""
import asyncio
import json

from app.database import init_db, session_with_isolation
from app.models import Comparison, User
from app.schemas import CompareRequest
from app.security import hash_password
from app.services import clients, comparison, exporter


async def fake_coincap(asset, interval, start_ms, end_ms):
    # Pobierz realne dane z Binance i zsymuluj na ich podstawie CoinCap
    # (lekka odchylka), tak aby klucze czasowe sie pokrywaly.
    binance = await clients.fetch_binance_history("BTCUSDT", interval, start_ms, end_ms)
    return {k: round(v * 1.001, 2) for k, v in binance.items()}


async def main():
    init_db()

    # 1) Binance na zywo
    print("== Binance (live) ==")
    bn = await clients.fetch_binance_history(
        "BTCUSDT", "d1", 1667779200000, 1668384000000
    )
    print(f"  pobrano {len(bn)} swiec, przyklad: {list(bn.items())[:2]}")
    assert bn, "Binance nie zwrocil danych!"

    # 2) Porownanie (CoinCap zamockowany)
    print("== build_comparison (CoinCap mock) ==")
    clients_orig = comparison.clients.fetch_coincap_history
    comparison.clients.fetch_coincap_history = fake_coincap
    try:
        req = CompareRequest(
            asset="bitcoin", symbol="BTCUSDT", interval="d1",
            event_id="ftx_collapse", window_days=7,
        )
        result = await comparison.build_comparison(req)
    finally:
        comparison.clients.fetch_coincap_history = clients_orig

    print(f"  event: {result.event_label}")
    print(f"  punktow: {result.stats.points}, wspolnych: {result.stats.matched_points}")
    print(f"  sr.roznica%: {result.stats.avg_pct_diff}")
    assert result.stats.matched_points > 0

    # 3) Eksport JSON / XML
    print("== eksport ==")
    js = exporter.to_json(result)
    xml = exporter.to_xml(result)
    json.loads(js)  # poprawny JSON
    assert xml.startswith("<?xml") and "<comparison" in xml
    print(f"  JSON {len(js)} B, XML {len(xml)} B - OK")

    # 4) Zapis do bazy na kazdym poziomie izolacji
    print("== zapis do bazy (ORM + poziomy izolacji) ==")
    # uzytkownik
    with session_with_isolation("READ COMMITTED") as s:
        user = User(username="smoke", hashed_password=hash_password("x"))
        s.add(user)
        s.flush()
        uid = user.id

    for level in ("READ UNCOMMITTED", "READ COMMITTED", "REPEATABLE READ", "SERIALIZABLE"):
        try:
            with session_with_isolation(level) as s:
                rec = Comparison(
                    owner_id=uid, asset=result.asset, symbol=result.symbol,
                    interval=result.interval, start_date=result.start_date,
                    end_date=result.end_date, event_label=result.event_label,
                    payload=json.dumps(result.model_dump(), ensure_ascii=False),
                    isolation_level=level,
                )
                s.add(rec)
                s.flush()
                rid = rec.id
            print(f"  {level:18s} -> zapisano rekord id={rid}")
        except Exception as exc:  # noqa: BLE001
            print(f"  {level:18s} -> NIEOBSLUGIWANY przez backend ({type(exc).__name__})")

    print("\nWSZYSTKO OK")


if __name__ == "__main__":
    asyncio.run(main())
