import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("8629055235:AAHjSvIIX2OI79DAwL3IJQ-KAdZLUKRLrQE")
FIREBASE_URL = os.getenv("https://vdgsh-623ed-default-rtdb.firebaseio.com").rstrip("/")
ADMIN_USER_IDS = [
    int(uid.strip()) for uid in os.getenv("ADMIN_USER_IDS", "8909444950").split(",") if uid.strip()
]
RATE_LIMIT_PER_MINUTE = int(os.getenv("RATE_LIMIT_PER_MINUTE", 3))
DEVICE_HEARTBEAT_TIMEOUT = int(os.getenv("DEVICE_HEARTBEAT_TIMEOUT_SECONDS", 120))
DB_PATH = "bot_data.db"

# Firebase paths
FIREBASE_CLIENTS_PATH = "clients"
SEND_SMS_PATH = "webhookEvent/sendSms.json"
STATUS_PATH = "webhookEvent/smsStatus.json"
HEARTBEAT_PATH = "heartbeat.json"