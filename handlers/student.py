"""
Student-facing command handlers.
"""

import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from telegram.constants import ParseMode
import database as db
import messages as msg

logger = logging.getLogger(__name__)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(msg.WELCOME, parse_mode=ParseMode.MARKDOWN)


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(msg.STUDENT_HELP, parse_mode=ParseMode.MARKDOWN)


async def schedule_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    group = db.get_group_by_chat(chat_id)
    if not group:
        await update.message.reply_text(
            "❌ Bu guruh ro'yxatdan o'tmagan.\n"
            "❌ This group is not registered."
        )
        return
    lessons = db.get_lessons_for_group(group["id"], upcoming_only=True)
    await update.message.reply_text(
        msg.schedule_message(lessons), parse_mode=ParseMode.MARKDOWN
    )


async def checkin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle both /checkin command and the inline button callback."""
    if update.callback_query:
        query = update.callback_query
        await query.answer()
        user = query.from_user
        chat_id = query.message.chat_id
        reply = query.message.reply_text
    else:
        user = update.effective_user
        chat_id = update.effective_chat.id
        reply = update.message.reply_text

    group = db.get_group_by_chat(chat_id)
    if not group:
        await reply(
            "❌ Bu guruh ro'yxatdan o'tmagan.\n"
            "❌ This group is not registered."
        )
        return

    from datetime import date
    today = date.today().isoformat()
    lessons = db.get_lessons_for_group(group["id"])
    today_lessons = [l for l in lessons if l["lesson_date"] == today]

    if not today_lessons:
        await reply(msg.no_lesson_today())
        return

    lesson = today_lessons[0]
    full_name = f"{user.first_name or ''} {user.last_name or ''}".strip() or user.username or "Unknown"
    username = user.username or ""

    success = db.record_checkin(lesson["id"], user.id, username, full_name)
    if success:
        await reply(
            msg.checkin_success(full_name, lesson["topic"]),
            parse_mode=ParseMode.MARKDOWN
        )
    else:
        await reply(
            msg.checkin_already(full_name),
            parse_mode=ParseMode.MARKDOWN
        )
