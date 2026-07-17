from telegram import Update
from telegram.ext import ContextTypes

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Welcome to the SMS Gateway Bot!\n"
        "Use /adddevice <id> to register an Android device.\n"
        "Use /help for all commands."
    )