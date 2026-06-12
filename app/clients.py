from datetime import datetime, timezone

import httpx

from .config import BINANCE_BASE_URL, COINCAP_API_KEY, COINCAP_BASE_URL

INTERVAL_MAP = {
    "m1": "1m", "m5": "5m", "m15": "15m", "m30": "30m",
    "h1": "1h", "h2": "2h", "h6": "6h", "h12": "12h", "d1": "1d",
}


def make_time_key(ms, interval):
    dt = datetime.fromtimestamp(ms / 1000, tz=timezone.utc)
    if interval != "d1":
        return dt.strftime("%Y-%m-%d %H:%M")
    return dt.strftime("%Y-%m-%d")


async def fetch_coincap(asset, interval, start_ms, end_ms):
    if not COINCAP_API_KEY:
        raise Exception("Brak COINCAP_API_KEY w pliku .env (klucz z https://pro.coincap.io)")

    url = f"{COINCAP_BASE_URL}/assets/{asset}/history"
    params = {"interval": interval, "start": start_ms, "end": end_ms}
    headers = {"Authorization": f"Bearer {COINCAP_API_KEY}"}

    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(url, params=params, headers=headers)
        if resp.status_code == 404:
            return {}
        if resp.status_code != 200:
            raise Exception(f"CoinCap blad {resp.status_code}: {resp.text[:150]}")

    prices = {}
    for point in resp.json().get("data", []):
        if point.get("priceUsd"):
            key = make_time_key(int(point["time"]), interval)
            prices[key] = float(point["priceUsd"])
    return prices


async def fetch_binance(symbol, interval, start_ms, end_ms):
    binance_interval = INTERVAL_MAP.get(interval, "1d")
    url = f"{BINANCE_BASE_URL}/api/v3/klines"

    prices = {}
    cursor = start_ms

    async with httpx.AsyncClient(timeout=30) as client:
        while cursor < end_ms:
            params = {
                "symbol": symbol,
                "interval": binance_interval,
                "startTime": cursor,
                "endTime": end_ms,
                "limit": 1000,
            }
            resp = await client.get(url, params=params)
            if resp.status_code != 200:
                raise Exception(f"Binance blad {resp.status_code}: {resp.text[:150]}")

            klines = resp.json()
            if not klines:
                break

            for k in klines:
                key = make_time_key(int(k[0]), interval)
                prices[key] = float(k[1])  # cena otwarcia

            if len(klines) < 1000:
                break
            cursor = int(klines[-1][0]) + 1

    return prices
