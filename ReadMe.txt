1. WYMAGANIA SYSTEMOWE
----------------------
- Python 3.11 lub nowszy (https://www.python.org/downloads/)
  Przy instalacji na Windows zaznacz "Add Python to PATH".
- XAMPP z uruchomionym MySQL (port 3306, user: root, haslo: puste)
- Dostep do internetu (CoinCap API + Binance API)
- Darmowy klucz CoinCap API: https://pro.coincap.io -> Dashboard -> API Keys

2. KONFIGURACJA SYSTEMU (przed pierwszym uruchomieniem)
------------------------------------------------------
a) XAMPP
   - Uruchom MySQL w panelu XAMPP.
   - Utworz baze danych:
        phpMyAdmin wklej zawartosc pliku scripts/init_mysql.sql

b) Plik .env (w katalogu glownym projektu)
   - Skopiuj:  copy .env.example .env   (Windows)
               cp .env.example .env      (macOS/Linux)
   - W .env nalezy ustawic:
       COINCAP_API_KEY=twoj_klucz_z_coincap

c) Wirtualne srodowisko Python i biblioteki
   Windows (PowerShell):
       python -m venv .venv
       .\.venv\Scripts\Activate.ps1
       pip install -r requirements.txt

   macOS / Linux:
       python3 -m venv .venv
       source .venv/bin/activate
       pip install -r requirements.txt


3. URUCHOMIENIE (terminal)
--------------------------
Po aktywacji .venv i ustawieniu .env:

    uvicorn app.main:app --reload

Jesli port 8000 zajety:

    uvicorn app.main:app --reload --port 8001