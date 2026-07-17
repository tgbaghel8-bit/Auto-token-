from telegram import Update
from telegram.ext import ContextTypes
from database import get_db
from firebase import send_sms_via_firebase
from utils.rate_limiter import rate_limiter
from utils.logger import logger

async def sms_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Direct SMS sending: /sms <device_id> <number> <message>"""
    if not context.args or len(context.args) < 3:
        await update.message.reply_text("Usage: /sms <device_id> <to_number> <message>")
        return
    device_id = context.args[0]
    to_number = context.args[1]
    message = " ".join(context.args[2:])
    user_id = update.effective_user.id

    # Rate limit check
    if not rate_limiter.allow(user_id):
        await update.message.reply_text("Rate limit exceeded. Try again later.")
        return

    # Verify device belongs to user
    db = await get_db()
    cursor = await db.execute("SELECT sim_slot FROM devices WHERE device_id = ? AND user_id = ?", (device_id, user_id))
    device = await cursor.fetchone()
    if not device:
        await update.message.reply_text("Device not found or not yours.")
        await db.close()
        return
    sim_slot = device["sim_slot"]
    await db.close()

    success = await send_sms_via_firebase(device_id, sim_slot, to_number, message)
    if success:
        await update.message.reply_text(f"SMS sent via device {device_id} (SIM {sim_slot}).")
        # Log in db
        db = await get_db()
        await db.execute(
            "INSERT INTO sms_log (user_id, device_id, to_number, message, status) VALUES (?, ?, ?, ?, ?)",
            (user_id, device_id, to_number, message, "sent")
        )
        await db.commit()
        await db.close()
    else:
        # Queue the message
        db = await get_db()
        await db.execute(
            "INSERT INTO sms_queue (device_id, from_sim, to_number, message) VALUES (?, ?, ?, ?)",
            (device_id, sim_slot, to_number, message)
        )
        await db.commit()
        await db.close()
        await update.message.reply_text("Firebase temporarily unavailable. SMS queued for retry.")