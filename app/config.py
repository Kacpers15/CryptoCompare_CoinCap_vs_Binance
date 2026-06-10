import os
from dotenv import load_dotenv

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY", "zmien-mnie-na-bardzo-tajny-losowy-klucz")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))
JWT_ALGORITHM = "HS256"

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./crypto.db")

COINCAP_API_KEY = os.getenv("COINCAP_API_KEY", "")
COINCAP_BASE_URL = os.getenv("COINCAP_BASE_URL", "https://rest.coincap.io/v3")
BINANCE_BASE_URL = os.getenv("BINANCE_BASE_URL", "https://data-api.binance.vision")
