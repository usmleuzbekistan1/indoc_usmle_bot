"""
USMLE Academy Telegram Bot
Main entry point
"""

import asyncio
import logging
from telegram.ext import (
    ApplicationBuilder, CommandHandler, CallbackQueryHandler,
    MessageHandler, filters, ConversationHandler
)
from config import BOT_TOKEN
from handlers.admin import (
    admin_start, set_group, add_lesson, list_lessons, remove_lesson,
    set_exam, list_exams, remove_exam, broadcast, set_lesson_time,
    add_group, list_groups, remove_group, WAITING_GROUP_NAME,
    WAITING_LESSON_TOPIC, WAITING_LESSON_DATE, WAITING_EXAM_NAME,
    WAITING_EXAM_DATE, WAITING_BROADCAST, cancel_conv
)
from handlers.student import start, help_cmd, checkin, schedule_cmd
from scheduler import start_scheduler

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)


def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()

    # ── Conversation: add group ──────────────────────────────────────
    add_group_conv = ConversationHandler(
        entry_points=[CommandHandler("addgroup", add_group)],
        states={WAITING_GROUP_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, set_group)]},
        fallbacks=[CommandHandler("cancel", cancel_conv)],
    )

    # ── Conversation: add lesson ─────────────────────────────────────
    add_lesson_conv = ConversationHandler(
        entry_points=[CommandHandler("addlesson", add_lesson)],
        states={
            WAITING_LESSON_TOPIC: [MessageHandler(filters.TEXT & ~filters.COMMAND, set_lesson_time)],
            WAITING_LESSON_DATE:  [MessageHandler(filters.TEXT & ~filters.COMMAND, add_lesson)],
        },
        fallbacks=[CommandHandler("cancel", cancel_conv)],
    )

    # ── Conversation: add exam ───────────────────────────────────────
    add_exam_conv = ConversationHandler(
        entry_points=[CommandHandler("addexam", set_exam)],
        states={
            WAITING_EXAM_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, set_exam)],
            WAITING_EXAM_DATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, set_exam)],
        },
        fallbacks=[CommandHandler("cancel", cancel_conv)],
    )

    # ── Conversation: broadcast ──────────────────────────────────────
    broadcast_conv = ConversationHandler(
        entry_points=[CommandHandler("broadcast", broadcast)],
        states={WAITING_BROADCAST: [MessageHandler(filters.TEXT & ~filters.COMMAND, broadcast)]},
        fallbacks=[CommandHandler("cancel", cancel_conv)],
    )

    # Register handlers
    app.add_handler(add_group_conv)
    app.add_handler(add_lesson_conv)
    app.add_handler(add_exam_conv)
    app.add_handler(broadcast_conv)

    app.add_handler(CommandHandler("start",        start))
    app.add_handler(CommandHandler("help",         help_cmd))
    app.add_handler(CommandHandler("schedule",     schedule_cmd))
    app.add_handler(CommandHandler("checkin",      checkin))
    app.add_handler(CommandHandler("admin",        admin_start))
    app.add_handler(CommandHandler("listlessons",  list_lessons))
    app.add_handler(CommandHandler("removelesson", remove_lesson))
    app.add_handler(CommandHandler("listexams",    list_exams))
    app.add_handler(CommandHandler("removeexam",   remove_exam))
    app.add_handler(CommandHandler("listgroups",   list_groups))
    app.add_handler(CommandHandler("removegroup",  remove_group))

    app.add_handler(CallbackQueryHandler(checkin, pattern="^checkin$"))

    # Start the scheduler
    start_scheduler(app)

    logger.info("Bot started. Polling…")
    app.run_polling()


if __name__ == "__main__":
    main()
