"""
Scheduler — sends all automated notifications.

Runs every minute and checks:
  • Before-lesson reminders (60 min and 10 min before)
  • Lesson start notification
  • After-lesson summary
  • Exam countdown reminders (7d, 3d, 1d, same day)
"""

import logging
from datetime import date, datetime, timedelta
import pytz
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from telegram.constants import ParseMode
from telegram import InlineKeyboardButton, InlineKeyboardMarkup

import database as db
import messages as msg
from config import TIMEZONE, DEFAULT_LESSON_HOUR, DEFAULT_LESSON_MINUTE

logger = logging.getLogger(__name__)


def _now_local():
    tz = pytz.timezone(TIMEZONE)
    return datetime.now(tz)


def _lesson_datetime(group, lesson_date_str: str) -> datetime:
    """Return the lesson start datetime (local tz) for a given date and group."""
    tz = pytz.timezone(TIMEZONE)
    hour = group["lesson_hour"] if group["lesson_hour"] is not None else DEFAULT_LESSON_HOUR
    minute = group["lesson_min"] if group["lesson_min"] is not None else DEFAULT_LESSON_MINUTE
    d = date.fromisoformat(lesson_date_str)
    return tz.localize(datetime(d.year, d.month, d.day, hour, minute, 0))


async def check_lessons(app):
    """Called every minute. Sends lesson reminders for all groups."""
    now = _now_local()
    today = now.date().isoformat()

    todays_lessons = db.get_todays_lessons()

    for lesson in todays_lessons:
        group = {
            "id": lesson["group_id"],
            "chat_id": lesson["chat_id"],
            "name": lesson["group_name"],
            "lesson_hour": lesson["lesson_hour"],
            "lesson_min": lesson["lesson_min"],
        }
        lesson_start = _lesson_datetime(group, lesson["lesson_date"])
        minutes_until = (lesson_start - now).total_seconds() / 60

        # ── 60-minute reminder ────────────────────────────────────────────────
        if 59 <= minutes_until <= 61 and not lesson["notified_before"]:
            keyboard = InlineKeyboardMarkup([[
                InlineKeyboardButton("✋ Qatnashaman / I'll attend", callback_data="checkin")
            ]])
            try:
                await app.bot.send_message(
                    chat_id=lesson["chat_id"],
                    text=msg.before_lesson(
                        lesson["topic"], lesson["lesson_type"], 60,
                        lesson["volume"], lesson["unit"]
                    ),
                    parse_mode=ParseMode.MARKDOWN,
                    reply_markup=keyboard
                )
                db.mark_lesson_notified(lesson["id"], "before")
            except Exception as e:
                logger.error("60-min reminder failed for %s: %s", lesson["chat_id"], e)

        # ── 10-minute reminder ────────────────────────────────────────────────
        elif 9 <= minutes_until <= 11 and not lesson["notified_before"]:
            keyboard = InlineKeyboardMarkup([[
                InlineKeyboardButton("✋ Qatnashaman / I'll attend", callback_data="checkin")
            ]])
            try:
                await app.bot.send_message(
                    chat_id=lesson["chat_id"],
                    text=msg.before_lesson(
                        lesson["topic"], lesson["lesson_type"], 10,
                        lesson["volume"], lesson["unit"]
                    ),
                    parse_mode=ParseMode.MARKDOWN,
                    reply_markup=keyboard
                )
                db.mark_lesson_notified(lesson["id"], "before")
            except Exception as e:
                logger.error("10-min reminder failed for %s: %s", lesson["chat_id"], e)

        # ── Lesson start ──────────────────────────────────────────────────────
        elif -1 <= minutes_until <= 1 and not lesson["notified_start"]:
            keyboard = InlineKeyboardMarkup([[
                InlineKeyboardButton("📝 Qayd bo'lish / Check in", callback_data="checkin")
            ]])
            try:
                await app.bot.send_message(
                    chat_id=lesson["chat_id"],
                    text=msg.lesson_started(
                        lesson["topic"], lesson["lesson_type"],
                        lesson["volume"], lesson["unit"]
                    ),
                    parse_mode=ParseMode.MARKDOWN,
                    reply_markup=keyboard
                )
                db.mark_lesson_notified(lesson["id"], "start")
            except Exception as e:
                logger.error("Start notification failed for %s: %s", lesson["chat_id"], e)

        # ── After lesson (90 minutes after start) ────────────────────────────
        elif minutes_until <= -89 and not lesson["notified_after"]:
            attendees = db.get_attendance(lesson["id"])
            names = [a["full_name"] for a in attendees]
            try:
                # Post-lesson summary + attendance report
                await app.bot.send_message(
                    chat_id=lesson["chat_id"],
                    text=msg.after_lesson(lesson["topic"], lesson["lesson_type"]),
                    parse_mode=ParseMode.MARKDOWN
                )
                await app.bot.send_message(
                    chat_id=lesson["chat_id"],
                    text=msg.attendance_report(
                        lesson["topic"], lesson["lesson_date"],
                        len(names), names
                    ),
                    parse_mode=ParseMode.MARKDOWN
                )
                db.mark_lesson_notified(lesson["id"], "after")
            except Exception as e:
                logger.error("After-lesson notification failed for %s: %s", lesson["chat_id"], e)


async def check_exams(app):
    """Called once per day at 08:00. Sends exam countdown reminders."""
    today = date.today()
    exams = db.get_upcoming_exams_all_groups()

    for exam in exams:
        exam_date = date.fromisoformat(exam["exam_date"])
        days_left = (exam_date - today).days

        try:
            if days_left == 7 and not exam["notified_7"]:
                await app.bot.send_message(
                    chat_id=exam["chat_id"],
                    text=msg.exam_reminder(exam["exam_name"], exam["exam_date"], 7, exam["description"]),
                    parse_mode=ParseMode.MARKDOWN
                )
                db.mark_exam_notified(exam["id"], 7)

            elif days_left == 3 and not exam["notified_3"]:
                await app.bot.send_message(
                    chat_id=exam["chat_id"],
                    text=msg.exam_reminder(exam["exam_name"], exam["exam_date"], 3, exam["description"]),
                    parse_mode=ParseMode.MARKDOWN
                )
                db.mark_exam_notified(exam["id"], 3)

            elif days_left == 1 and not exam["notified_1"]:
                await app.bot.send_message(
                    chat_id=exam["chat_id"],
                    text=msg.exam_reminder(exam["exam_name"], exam["exam_date"], 1, exam["description"]),
                    parse_mode=ParseMode.MARKDOWN
                )
                db.mark_exam_notified(exam["id"], 1)

            elif days_left == 0 and not exam["notified_day"]:
                await app.bot.send_message(
                    chat_id=exam["chat_id"],
                    text=msg.exam_reminder(exam["exam_name"], exam["exam_date"], 0, exam["description"]),
                    parse_mode=ParseMode.MARKDOWN
                )
                db.mark_exam_notified(exam["id"], 0)

        except Exception as e:
            logger.error("Exam reminder failed for chat %s: %s", exam["chat_id"], e)


def start_scheduler(app):
    """Attach and start the APScheduler instance."""
    db.init_db()
    tz = pytz.timezone(TIMEZONE)
    scheduler = AsyncIOScheduler(timezone=tz)

    # Check lesson reminders every minute
    scheduler.add_job(
        check_lessons, "interval", minutes=1, args=[app],
        id="lesson_checker", replace_existing=True
    )

    # Check exam reminders every day at 08:00
    scheduler.add_job(
        check_exams, "cron", hour=8, minute=0, args=[app],
        id="exam_checker", replace_existing=True
    )

    scheduler.start()
    logger.info("Scheduler started (tz=%s)", TIMEZONE)
    return scheduler
