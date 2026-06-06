"""Klienci HTTP do zewnetrznych API: CoinCap oraz Binance.

Oba zwracaja slownik: klucz czasowy -> cena (float). Klucz czasowy jest
zbudowany w ten sam sposob dla obu zrodel, dzieki czemu mozna je latwo
porownac punkt po punkcie.
"""
from datetime import datetime, timezone

import httpx

from ..config import get_settings

settings = get_settings()

# Mapowanie interwalow CoinCap -> Binance
INTERVAL_MAP = {
    "m1": "1m",
    "m5": "5m",
    "m15": "15m",
    "m30": "30m",
    "h1": "1h",
    "h2": "2h",
    "h6": "6h",
    "h12": "12h",
    "d1": "1d",
}

_INTRADAY = {"m1", "m5", "m15", "m30", "h1", "h2", "h6", "h12"}


def time_key(ms: int, interval: str) -> str:
    """Buduje wspolny klucz czasowy z timestampu w milisekundach."""
    dt = datetime.fromtimestamp(ms / 1000, tz=timezone.utc)
    if interval in _INTRADAY:
        return dt.strftime("%Y-%m-%d %H:%M")
    return dt.strftime("%Y-%m-%d")


class CoinCapError(RuntimeError):
    pass


class BinanceError(RuntimeError):
    pass


async def fetch_coincap_history(
    asset: str, interval: str, start_ms: int, end_ms: int
) -> dict[str, float]:
    if not settings.coincap_api_key:
        raise CoinCapError(
            "Brak klucza CoinCap API. CoinCap (rest.coincap.io/v3) wymaga klucza. "
            "Zaloz darmowe konto na https://pro.coincap.io i ustaw COINCAP_API_KEY w pliku .env."
        )

    url = f"{settings.coincap_base_url}/assets/{asset}/history"
    params = {"interval": interval, "start": start_ms, "end": end_ms}
    headers = {"Authorization": f"Bearer {settings.coincap_api_key}"}

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.get(url, params=params, headers=headers)
            if resp.status_code != 200:
                raise CoinCapError(
                    f"CoinCap zwrocil status {resp.status_code}: {resp.text[:200]}"
                )
            body = resp.json()
    except httpx.HTTPError as exc:
        raise CoinCapError(f"Blad polaczenia z CoinCap: {exc}") from exc

    result: dict[str, float] = {}
    for point in body.get("data", []):
        ms = int(point["time"])
        price = point.get("priceUsd")
        if price is None:
            continue
        result[time_key(ms, interval)] = float(price)
    return result


async def fetch_binance_history(
    symbol: str, interval: str, start_ms: int, end_ms: int
) -> dict[str, float]:
    binance_interval = INTERVAL_MAP.get(interval, "1d")
    url = f"{settings.binance_base_url}/api/v3/klines"

    result: dict[str, float] = {}
    cursor = start_ms
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            # Binance zwraca max 1000 swiec na zapytanie -> paginacja.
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
                    raise BinanceError(
                        f"Binance zwrocil status {resp.status_code}: {resp.text[:200]}"
                    )
                klines = resp.json()
                if not klines:
                    break

                for k in klines:
                    # k[0]=czas otwarcia, k[1]=cena otwarcia. Uzywamy ceny
                    # otwarcia, bo CoinCap podaje cene na poczatek interwalu,
                    # dzieki czemu oba zrodla odnosza sie do tego samego momentu.
                    open_time = int(k[0])
                    open_price = float(k[1])
                    result[time_key(open_time, interval)] = open_price

                last_open = int(klines[-1][0])
                if len(klines) < 1000:
                    break
                cursor = last_open + 1
    except httpx.HTTPError as exc:
        raise BinanceError(f"Blad polaczenia z Binance: {exc}") from exc

    return result
