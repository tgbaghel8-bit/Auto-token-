import aiohttp
import asyncio
from config import FIREBASE_URL, FIREBASE_CLIENTS_PATH, SEND_SMS_PATH, HEARTBEAT_PATH, STATUS_PATH

async def send_sms_via_firebase(device_id: str, sim_slot: int, to_number: str, message: str):
    """Write a sendSms request to Firebase. Returns True if successful, False otherwise."""
    url = f"{FIREBASE_URL}/{FIREBASE_CLIENTS_PATH}/{device_id}/{SEND_SMS_PATH}"
    payload = {
        "from": sim_slot,
        "to": to_number,
        "message": message,
        "isSended": False
    }
    async with aiohttp.ClientSession() as session:
        try:
            # Use PUT to overwrite; the Android app picks up the new data
            async with session.put(url, json=payload) as resp:
                if resp.status == 200:
                    return True
                else:
                    text = await resp.text()
                    print(f"Firebase send error {resp.status}: {text}")
                    return False
        except Exception as e:
            print(f"Firebase connection error: {e}")
            return False

async def get_device_heartbeat(device_id: str) -> float | None:
    """Return the heartbeat timestamp (epoch) or None if unavailable."""
    url = f"{FIREBASE_URL}/{FIREBASE_CLIENTS_PATH}/{device_id}/{HEARTBEAT_PATH}"
    async with aiohttp.ClientSession() as session:
        try:
            async with session.get(url) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    # Expect {"timestamp": 1234567890.123}
                    return data.get("timestamp")
        except Exception as e:
            print(f"Failed to fetch heartbeat for {device_id}: {e}")
    return None

async def get_sms_status(device_id: str) -> dict | None:
    """Fetch the latest smsStatus data for a device. Returns dict or None."""
    url = f"{FIREBASE_URL}/{FIREBASE_CLIENTS_PATH}/{device_id}/{STATUS_PATH}"
    async with aiohttp.ClientSession() as session:
        try:
            async with session.get(url) as resp:
                if resp.status == 200:
                    return await resp.json()
        except Exception as e:
            print(f"Failed to fetch status for {device_id}: {e}")
    return None