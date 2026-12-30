import os
import secrets
from pathlib import Path


def load_local_env():
    path = Path(".env")
    if path.is_file():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            if line.strip() and not line.lstrip().startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_local_env()
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./promptly.db")
ENVIRONMENT = os.getenv("APP_ENV", "development")
SECRET = os.getenv("JWT_SECRET", "")
if not SECRET:
    if ENVIRONMENT != "development" or not DATABASE_URL.startswith("sqlite"):
        raise RuntimeError("JWT_SECRET must be configured outside local SQLite development.")
    SECRET = secrets.token_urlsafe(48)
if len(SECRET) < 32:
    raise RuntimeError("JWT_SECRET must contain at least 32 characters.")
ORIGINS = [s.strip() for s in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if s.strip()]
MAX_UPLOAD = 5 * 1024 * 1024
ENGINE_MODE = os.getenv("MATCH_ENGINE", "sentence").lower()
if ENGINE_MODE not in ("sentence", "lexical"):
    raise RuntimeError("MATCH_ENGINE must be sentence or lexical.")
