from telegram import Update
from telegram.ext import ContextTypes
from database import get_db
from parser import parse_sms_message
from firebase import send_sms_via_firebase
from utils.rate_limiter import rate_limiter
from utils.logger import logger

async def group_message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Called for every new message in a monitored group. Only processes if chat_id is registered for a user."""
    chat_id = update.effective_chat.id
    if update.effective_chat.type not in ("group", "supergroup"):
        return  # only groups

    # Find which user (if any) has this group set as active
    db = await get_db()
    cursor = await db.execute("SELECT user_id FROM users WHERE active_group_id = ?", (chat_id,))
    row = await cursor.fetchone()
    if not row:
        await db.close()
        return
    user_id = row["user_id"]
    await db.close()

    text = update.message.text or update.message.caption
    if not text:
        return

    parsed = parse_sms_message(text)
    if not parsed:
        logger.info(f"Ignored unparseable message from {user_id} in group {chat_id}")
        return
    to_number, message = parsed

    # Rate limit check
    if not rate_limiter.allow(user_id):
        # Optionally reply in group or ignore
        logger.warning(f"Rate limit exceeded for user {user_id}")
        return

    # Get the user's first device (or a default device) – simple approach: use first device
    db = await get_db()
    cursor = await db.execute("SELECT device_id, sim_slot FROM devices WHERE user_id = ? LIMIT 1", (user_id,))
    device = await cursor.fetchone()
    await db.close()
    if not device:
        logger.warning(f"No device found for user {user_id}")
        return

    device_id = device["device_id"]
    sim_slot = device["sim_slot"]

    success = await send_sms_via_firebase(device_id, sim_slot, to_number, message)
    if success:
        db = await get_db()
        await db.execute(
            "INSERT INTO sms_log (user_id, device_id, to_number, message, status) VALUES (?, ?, ?, ?, ?)",
            (user_id, device_id, to_number, message, "sent")
        )
        await db.commit()
        await db.close()
        # Optionally react with a ✅ to the message
        await update.message.reply_text("✅ SMS sent")
    else:
        # Queue it
        db = await get_db()
        await db.execute(
            "INSERT INTO sms_queue (device_id, from_sim, to_number, message) VALUES (?, ?, ?, ?)",
            (device_id, sim_slot, to_number, message)
        )
        await db.commit()
        await db.close()
        await update.message.reply_text("⚠️ Firebase unavailable, SMS queued.")