from datetime import date

# lista kryptowalut - id dla CoinCap, symbol dla Binance
ASSETS = [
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

# wazne wydarzenia - wokol daty mozna porownac ceny +- N dni
EVENTS = {
    "covid_pandemic": {"label": "WHO oglasza pandemie COVID-19 (11.03.2020)", "date": date(2020, 3, 11)},
    "elon_bitcoin_tesla": {"label": "Tesla kupuje BTC za 1,5 mld USD (08.02.2021)", "date": date(2021, 2, 8)},
    "elon_doge_snl": {"label": "Elon Musk w SNL wspomina Dogecoina (08.05.2021)", "date": date(2021, 5, 8)},
    "china_crypto_ban": {"label": "Chiny zakazuja transakcji kryptowalutowych (24.09.2021)", "date": date(2021, 9, 24)},
    "russia_invades_ukraine": {"label": "Rosja rozpoczyna inwazje na Ukraine (24.02.2022)", "date": date(2022, 2, 24)},
    "luna_terra_collapse": {"label": "Upadek Terra/LUNA (09.05.2022)", "date": date(2022, 5, 9)},
    "ftx_collapse": {"label": "Bankructwo gieldy FTX (11.11.2022)", "date": date(2022, 11, 11)},
    "us_election_2024": {"label": "Wybory prezydenckie w USA - wygrana Trumpa (05.11.2024)", "date": date(2024, 11, 5)},
    "bitcoin_etf_approval": {"label": "SEC zatwierdza spotowe ETF na Bitcoina (10.01.2024)", "date": date(2024, 1, 10)},
}


def get_asset(asset_id):
    for a in ASSETS:
        if a["id"] == asset_id:
            return a
    return None


def get_events_list():
    result = []
    for key, val in EVENTS.items():
        result.append({"id": key, "label": val["label"], "date": val["date"].isoformat()})
    return result
