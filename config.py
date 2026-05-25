"""
Configuration — edit this file before running the bot.
"""

import os

# ── Required ─────────────────────────────────────────────────────────────────
# Get your token from @BotFather on Telegram
BOT_TOKEN = os.getenv("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")

# Telegram user IDs of admins who can manage the bot
# Find your ID by messaging @userinfobot on Telegram
ADMIN_IDS = [
    int(x) for x in os.getenv("ADMIN_IDS", "123456789").split(",") if x.strip()
]

# ── Lesson schedule ───────────────────────────────────────────────────────────
# Discussion days (0=Mon, 1=Tue, 2=Wed, 3=Thu, 4=Fri, 5=Sat, 6=Sun)
DISCUSSION_DAYS = [0, 2, 4]   # Monday, Wednesday, Friday
CASE_REVIEW_DAYS = [1, 3, 5]  # Tuesday, Thursday, Saturday

# Default lesson time (24-hour, Tashkent time = UTC+5)
DEFAULT_LESSON_HOUR   = 10   # 10:00 AM
DEFAULT_LESSON_MINUTE = 0

# ── Reminder offsets (minutes before lesson) ─────────────────────────────────
REMINDER_BEFORE_MINUTES  = [60, 10]   # 60 min and 10 min before
REMINDER_AFTER_MINUTES   = 90         # post-lesson message 90 min after start

# Exam reminders (days before exam)
EXAM_REMINDER_DAYS = [7, 3, 1]

# ── Timezone ─────────────────────────────────────────────────────────────────
TIMEZONE = "Asia/Tashkent"

# ── Database ─────────────────────────────────────────────────────────────────
DB_PATH = "usmle_bot.db"
