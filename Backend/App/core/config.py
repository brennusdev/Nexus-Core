from dotenv import load_dotenv
import os
from pathlib import Path
from urllib.parse import urlparse

# CORRECAO: Carrega o .env da pasta Backend (raiz do backend), nao do CWD.
# MOTIVO: load_dotenv() sem argumento procura ./.env (CWD). Quando o backend
#         e executado a partir da raiz do projeto, o .env fica em ./Backend/.env.
#         Aqui usamos o caminho relativo ao arquivo para ser robusto em qualquer
#         local de execucao (Docker, terminal, IDE).
BACKEND_DIR = Path(__file__).resolve().parent.parent.parent  # .../Backend
load_dotenv(BACKEND_DIR / ".env")

DATABASE_URL = os.getenv("DATABASE_URL")
if DATABASE_URL and DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

ENVIRONMENT = os.getenv("ENVIRONMENT", "development").strip().lower()
if ENVIRONMENT not in {"development", "production", "test"}:
    raise RuntimeError("ENVIRONMENT deve ser development, production ou test.")

SECRET_KEY = os.getenv("SECRET_KEY", "").strip()
if (
    len(SECRET_KEY) < 32
    or SECRET_KEY.lower().startswith(("troque", "replace", "change-me", "substitua"))
):
    raise RuntimeError(
        "SECRET_KEY deve conter pelo menos 32 caracteres aleatorios. "
        "Gere uma chave exclusiva e configure-a no ambiente."
    )

ALGORITHM = os.getenv("ALGORITHM", "HS256").strip().upper()
if ALGORITHM != "HS256":
    raise RuntimeError("ALGORITHM deve ser HS256.")

try:
    ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))
except ValueError as exc:
    raise RuntimeError("ACCESS_TOKEN_EXPIRE_MINUTES deve ser um inteiro positivo.") from exc

if ACCESS_TOKEN_EXPIRE_MINUTES <= 0:
    raise RuntimeError("ACCESS_TOKEN_EXPIRE_MINUTES deve ser um inteiro positivo.")

try:
    REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "30"))
except ValueError as exc:
    raise RuntimeError("REFRESH_TOKEN_EXPIRE_DAYS deve ser um inteiro positivo.") from exc

if REFRESH_TOKEN_EXPIRE_DAYS <= 0:
    raise RuntimeError("REFRESH_TOKEN_EXPIRE_DAYS deve ser um inteiro positivo.")

# Origens CORS permitidas (separadas por virgula). Ex:
#   CORS_ORIGINS=http://localhost:5500,http://127.0.0.1:5500
_configured_origins = os.getenv("CORS_ORIGINS", "").strip()
if ENVIRONMENT == "production" and not _configured_origins:
    raise RuntimeError("CORS_ORIGINS deve ser configurada em producao.")

CORS_ORIGINS = [
    origin.strip()
    for origin in (
        _configured_origins
        or "http://localhost:5500,http://127.0.0.1:5500,http://localhost:3000,http://localhost:8080"
    ).split(",")
    if origin.strip()
]

if not CORS_ORIGINS:
    raise RuntimeError("CORS_ORIGINS deve conter ao menos uma origem.")

if "*" in CORS_ORIGINS:
    raise RuntimeError("CORS_ORIGINS nao pode conter '*'.")

for origin in CORS_ORIGINS:
    parsed_origin = urlparse(origin)
    if (
        parsed_origin.scheme not in {"http", "https"}
        or not parsed_origin.hostname
        or parsed_origin.path
        or parsed_origin.query
        or parsed_origin.fragment
        or parsed_origin.username
        or parsed_origin.password
    ):
        raise RuntimeError("Cada origem CORS deve ser uma URL sem caminho.")

if ENVIRONMENT == "production" and any(
    not origin.startswith("https://") for origin in CORS_ORIGINS
):
    raise RuntimeError("Todas as origens CORS de producao devem usar HTTPS.")


REDIS_URL = os.getenv("REDIS_URL", "").strip()
if ENVIRONMENT == "production" and not REDIS_URL:
    raise RuntimeError("REDIS_URL deve ser configurada em producao.")

GITHUB_CLIENT_ID = os.getenv("GITHUB_CLIENT_ID", "").strip()
GITHUB_CLIENT_SECRET = os.getenv("GITHUB_CLIENT_SECRET", "").strip()
GITHUB_REDIRECT_URI = os.getenv("GITHUB_REDIRECT_URI", "").strip()
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "").strip()
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "").strip()
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "").strip()
GOOGLE_REDIRECT_URI = os.getenv("GOOGLE_REDIRECT_URI", "").strip()
FRONTEND_BASE_URL = os.getenv("FRONTEND_BASE_URL", "").strip()
SPOTIFY_CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID", "").strip()
SPOTIFY_CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET", "").strip()
SPOTIFY_REDIRECT_URI = os.getenv("SPOTIFY_REDIRECT_URI", "").strip()
AI_API_KEY = os.getenv("AI_API_KEY", "").strip()
AI_API_URL = os.getenv("AI_API_URL", "").strip()
AI_MODEL = os.getenv("AI_MODEL", "gpt-4o-mini").strip()
FILE_SANDBOX_ROOT = os.getenv("FILE_SANDBOX_ROOT", "").strip()
STORAGE_BACKEND = os.getenv("STORAGE_BACKEND", "local").strip().lower()
S3_BUCKET = os.getenv("S3_BUCKET", "").strip()
S3_REGION = os.getenv("S3_REGION", "").strip()
S3_ACCESS_KEY = os.getenv("S3_ACCESS_KEY", "").strip()
S3_SECRET_KEY = os.getenv("S3_SECRET_KEY", "").strip()
AZURE_STORAGE_CONNECTION_STRING = os.getenv("AZURE_STORAGE_CONNECTION_STRING", "").strip()
AZURE_STORAGE_CONTAINER = os.getenv("AZURE_STORAGE_CONTAINER", "").strip()
OTEL_EXPORTER_OTLP_ENDPOINT = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "").strip()
SENTRY_DSN = os.getenv("SENTRY_DSN", "").strip()
GITHUB_WEBHOOK_SECRET = os.getenv("GITHUB_WEBHOOK_SECRET", "").strip()
SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL", "").strip()
DISCORD_WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL", "").strip()
try:
    ALERT_5XX_THRESHOLD = int(os.getenv("ALERT_5XX_THRESHOLD", "5"))
except ValueError as exc:
    raise RuntimeError("ALERT_5XX_THRESHOLD deve ser um inteiro positivo.") from exc
if ALERT_5XX_THRESHOLD <= 0:
    raise RuntimeError("ALERT_5XX_THRESHOLD deve ser um inteiro positivo.")
SMTP_HOST = os.getenv("SMTP_HOST", "").strip()
try:
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587").strip() or "587")
except ValueError as exc:
    raise RuntimeError("SMTP_PORT deve ser um inteiro positivo.") from exc
if SMTP_PORT <= 0:
    raise RuntimeError("SMTP_PORT deve ser um inteiro positivo.")
SMTP_USERNAME = os.getenv("SMTP_USERNAME", "").strip()
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "").strip()
SMTP_FROM = os.getenv("SMTP_FROM", "").strip()
EMAIL_CONFIRM_URL = os.getenv("EMAIL_CONFIRM_URL", "").strip()
PASSWORD_RESET_URL = os.getenv("PASSWORD_RESET_URL", "").strip()
