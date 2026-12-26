import os
from dotenv import load_dotenv

load_dotenv()

TMS_BASE_URL = os.getenv(
    "TMS_BASE_URL",
    "https://d2fx6o52qv8n2b.cloudfront.net"
).rstrip("/")

TMS_API_KEY = os.getenv("TMS_API_KEY", "")
TMS_MODE = os.getenv("TMS_MODE", "sandbox").lower()

ENABLE_EVAL_HOOKS = (
    os.getenv("ENABLE_EVAL_HOOKS", "false").lower() == "true"
)

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./dellivery.db"
)

BRAND_CONFIG_PATH = os.getenv(
    "BRAND_CONFIG_PATH",
    "./brand_config.json"
)