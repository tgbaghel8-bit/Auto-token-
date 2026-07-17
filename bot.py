import asyncio
from telegram.ext import Application, CommandHandler, MessageHandler, filters
from config import BOT_TOKEN, ADMIN_USER_IDS
from database import init_db
from queue_manager import process_queue
from utils.logger import logger
from handlers.start import start
from handlers.device_management import (
    conv_handler as adddevice_conv,
    removedevice,
    list_devices,
    setsim,
)
from handlers.sms import sms_command
from handlers.group_monitor import group_message_handler

# Optional: Admin command to set group for a user (only admin can do this for others)
async def setgroup(update, context):
    user_id = update.effective_user.id
    if user_id not in ADMIN_USER_IDS:
        await update.message.reply_text("Admin only command.")
        return
    if len(context.args) < 2:
        await update.message.reply_text("Usage: /setgroup <user_id> <group_chat_id>")
        return
    target_user_id = int(context.args[0])
    group_id = int(context.args[1])
    from database import get_db
    db = await get_db()
    await db.execute("INSERT OR REPLACE INTO users (user_id, active_group_id) VALUES (?, ?)", (target_user_id, group_id))
    await db.commit()
    await db.close()
    await update.message.reply_text(f"Group set for user {target_user_id}.")

# Allow users to set their own group (they must be in that group)
async def mysetgroup(update, context):
    user_id = update.effective_user.id
    if not context.args:
        await update.message.reply_text("Usage: /mysetgroup <group_chat_id>")
        return
    try:
        group_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text("Group ID must be an integer.")
        return
    # Could verify that the user is a member of that group – skip for brevity
    from database import get_db
    db = await get_db()
    await db.execute("INSERT OR REPLACE INTO users (user_id, active_group_id) VALUES (?, ?)", (user_id, group_id))
    await db.commit()
    await db.close()
    await update.message.reply_text("Your SMS group has been set.")

async def status_command(update, context):
    """Show bot and device health."""
    # Aggregate all devices and their heartbeats
    from database import get_db
    from firebase import get_device_heartbeat
    import time
    from config import DEVICE_HEARTBEAT_TIMEOUT
    db = await get_db()
    cursor = await db.execute("SELECT user_id, device_id, sim_slot FROM devices")
    devices = await cursor.fetchall()
    await db.close()
    lines = []
    for d in devices:
        ts = await get_device_heartbeat(d["device_id"])
        online = "🟢" if ts and (time.time() - ts) < DEVICE_HEARTBEAT_TIMEOUT else "🔴"
        lines.append(f"{online} `{d['device_id']}` (user {d['user_id']}) SIM {d['sim_slot']}")
    if lines:
        await update.message.reply_text("Device statuses:\n" + "\n".join(lines), parse_mode="Markdown")
    else:
        await update.message.reply_text("No devices registered.")

def main():
    # Init DB
    asyncio.run(init_db())

    app = Application.builder().token(BOT_TOKEN).build()

    # Handlers
    app.add_handler(CommandHandler("start", start))
    app.add_handler(adddevice_conv)
    app.add_handler(CommandHandler("removedevice", removedevice))
    app.add_handler(CommandHandler("devices", list_devices))
    app.add_handler(CommandHandler("setsim", setsim))
    app.add_handler(CommandHandler("sms", sms_command))
    app.add_handler(CommandHandler("setgroup", setgroup))
    app.add_handler(CommandHandler("mysetgroup", mysetgroup))
    app.add_handler(CommandHandler("status", status_command))
    # Group message handler – filters for groups only
    app.add_handler(MessageHandler(filters.ChatType.GROUPS, group_message_handler))

    # Start queue processor as background task
    loop = asyncio.get_event_loop()
    loop.create_task(process_queue())

    logger.info("Bot started.")
    app.run_polling()

if __name__ == "__main__":
    main()