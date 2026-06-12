# Dokumentacja projektu — Crypto Compare

**Przedmiot:** Integracja systemów  
**Temat:** Porównywanie historycznych cen kryptowalut z dwóch zewnętrznych API (CoinCap i Binance)

---

## 1. Cel projektu

Aplikacja webowa pobiera historyczne ceny kryptowalut z **dwóch niezależnych API**, porównuje je w wybranym okresie czasu i pozwala:

- zobaczyć wynik na wykresie i w tabeli,
- wyeksportować wynik do **JSON** lub **XML**,
- zapisać wynik do **bazy danych MySQL** (przez ORM SQLAlchemy),
- wybrać **poziom izolacji transakcji** przy zapisie do bazy.

Dostęp do operacji (porównanie, eksport, zapis) jest chroniony **tokenem JWT** — użytkownik musi się zarejestrować i zalogować.

---

## 2. Wymagania projektu — co jest zrobione i gdzie

Poniżej mapowanie wymagań z zadania na konkretne pliki w kodzie.

| Wymaganie | Status | Gdzie w kodzie |
|---|---|---|
| Pobieranie danych z **CoinCap API** | ✅ | `app/clients.py` → `fetch_coincap()` |
| Pobieranie danych z **Binance API** | ✅ | `app/clients.py` → `fetch_binance()` |
| Wybór **zakresu dat** (od–do) | ✅ | `app/comparison.py` → `get_date_range()`, UI w `static/index.html` |
| Wybór okresu **±N dni wokół wydarzenia** | ✅ | tabela `events` w MySQL, `app/comparison.py` |
| **Porównanie** danych z obu źródeł | ✅ | `app/comparison.py` → `compare_prices()` |
| Eksport do **JSON** | ✅ | `app/export.py` → `to_json()`, endpoint w `app/routes.py` |
| Eksport do **XML** | ✅ | `app/export.py` → `to_xml()`, endpoint w `app/routes.py` |
| Zapis do **bazy przez ORM** | ✅ | `app/models.py`, `app/routes.py` → `save()` |
| **Logowanie JWT** | ✅ | `app/security.py`, endpointy `/auth/*` w `app/routes.py` |
| **Poziomy izolacji** w bazie | ✅ | `app/database.py` → `db_with_isolation()` |
| Interfejs użytkownika | ✅ | `static/index.html`, `static/app.js`, `static/styles.css` |

---

## 3. Technologie

| Technologia | Po co |
|---|---|
| **Python 3.11+** | język backendu |
| **FastAPI** | prosty framework REST API + automatyczna dokumentacja Swagger |
| **SQLAlchemy** | ORM — mapowanie tabel Python ↔ MySQL |
| **MySQL (XAMPP)** | baza danych; obsługuje wszystkie 4 poziomy izolacji |
| **PyMySQL** | sterownik Python do połączenia z MySQL |
| **httpx** | asynchroniczne zapytania HTTP do CoinCap i Binance |
| **PyJWT + passlib** | tokeny JWT i hashowanie haseł |
| **Chart.js** | wykres cen w przeglądarce |
| **HTML/CSS/JS** | prosty frontend bez frameworka (łatwy do zrozumienia) |

---

## 4. Struktura projektu

```
Integracja systemow/
├── projekt.md          ← ten plik (opis projektu)
├── README.md           ← krótka instrukcja uruchomienia
├── requirements.txt    ← zależności Pythona
├── .env.example        ← szablon konfiguracji (kopiuj do .env)
│
├── app/                ← backend (cała logika)
│   ├── main.py         ← start aplikacji FastAPI
│   ├── config.py       ← ustawienia z pliku .env
│   ├── database.py     ← połączenie z MySQL, poziomy izolacji
│   ├── models.py       ← tabele w bazie (User, Asset, Event, Comparison)
│   ├── seed_data.py    ← dane startowe do seedowania assets/events
│   ├── schemas.py      ← modele danych API (request/response)
│   ├── security.py     ← hasła i tokeny JWT
│   ├── routes.py       ← wszystkie endpointy REST
│   ├── data.py         ← odczyt słowników z MySQL i helpery porównań
│   ├── clients.py      ← pobieranie cen z CoinCap i Binance
│   ├── comparison.py   ← logika porównania i statystyk
│   └── export.py       ← eksport wyniku do JSON i XML
│
├── static/             ← frontend (strona WWW)
│   ├── index.html
│   ├── app.js
│   └── styles.css
│
└── scripts/
    └── init_mysql.sql  ← skrypt tworzący bazę crypto w XAMPP
```

---

## 5. Opis plików backendu

### `app/main.py`
Punkt wejścia aplikacji. Tworzy obiekt FastAPI, włącza CORS (żeby frontend mógł wołać API), podłącza router z endpointami, serwuje pliki statyczne (`static/`) i przy starcie wywołuje `init_db()` — tworzy tabele w MySQL jeśli ich nie ma.

### `app/config.py`
Wczytuje zmienne z pliku `.env` (przez `python-dotenv`). Tu są m.in.:
- `SECRET_KEY` — klucz do podpisywania tokenów JWT,
- `DATABASE_URL` — adres bazy MySQL,
- `COINCAP_API_KEY` — klucz API CoinCap (wymagany),
- adresy URL obu API.

Używamy prostego `os.getenv()` zamiast skomplikowanego pydantic-settings — wystarczy na projekt studencki.

### `app/database.py`
- `engine` — połączenie SQLAlchemy z MySQL,
- `SessionLocal` — fabryka sesji bazy,
- `get_db()` — dependency FastAPI, daje sesję na czas jednego requestu,
- `db_with_isolation(level)` — context manager, który otwiera połączenie z wybranym **poziomem izolacji transakcji** (`READ UNCOMMITTED`, `READ COMMITTED`, `REPEATABLE READ`, `SERIALIZABLE`),
- `init_db()` — tworzy tabele na podstawie modeli ORM i seeduje `assets`/`events` z `seed_data.py`.

**Dlaczego MySQL zamiast SQLite?**  
SQLite nie obsługuje poprawnie wszystkich 4 poziomów izolacji wymaganych w zadaniu. MySQL w XAMPP obsługuje je w pełni i jest łatwy do uruchomienia lokalnie.

### `app/models.py`
Cztery tabele ORM połączone relacjami:

**`users`** — konta użytkowników (`username`, `hashed_password`, `created_at`).

**`assets`** — słownik kryptowalut (`coincap_id`, `binance_symbol`, `name`).

**`events`** — słownik wydarzeń historycznych (`event_key`, `label`, `event_date`).

**`comparisons`** — zapisane porównania:
- `owner_id`, `asset_id`, `event_id` — klucze obce,
- `interval`, `start_date`, `end_date` — parametry okna czasowego,
- `payload` — pełny wynik porównania jako JSON w kolumnie TEXT,
- `isolation_level` — poziom izolacji użyty przy zapisie.

### `app/schemas.py`
Modele Pydantic opisujące dane wysyłane i odbierane przez API (walidacja JSON). Np. `CompareRequest` (co użytkownik wysyła przy porównaniu), `CompareResult` (pełny wynik), `ComparisonStats` (statystyki).

### `app/security.py`
- `hash_password()` / `verify_password()` — hasła przez passlib (algorytm pbkdf2_sha256, działa bez dodatkowych bibliotek jak bcrypt),
- `create_token()` — generuje JWT z nazwą użytkownika i czasem wygaśnięcia,
- `get_current_user()` — dependency FastAPI: odczytuje token z nagłówka `Authorization: Bearer ...`, weryfikuje go i zwraca użytkownika z bazy.

### `app/routes.py`
Wszystkie endpointy w jednym pliku (prostsza struktura niż osobne routery):

| Endpoint | Opis |
|---|---|
| `POST /auth/register` | rejestracja |
| `POST /auth/login` | logowanie, zwraca token JWT |
| `GET /auth/me` | dane zalogowanego użytkownika |
| `GET /assets` | lista kryptowalut |
| `GET /events` | lista wydarzeń historycznych |
| `GET /isolation-levels` | dostępne poziomy izolacji |
| `POST /compare` | porównanie CoinCap vs Binance |
| `POST /export/json` | pobranie pliku JSON |
| `POST /export/xml` | pobranie pliku XML |
| `POST /save` | zapis do MySQL z poziomem izolacji |
| `GET /comparisons` | lista zapisanych porównań użytkownika |
| `GET /comparisons/{id}` | pełny zapisany wynik |

Endpointy `/compare`, `/export/*`, `/save`, `/comparisons` wymagają zalogowania (JWT).

### `app/seed_data.py` i `app/data.py`
- **`seed_data.py`** — stałe listy `ASSETS` i `EVENTS` używane jednorazowo przy starcie do wypełnienia tabel w MySQL.
- **`data.py`** — odczyt słowników z bazy (`get_assets_list`, `get_events_list`) oraz helpery do zapisu/listowania porównań.

### `app/clients.py`
Integracja z zewnętrznymi API:

**CoinCap** (`fetch_coincap`):
- endpoint: `GET /v3/assets/{id}/history`,
- wymaga klucza API w nagłówku `Authorization: Bearer ...`,
- zwraca słownik `{data_czasu: cena_usd}`.

**Binance** (`fetch_binance`):
- endpoint: `GET /api/v3/klines`,
- bez klucza API,
- pobiera świece z paginacją (po 1000 rekordów),
- używa ceny **otwarcia** świecy (żeby była spójna z CoinCap),
- zwraca ten sam format słownika.

Funkcja `make_time_key()` zamienia timestamp milisekund na klucz tekstowy (`YYYY-MM-DD` dla interwału dziennego).

### `app/comparison.py`
Główna logika biznesowa:

1. **`get_date_range()`** — na podstawie requestu ustala zakres dat (własny lub wokół wydarzenia).
2. **`compare_prices()`** — pobiera dane z obu API, łączy je po timestampie, liczy różnice i statystyki:
   - średnia / min / maks różnica (z datą maks/min na wykresie),
   - liczba punktów z identyczną ceną,
   - % zgodności cen,
   - średnie ceny z każdego źródła.
3. Zwraca `CompareResult` z tablicą `series` (każdy punkt czasowy) i `stats`.

### `app/export.py`
Dwie proste funkcje:
- `to_json()` — `json.dumps()` z wyniku porównania,
- `to_xml()` — buduje drzewo XML przez `ElementTree` (meta, stats, series).

---

## 6. Frontend (`static/`)

### `index.html`
Struktura strony w 3 krokach:
1. **Logowanie / rejestracja**
2. **Konfiguracja porównania** — wybór krypto, interwału, trybu (wydarzenie lub zakres dat), przycisk „Porównaj”
3. **Wynik** — statystyki, wykres Chart.js, eksport JSON/XML, zapis do bazy

### `app.js`
- trzyma token JWT w `localStorage`,
- woła API przez `fetch()`,
- rysuje wykres i tabelę po otrzymaniu wyniku,
- obsługuje eksport i zapis do bazy.

### `styles.css`
Ciemny motyw, siatka statystyk, responsywny layout.

---

## 7. Przepływ danych (jak działa porównanie)

```
Użytkownik (przeglądarka)
    │
    ▼  POST /compare + JWT
routes.py
    │
    ▼
comparison.py ──► clients.py ──► CoinCap API
              └──► clients.py ──► Binance API
    │
    ▼  CompareResult (series + stats)
app.js ──► wykres + tabela + statystyki
    │
    ├─► POST /export/json  → plik JSON
    ├─► POST /export/xml   → plik XML
    └─► POST /save         → MySQL (z poziomem izolacji)
```

---

## 8. Baza danych MySQL

### Konfiguracja (XAMPP)
1. Uruchom MySQL w panelu XAMPP.
2. Wykonaj `scripts/init_mysql.sql` (tworzy bazę `crypto`).
3. W `.env` ustaw:
   ```
   DATABASE_URL=mysql+pymysql://root:@localhost:3306/crypto?charset=utf8mb4
   ```

### Tabele (tworzone automatycznie przy starcie)

**users**
| Kolumna | Typ | Opis |
|---|---|---|
| id | INT PK | identyfikator |
| username | VARCHAR(64) | unikalny login |
| hashed_password | VARCHAR(255) | zahashowane hasło |
| created_at | DATETIME | data rejestracji |

**assets**
| Kolumna | Typ | Opis |
|---|---|---|
| id | INT PK | identyfikator |
| coincap_id | VARCHAR(64) | id w CoinCap (np. `bitcoin`) |
| binance_symbol | VARCHAR(32) | symbol na Binance (np. `BTCUSDT`) |
| name | VARCHAR(128) | nazwa wyświetlana |

**events**
| Kolumna | Typ | Opis |
|---|---|---|
| id | INT PK | identyfikator |
| event_key | VARCHAR(64) | klucz wydarzenia (np. `ftx_collapse`) |
| label | VARCHAR(255) | opis wydarzenia |
| event_date | DATE | data wydarzenia |

**comparisons**
| Kolumna | Typ | Opis |
|---|---|---|
| id | INT PK | identyfikator |
| owner_id | INT FK | użytkownik |
| asset_id | INT FK | kryptowaluta |
| event_id | INT FK | wydarzenie (opcjonalnie) |
| interval | VARCHAR | interwał (np. `d1`) |
| start_date, end_date | VARCHAR | zakres dat |
| payload | TEXT | pełny wynik JSON |
| isolation_level | VARCHAR | użyty poziom izolacji |
| created_at | DATETIME | data zapisu |

### Poziomy izolacji

Przy zapisie (`POST /save`) użytkownik wybiera poziom z listy. Funkcja `db_with_isolation()` w `database.py` otwiera połączenie z SQLAlchemy z opcją:

```python
conn = engine.connect().execution_options(isolation_level=level)
```

Dzięki temu transakcja zapisu działa w wybranym poziomie izolacji — zgodnie z wymaganiami projektu o obsłudze izolacji w bazie danych.

---

## 9. Autoryzacja JWT — jak to działa

1. Użytkownik rejestruje się (`POST /auth/register`) — hasło jest hashowane i zapisywane w `users`.
2. Loguje się (`POST /auth/login`) — serwer zwraca token JWT.
3. Frontend zapisuje token w `localStorage` i dołącza go do kolejnych requestów:
   ```
   Authorization: Bearer <token>
   ```
4. `get_current_user()` w `security.py` dekoduje token i sprawdza użytkownika w bazie.
5. Bez poprawnego tokenu endpointy porównania/eksportu/zapisu zwracają błąd 401.

---

## 10. Decyzje projektowe — dlaczego tak

| Decyzja | Powód |
|---|---|
| Płaska struktura (`routes.py` zamiast wielu routerów) | Prostszy kod, łatwiejszy do oddania i obrony |
| `os.getenv()` w `config.py` | Wystarczające na projekt, bez zbędnych abstrakcji |
| CoinCap + Binance | Dwa różne, niezależne źródła danych — spełnia wymaganie integracji systemów |
| Cena otwarcia na Binance | Lepsza zgodność z danymi CoinCap niż cena zamknięcia |
| `seed_data.py` + tabele `assets`/`events` | Słowniki w MySQL z seedem przy starcie; spełnia wymóg ≥3 połączonych tabel |
| Payload jako JSON w TEXT | Prosty sposób zapisu całego wyniku bez dodatkowych tabel |
| MySQL/XAMPP | Pełna obsługa poziomów izolacji, łatwe uruchomienie na Windows |
| Frontend bez React/Vue | Mniej zależności, czytelny kod dla prowadzącego |

---

## 11. Uruchomienie

```bash
# 1. Baza — w XAMPP uruchom MySQL, potem:
mysql -u root < scripts/init_mysql.sql

# 2. Python
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 3. Konfiguracja
cp .env.example .env
# Ustaw COINCAP_API_KEY w .env (klucz z https://pro.coincap.io)

# 4. Start
uvicorn app.main:app --reload
```

Aplikacja: http://127.0.0.1:8000  
Swagger (dokumentacja API): http://127.0.0.1:8000/docs

---

## 12. Jak przetestować przed oddaniem

1. Zarejestruj konto i zaloguj się.
2. Wybierz Bitcoin, interwał `d1`, wydarzenie np. „Upadek FTX”, ±7 dni → **Porównaj**.
3. Sprawdź wykres, statystyki i tabelę.
4. Pobierz **Eksport JSON** i **Eksport XML** — otwórz pliki, sprawdź zawartość.
5. Zapisz do bazy z różnymi poziomami izolacji → odśwież listę zapisanych porównań.
6. W phpMyAdmin sprawdź tabele `users` i `comparisons` w bazie `crypto`.

---

## 13. Znane ograniczenia

- CoinCap wymaga darmowego klucza API i ma limity zapytań.
- Ceny z dwóch API rzadko są identyczne co do grosza — porównanie pokazuje różnice między źródłami, a nie „błąd”.
- Endpoint `GET /comparisons/{id}` jest w API, ale frontend nie ma przycisku „wczytaj zapis” — można go wywołać przez Swagger.
- Aplikacja nie jest przygotowana pod produkcję (brak HTTPS, prosty SECRET_KEY w .env).
