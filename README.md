# Crypto Compare — CoinCap vs Binance

Aplikacja na przedmiot **Integracja systemów**. Pobiera historyczne ceny
kryptowalut z dwóch zewnętrznych API (**CoinCap** i **Binance**), porównuje je
w wybranym oknie czasowym i pozwala wyeksportować wynik do **JSON**, **XML**
oraz do **bazy danych** (przez ORM, z wyborem **poziomu izolacji** transakcji).
Dostęp do operacji chroniony jest **tokenem JWT**.

## Funkcje

- Integracja z dwoma niezależnymi API:
  - CoinCap — `GET /v3/assets/{id}/history` (**wymaga darmowego klucza API**)
  - Binance — `GET /api/v3/klines` (z paginacją, bez klucza)
- Wybór okresu na dwa sposoby:
  - jawny **zakres dat** (od / do),
  - **±N dni wokół ważnego wydarzenia** (pandemia COVID, tweet/akcje Elona Muska,
    wojna w Ukrainie, upadek FTX, wybory w USA, zatwierdzenie ETF itd.).
- Porównanie punkt po punkcie + statystyki (średnia/maks. różnica, różnica %).
- Eksport wyniku do **JSON**, **XML** i **bazy danych** (SQLAlchemy ORM).
- **Poziomy izolacji** transakcji wybierane przy zapisie do bazy
  (READ UNCOMMITTED / READ COMMITTED / REPEATABLE READ / SERIALIZABLE).
- **Uwierzytelnianie JWT** (rejestracja, logowanie, ochrona endpointów).
- Prosty, nowoczesny interfejs webowy (z wykresem).

## Stos technologiczny

- Python 3.11+ / FastAPI
- SQLAlchemy 2.x (ORM)
- PyJWT + passlib (JWT, hasła)
- httpx (klient HTTP do zewnętrznych API)
- Chart.js (frontend)

## Wymagania wstępne

- Python 3.11+ (zalecane 3.12/3.13; działa też na 3.14)
- **XAMPP** z uruchomionym **MySQL** (domyślnie port 3306, user `root`, puste hasło)
- Darmowy klucz API CoinCap z https://pro.coincap.io (Dashboard → API Keys)

### Baza MySQL (XAMPP)

1. Uruchom **Apache** i **MySQL** w panelu XAMPP.
2. Utwórz bazę `crypto` — w **phpMyAdmin** (http://localhost/phpmyadmin) wklej zawartość pliku `scripts/init_mysql.sql`, albo w terminalu:

```bash
mysql -u root < scripts/init_mysql.sql
```

3. W pliku `.env` ustaw (domyślnie już tak jest):

```
DATABASE_URL=mysql+pymysql://root:@localhost:3306/crypto?charset=utf8mb4
```

Jeśli w XAMPP ustawiłeś hasło dla `root`, użyj:

```
DATABASE_URL=mysql+pymysql://root:TWOJE_HASLO@localhost:3306/crypto?charset=utf8mb4
```

Przy pierwszym starcie aplikacja sama utworzy tabele (`users`, `assets`, `events`, `comparisons`) i zaseeduje słowniki kryptowalut oraz wydarzeń.

### Uruchomienie — Windows

> Najpierw upewnij się, że Python jest zainstalowany: https://www.python.org/downloads/
> Podczas instalacji zaznacz **„Add Python to PATH”**. Sprawdź: `python --version`.

**PowerShell** (domyślny terminal w Windows):

```powershell
# 1. Wirtualne środowisko
python -m venv .venv
.\.venv\Scripts\Activate.ps1
# Jeśli PowerShell blokuje skrypt, raz wykonaj:
#   Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned

# 2. Zależności
pip install -r requirements.txt

# 3. Konfiguracja (skopiuj szablon do .env)
copy .env.example .env
# Otwórz plik .env (np. notatnikiem) i ustaw COINCAP_API_KEY:
notepad .env

# 4. Start
uvicorn app.main:app --reload
```

**CMD (Wiersz polecenia)** — kroki te same, różni się tylko aktywacja venv:

```bat
python -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements.txt
copy .env.example .env
notepad .env
uvicorn app.main:app --reload
```

### Uruchomienie — macOS / Linux

```bash
# 1. Wirtualne środowisko
python3 -m venv .venv
source .venv/bin/activate

# 2. Zależności
pip install -r requirements.txt

# 3. Konfiguracja
cp .env.example .env
# Ustaw COINCAP_API_KEY w pliku .env

# 4. Start
uvicorn app.main:app --reload
```

> **WAŻNE:** w pliku `.env` musisz ustawić `COINCAP_API_KEY`
> (darmowy klucz z https://pro.coincap.io). CoinCap działa na
> `rest.coincap.io/v3` i wymaga klucza. Binance działa bez klucza.
> Opcjonalnie zmień też `SECRET_KEY`. `DATABASE_URL` domyślnie wskazuje na MySQL w XAMPP.

Aplikacja: http://127.0.0.1:8000
Dokumentacja API (Swagger): http://127.0.0.1:8000/docs

## Szybki start (UI)

1. Wejdź na stronę główną, zakładka **Rejestracja** → utwórz konto.
2. Zaloguj się (token JWT trzymany jest w `localStorage`).
3. Wybierz kryptowalutę z **listy** (np. Bitcoin), interwał oraz tryb okresu
   (wokół wydarzenia albo własny zakres dat).
4. Kliknij **Porównaj** → zobaczysz wykres, statystyki i tabelę.
5. Wyeksportuj wynik do JSON/XML lub zapisz do bazy z wybranym poziomem izolacji.

## Najważniejsze endpointy

| Metoda | Ścieżka | Opis | Auth |
|---|---|---|---|
| POST | `/auth/register` | rejestracja | nie |
| POST | `/auth/login` | logowanie (zwraca JWT) | nie |
| GET | `/auth/me` | dane zalogowanego | tak |
| GET | `/assets` | lista kryptowalut (CoinCap id ↔ Binance symbol) | nie |
| GET | `/events` | lista wydarzeń | nie |
| GET | `/isolation-levels` | dostępne poziomy izolacji | nie |
| POST | `/compare` | porównanie CoinCap vs Binance | tak |
| POST | `/export/json` | pobranie wyniku jako JSON | tak |
| POST | `/export/xml` | pobranie wyniku jako XML | tak |
| POST | `/save` | zapis do bazy (z poziomem izolacji) | tak |
| GET | `/comparisons` | lista zapisanych porównań | tak |
| GET | `/comparisons/{id}` | pełny zapisany wynik | tak |

## Poziomy izolacji

Poziom izolacji ustawiany jest na połączeniu przez
`execution_options(isolation_level=...)` w `app/database.py`
(funkcja `db_with_isolation`). MySQL (domyślna baza w XAMPP) obsługuje
wszystkie cztery poziomy: READ UNCOMMITTED, READ COMMITTED, REPEATABLE READ
i SERIALIZABLE.

## Dokumentacja projektu

Szczegółowy opis architektury, mapowanie wymagań na kod i uzasadnienie decyzji:
→ **[projekt.md](projekt.md)**

Konfiguracja środowiska (IDE, XAMPP, `.env`) do uruchomienia kodu:
→ **[ReadMe.txt](ReadMe.txt)**

## Struktura projektu

```
app/
  main.py, config.py, database.py, models.py, schemas.py
  security.py, routes.py, data.py, seed_data.py, clients.py
  comparison.py, export.py
static/           # frontend (HTML, JS, CSS)
scripts/
  init_mysql.sql  # utworzenie bazy w XAMPP
projekt.md        # pelna dokumentacja do oddania
```

## Najczęstsze problemy

- **`uvicorn` nie jest rozpoznawane** (Windows) — nie aktywowałeś venv albo
  użyj: `python -m uvicorn app.main:app --reload`.
- **`Address already in use` / `[Errno 48]`** — port 8000 jest zajęty.
  Uruchom na innym porcie: `uvicorn app.main:app --reload --port 8001`.
- **`Blad polaczenia z CoinCap: ... nodename nor servname ...`** — w `.env`
  masz stary adres. Powinno być `COINCAP_BASE_URL=https://rest.coincap.io/v3`.
- **`Brak klucza CoinCap API`** — ustaw `COINCAP_API_KEY` w `.env` i zrestartuj
  serwer.
- **Aktywacja venv blokowana w PowerShell** — wykonaj raz:
  `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned`.
