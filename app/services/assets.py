"""Predefiniowana lista kryptowalut.

Kazdy wpis mapuje jednoczesnie identyfikator aktywa w CoinCap (`coincap_id`)
oraz symbol pary na Binance (`binance_symbol`), dzieki czemu uzytkownik wybiera
kryptowalute z listy, a aplikacja sama wie, jak odpytac oba API.
"""

ASSETS: list[dict] = [
    {"id": "bitcoin", "symbol": "BTCUSDT", "name": "Bitcoin (BTC)"},
    {"id": "ethereum", "symbol": "ETHUSDT", "name": "Ethereum (ETH)"},
    {"id": "binance-coin", "symbol": "BNBUSDT", "name": "BNB (BNB)"},
    {"id": "xrp", "symbol": "XRPUSDT", "name": "XRP (XRP)"},
    {"id": "solana", "symbol": "SOLUSDT", "name": "Solana (SOL)"},
    {"id": "cardano", "symbol": "ADAUSDT", "name": "Cardano (ADA)"},
    {"id": "dogecoin", "symbol": "DOGEUSDT", "name": "Dogecoin (DOGE)"},
    {"id": "tron", "symbol": "TRXUSDT", "name": "TRON (TRX)"},
    {"id": "polkadot", "symbol": "DOTUSDT", "name": "Polkadot (DOT)"},
    {"id": "litecoin", "symbol": "LTCUSDT", "name": "Litecoin (LTC)"},
    {"id": "chainlink", "symbol": "LINKUSDT", "name": "Chainlink (LINK)"},
    {"id": "avalanche", "symbol": "AVAXUSDT", "name": "Avalanche (AVAX)"},
    {"id": "stellar", "symbol": "XLMUSDT", "name": "Stellar (XLM)"},
    {"id": "bitcoin-cash", "symbol": "BCHUSDT", "name": "Bitcoin Cash (BCH)"},
]

_BY_ID = {a["id"]: a for a in ASSETS}


def list_assets() -> list[dict]:
    return ASSETS


def get_asset(asset_id: str) -> dict | None:
    return _BY_ID.get(asset_id)
