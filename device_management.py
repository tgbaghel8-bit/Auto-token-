import time
from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler, CommandHandler, MessageHandler, filters
from database import get_db
from firebase import get_device_heartbeat
from config import DEVICE_HEARTBEAT_TIMEOUT
from utils.logger import logger

# Conversation states for adddevice
WAITING_DEVICE_ID = 1

async def adddevice_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Please send the device ID (unique Firebase path name).")
    return WAITING_DEVICE_ID

async def adddevice_received_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    device_id = update.message.text.strip()
    user_id = update.effective_user.id
    db = await get_db()
    # Check if already registered for this user
    cursor = await db.execute("SELECT * FROM devices WHERE device_id = ? AND user_id = ?", (device_id, user_id))
    existing = await cursor.fetchone()
    if existing:
        await update.message.reply_text("You already have this device registered.")
        await db.close()
        return ConversationHandler.END
    await db.execute("INSERT INTO devices (device_id, user_id) VALUES (?, ?)", (device_id, user_id))
    # Ensure user exists in users table
    await db.execute("INSERT OR IGNORE INTO users (user_id) VALUES (?)", (user_id,))
    await db.commit()
    await db.close()
    await update.message.reply_text(f"Device {device_id} added successfully.")
    return ConversationHandler.END

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Operation cancelled.")
    return ConversationHandler.END

async def removedevice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /removedevice <device_id>")
        return
    device_id = context.args[0]
    user_id = update.effective_user.id
    db = await get_db()
    await db.execute("DELETE FROM devices WHERE device_id = ? AND user_id = ?", (device_id, user_id))
    await db.commit()
    await db.close()
    await update.message.reply_text(f"Device {device_id} removed (if it existed).")

async def list_devices(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    db = await get_db()
    cursor = await db.execute("SELECT device_id, sim_slot FROM devices WHERE user_id = ?", (user_id,))
    devices = await cursor.fetchall()
    await db.close()
    if not devices:
        await update.message.reply_text("You have no registered devices.")
        return
    lines = []
    for d in devices:
        device_id = d["device_id"]
        sim = d["sim_slot"]
        # check online status via heartbeat
        ts = await get_device_heartbeat(device_id)
        online = False
        if ts:
            if time.time() - ts < DEVICE_HEARTBEAT_TIMEOUT:
                online = True
        status = "🟢 online" if online else "🔴 offline"
        lines.append(f"`{device_id}` – SIM slot {sim} – {status}")
    await update.message.reply_text("Your devices:\n" + "\n".join(lines), parse_mode="Markdown")

async def setsim(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if len(context.args) < 2:
        await update.message.reply_text("Usage: /setsim <device_id> <sim_index>")
        return
    device_id = context.args[0]
    try:
        sim_index = int(context.args[1])
    except ValueError:
        await update.message.reply_text("SIM index must be an integer.")
        return
    user_id = update.effective_user.id
    db = await get_db()
    await db.execute("UPDATE devices SET sim_slot = ? WHERE device_id = ? AND user_id = ?", (sim_index, device_id, user_id))
    await db.commit()
    await db.close()
    await update.message.reply_text(f"Active SIM for {device_id} set to {sim_index}.")

# Conversation handler for adddevice
conv_handler = ConversationHandler(
    entry_points=[CommandHandler("adddevice", adddevice_start)],
    states={
        WAITING_DEVICE_ID: [MessageHandler(filters.TEXT & ~filters.COMMAND, adddevice_received_id)]
    },
    fallbacks=[CommandHandler("cancel", cancel)],
)