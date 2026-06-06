from datetime import date

# Predefiniowane, znaczace wydarzenia. Wokol daty kazdego z nich mozna
# automatycznie zbudowac okno +- N dni i porownac ceny kryptowalut.
EVENTS: dict[str, dict] = {
    "covid_pandemic": {
        "label": "WHO oglasza pandemie COVID-19 (11.03.2020)",
        "date": date(2020, 3, 11),
    },
    "elon_bitcoin_tesla": {
        "label": "Tesla kupuje BTC za 1,5 mld USD (08.02.2021)",
        "date": date(2021, 2, 8),
    },
    "elon_doge_snl": {
        "label": "Elon Musk w SNL wspomina Dogecoina (08.05.2021)",
        "date": date(2021, 5, 8),
    },
    "china_crypto_ban": {
        "label": "Chiny zakazuja transakcji kryptowalutowych (24.09.2021)",
        "date": date(2021, 9, 24),
    },
    "russia_invades_ukraine": {
        "label": "Rosja rozpoczyna inwazje na Ukraine (24.02.2022)",
        "date": date(2022, 2, 24),
    },
    "luna_terra_collapse": {
        "label": "Upadek Terra/LUNA (09.05.2022)",
        "date": date(2022, 5, 9),
    },
    "ftx_collapse": {
        "label": "Bankructwo gieldy FTX (11.11.2022)",
        "date": date(2022, 11, 11),
    },
    "us_election_2024": {
        "label": "Wybory prezydenckie w USA - wygrana Trumpa (05.11.2024)",
        "date": date(2024, 11, 5),
    },
    "bitcoin_etf_approval": {
        "label": "SEC zatwierdza spotowe ETF na Bitcoina (10.01.2024)",
        "date": date(2024, 1, 10),
    },
}


def list_events() -> list[dict]:
    return [
        {"id": key, "label": value["label"], "date": value["date"].isoformat()}
        for key, value in EVENTS.items()
    ]


def get_event(event_id: str) -> dict | None:
    return EVENTS.get(event_id)
