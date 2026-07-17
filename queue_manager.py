import asyncio
import aiosqlite
from database import get_db
from firebase import send_sms_via_firebase
from utils.logger import logger

async def process_queue():
    """Continuously retry queued SMS messages."""
    while True:
        try:
            db = await get_db()
            async with db.execute(
                "SELECT * FROM sms_queue WHERE status = 'queued' ORDER BY created_at LIMIT 10"
            ) as cursor:
                rows = await cursor.fetchall()
            for row in rows:
                success = await send_sms_via_firebase(
                    row["device_id"], row["from_sim"], row["to_number"], row["message"]
                )
                if success:
                    await db.execute(
                        "UPDATE sms_queue SET status = 'sent' WHERE id = ?",
                        (row["id"],)
                    )
                    # Log success
                    await db.execute(
                        "INSERT INTO sms_log (user_id, device_id, to_number, message, status) VALUES (?, ?, ?, ?, ?)",
                        (None, row["device_id"], row["to_number"], row["message"], "sent")
                    )
                else:
                    new_retries = row["retry_count"] + 1
                    if new_retries >= 5:
                        await db.execute(
                            "UPDATE sms_queue SET status = 'failed' WHERE id = ?",
                            (row["id"],)
                        )
                        await db.execute(
                            "INSERT INTO sms_log (user_id, device_id, to_number, message, status) VALUES (?, ?, ?, ?, ?)",
                            (None, row["device_id"], row["to_number"], row["message"], "failed")
                        )
                    else:
                        await db.execute(
                            "UPDATE sms_queue SET retry_count = ? WHERE id = ?",
                            (new_retries, row["id"])
                        )
                await db.commit()
            await db.close()
        except Exception as e:
            logger.error(f"Queue processor error: {e}")
        await asyncio.sleep(10)  # wait before next retry