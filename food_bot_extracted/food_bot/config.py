import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).parent
load_dotenv(BASE_DIR / ".env", encoding="utf-8-sig")
secret_env = Path("/etc/secrets/.env")
if secret_env.is_file():
    load_dotenv(secret_env, encoding="utf-8-sig", override=True)

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
# Bir nechta admin bo'lsa, vergul bilan yoziladi
ADMIN_IDS = [int(x) for x in os.getenv("ADMIN_ID", "").split(",") if x.strip().isdigit()]
DELIVERY_FEE = int(os.getenv("DELIVERY_FEE") or 15000)
FREE_DELIVERY_FROM = int(os.getenv("FREE_DELIVERY_FROM") or 150000)
BONUS_PERCENT = int(os.getenv("BONUS_PERCENT") or 3)
OPERATOR = os.getenv("OPERATOR", "-")
PHONE = os.getenv("PHONE", "-")
WORK_HOURS = os.getenv("WORK_HOURS", "-")
BRANCHES = os.getenv("BRANCHES", "-")
ABOUT = os.getenv("ABOUT", "-")
APP_NAME = os.getenv("APP_NAME", "Tezovqat").strip()
WEB_APP_URL = os.getenv("WEB_APP_URL", "").strip()
WEB_APP_PORT = int(os.getenv("PORT") or os.getenv("WEB_APP_PORT") or 8080)
DB_PATH = os.getenv("DB_PATH") or str(BASE_DIR / "food.db")
