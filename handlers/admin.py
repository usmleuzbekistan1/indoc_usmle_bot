"""
Admin command handlers.
All commands here require the user to be in ADMIN_IDS.
"""

import logging
from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler
from telegram.constants import ParseMode
import database as db
import messages as msg
from config import ADMIN_IDS

logger = logging.getLogger(__name__)

# ── Conversation states ───────────────────────────────────────────────────────
(
    WAITING_GROUP_NAME,
    WAITING_LESSON_TOPIC, WAITING_LESSON_DATE,
    WAITING_EXAM_NAME, WAITING_EXAM_DATE,
    WAITING_BROADCAST,
) = range(6)


def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


def admin_only(func):
    """Decorator: blocks non-admins."""
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not is_admin(update.effective_user.id):
            await update.message.reply_text(
                f"🚫 Siz admin emassiz. / You are not an admin.\n"
                f"Your ID: `{update.effective_user.id}`\n"
                f"Admin IDs: `{ADMIN_IDS}`",
                parse_mode="Markdown"
            )
            return ConversationHandler.END
        return await func(update, context)
    wrapper.__name__ = func.__name__
    return wrapper


# ── Cancel ────────────────────────────────────────────────────────────────────

async def cancel_conv(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text("❌ Bekor qilindi. / Cancelled.")
    return ConversationHandler.END


# ── Admin start ───────────────────────────────────────────────────────────────

@admin_only
async def admin_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(msg.ADMIN_HELP, parse_mode=ParseMode.MARKDOWN)


# ── Groups ────────────────────────────────────────────────────────────────────

@admin_only
async def add_group(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Step 1: ask for group name."""
    await update.message.reply_text(
        "✏️ Guruh nomini kiriting (masalan: *Group A – Morning*):\n"
        "✏️ Enter the group name (e.g. *Group A – Morning*):",
        parse_mode=ParseMode.MARKDOWN
    )
    return WAITING_GROUP_NAME


async def set_group(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Step 2: register the current chat as a group."""
    name = update.message.text.strip()
    chat_id = update.effective_chat.id
    db.upsert_group(chat_id, name)
    await update.message.reply_text(
        f"✅ Guruh *{name}* (chat_id: `{chat_id}`) qo'shildi!\n"
        f"✅ Group *{name}* (chat_id: `{chat_id}`) registered!\n\n"
        f"Dars vaqtini o'rnatish uchun: /addlesson\n"
        f"To add lessons: /addlesson",
        parse_mode=ParseMode.MARKDOWN
    )
    return ConversationHandler.END


@admin_only
async def list_groups(update: Update, context: ContextTypes.DEFAULT_TYPE):
    groups = db.get_all_groups()
    if not groups:
        await update.message.reply_text(
            "📭 Hech qanday guruh yo'q.\n📭 No groups found."
        )
        return
    lines = ["📋 *Barcha guruhlar / All groups:*\n"]
    for g in groups:
        lines.append(
            f"• *{g['name']}*\n"
            f"  ID: `{g['id']}` | Chat: `{g['chat_id']}`\n"
            f"  Vaqt / Time: {g['lesson_hour']:02d}:{g['lesson_min']:02d}"
        )
    await update.message.reply_text("\n".join(lines), parse_mode=ParseMode.MARKDOWN)


@admin_only
async def remove_group(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = context.args
    if not args:
        await update.message.reply_text(
            "❗ Foydalanish: /removegroup <chat_id>\n"
            "❗ Usage: /removegroup <chat_id>"
        )
        return
    try:
        chat_id = int(args[0])
        db.deactivate_group(chat_id)
        await update.message.reply_text(
            f"✅ Guruh `{chat_id}` o'chirildi. / Group `{chat_id}` removed.",
            parse_mode=ParseMode.MARKDOWN
        )
    except ValueError:
        await update.message.reply_text("❗ Noto'g'ri chat_id. / Invalid chat_id.")


# ── Lessons ───────────────────────────────────────────────────────────────────

@admin_only
async def add_lesson(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Multi-step:
    Step 1 (entry): ask for topic
    Step 2: ask for date
    Step 3 (final): save lesson
    """
    state = context.user_data.get("lesson_state", "ask_topic")

    if state == "ask_topic":
        await update.message.reply_text(
            "📖 Dars mavzusini kiriting:\n"
            "📖 Enter the lesson topic:\n\n"
            "_(Masalan: Cardiovascular Pharmacology – Volume 1, Unit 3)_",
            parse_mode=ParseMode.MARKDOWN
        )
        context.user_data["lesson_state"] = "ask_date"
        return WAITING_LESSON_TOPIC

    elif state == "save":
        # Final step — called from set_lesson_time after date is entered
        text = update.message.text.strip()
        # Parse: YYYY-MM-DD | discussion/case | group_id
        parts = [p.strip() for p in text.split("|")]
        if len(parts) < 3:
            await update.message.reply_text(
                "❗ Format: YYYY-MM-DD | discussion | <group_id>\n"
                "❗ Format: YYYY-MM-DD | case_review | <group_id>\n\n"
                "Guruh ID'larini ko'rish: /listgroups"
            )
            return WAITING_LESSON_DATE

        lesson_date, lesson_type, group_id_str = parts[0], parts[1], parts[2]
        topic = context.user_data.get("lesson_topic", "")
        volume = context.user_data.get("lesson_volume", "")
        unit = context.user_data.get("lesson_unit", "")

        if lesson_type not in ("discussion", "case_review"):
            await update.message.reply_text(
                "❗ Dars turi 'discussion' yoki 'case_review' bo'lishi kerak.\n"
                "❗ Lesson type must be 'discussion' or 'case_review'."
            )
            return WAITING_LESSON_DATE

        try:
            group_id = int(group_id_str)
        except ValueError:
            await update.message.reply_text("❗ Noto'g'ri guruh ID. / Invalid group ID.")
            return WAITING_LESSON_DATE

        db.add_lesson(group_id, lesson_date, lesson_type, topic, volume, unit)
        context.user_data.clear()
        await update.message.reply_text(
            f"✅ Dars qo'shildi!\n✅ Lesson added!\n\n"
            f"📅 *{lesson_date}* | {lesson_type}\n"
            f"📖 {topic}",
            parse_mode=ParseMode.MARKDOWN
        )
        return ConversationHandler.END


async def set_lesson_time(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Receive topic, then ask for date + type + group."""
    topic_text = update.message.text.strip()

    # Parse optional volume/unit from topic: "Topic | volume | unit"
    parts = [p.strip() for p in topic_text.split("|")]
    context.user_data["lesson_topic"] = parts[0]
    context.user_data["lesson_volume"] = parts[1] if len(parts) > 1 else ""
    context.user_data["lesson_unit"] = parts[2] if len(parts) > 2 else ""
    context.user_data["lesson_state"] = "save"

    groups = db.get_all_groups()
    group_list = "\n".join(f"  ID `{g['id']}` — {g['name']}" for g in groups) or "  (hech qanday guruh yo'q)"

    await update.message.reply_text(
        f"✅ Mavzu saqlandi: *{context.user_data['lesson_topic']}*\n\n"
        f"📅 Endi kiriting / Now enter:\n"
        f"`YYYY-MM-DD | discussion | <group_id>`\n"
        f"yoki / or\n"
        f"`YYYY-MM-DD | case_review | <group_id>`\n\n"
        f"*Guruhlar / Groups:*\n{group_list}",
        parse_mode=ParseMode.MARKDOWN
    )
    return WAITING_LESSON_DATE


@admin_only
async def list_lessons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = context.args
    chat_id = int(args[0]) if args else update.effective_chat.id
    group = db.get_group_by_chat(chat_id)
    if not group:
        await update.message.reply_text(
            "❌ Guruh topilmadi.\n❌ Group not found.\n\n"
            "Foydalanish: /listlessons [chat_id]"
        )
        return
    lessons = db.get_lessons_for_group(group["id"], upcoming_only=True)
    if not lessons:
        await update.message.reply_text(
            f"📭 *{group['name']}* uchun kelgusi darslar yo'q.\n"
            f"📭 No upcoming lessons for *{group['name']}*.",
            parse_mode=ParseMode.MARKDOWN
        )
        return
    lines = [f"📋 *{group['name']} — Kelgusi darslar:*\n"]
    for l in lessons:
        ltype = "💬 Discussion" if l["lesson_type"] == "discussion" else "🔬 Case Review"
        lines.append(
            f"• ID `{l['id']}` | *{l['lesson_date']}* | {ltype}\n"
            f"  📖 {l['topic']}"
        )
    await update.message.reply_text("\n".join(lines), parse_mode=ParseMode.MARKDOWN)


@admin_only
async def remove_lesson(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = context.args
    if not args:
        await update.message.reply_text(
            "❗ Foydalanish: /removelesson <lesson_id>\n"
            "❗ Usage: /removelesson <lesson_id>"
        )
        return
    try:
        lesson_id = int(args[0])
        db.delete_lesson(lesson_id)
        await update.message.reply_text(
            f"✅ Dars `{lesson_id}` o'chirildi. / Lesson `{lesson_id}` removed.",
            parse_mode=ParseMode.MARKDOWN
        )
    except ValueError:
        await update.message.reply_text("❗ Noto'g'ri ID. / Invalid ID.")


# ── Exams ─────────────────────────────────────────────────────────────────────

@admin_only
async def set_exam(update: Update, context: ContextTypes.DEFAULT_TYPE):
    state = context.user_data.get("exam_state", "ask_name")

    if state == "ask_name":
        await update.message.reply_text(
            "📋 Imtihon nomini kiriting:\n"
            "📋 Enter the exam name:\n\n"
            "_(Masalan: USMLE Step 1 Mock Exam – Week 8)_",
            parse_mode=ParseMode.MARKDOWN
        )
        context.user_data["exam_state"] = "ask_date"
        return WAITING_EXAM_NAME

    elif state == "ask_date":
        context.user_data["exam_name"] = update.message.text.strip()

        groups = db.get_all_groups()
        group_list = "\n".join(f"  ID `{g['id']}` — {g['name']}" for g in groups)

        await update.message.reply_text(
            f"✅ Imtihon nomi: *{context.user_data['exam_name']}*\n\n"
            f"📅 Kiriting / Enter:\n"
            f"`YYYY-MM-DD | <group_id> | Tavsif (ixtiyoriy)`\n\n"
            f"*Guruhlar / Groups:*\n{group_list}",
            parse_mode=ParseMode.MARKDOWN
        )
        context.user_data["exam_state"] = "save"
        return WAITING_EXAM_DATE

    elif state == "save":
        parts = [p.strip() for p in update.message.text.strip().split("|")]
        if len(parts) < 2:
            await update.message.reply_text(
                "❗ Format: YYYY-MM-DD | <group_id> | Tavsif (ixtiyoriy)"
            )
            return WAITING_EXAM_DATE

        exam_date = parts[0]
        try:
            group_id = int(parts[1])
        except ValueError:
            await update.message.reply_text("❗ Noto'g'ri guruh ID.")
            return WAITING_EXAM_DATE

        description = parts[2] if len(parts) > 2 else ""
        exam_name = context.user_data.get("exam_name", "")
        db.add_exam(group_id, exam_date, exam_name, description)
        context.user_data.clear()
        await update.message.reply_text(
            f"✅ Imtihon qo'shildi! / Exam added!\n\n"
            f"📋 *{exam_name}*\n"
            f"📅 {exam_date}",
            parse_mode=ParseMode.MARKDOWN
        )
        return ConversationHandler.END


@admin_only
async def list_exams(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = context.args
    chat_id = int(args[0]) if args else update.effective_chat.id
    group = db.get_group_by_chat(chat_id)
    if not group:
        await update.message.reply_text("❌ Guruh topilmadi. / Group not found.")
        return
    exams = db.get_exams_for_group(group["id"], upcoming_only=True)
    if not exams:
        await update.message.reply_text(
            f"📭 *{group['name']}* uchun kelgusi imtihonlar yo'q.\n"
            f"📭 No upcoming exams for *{group['name']}*.",
            parse_mode=ParseMode.MARKDOWN
        )
        return
    lines = [f"📋 *{group['name']} — Imtihonlar:*\n"]
    for e in exams:
        lines.append(f"• ID `{e['id']}` | *{e['exam_date']}* — {e['exam_name']}")
    await update.message.reply_text("\n".join(lines), parse_mode=ParseMode.MARKDOWN)


@admin_only
async def remove_exam(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = context.args
    if not args:
        await update.message.reply_text(
            "❗ Foydalanish: /removeexam <exam_id>\n"
            "❗ Usage: /removeexam <exam_id>"
        )
        return
    try:
        exam_id = int(args[0])
        db.delete_exam(exam_id)
        await update.message.reply_text(
            f"✅ Imtihon `{exam_id}` o'chirildi. / Exam `{exam_id}` removed.",
            parse_mode=ParseMode.MARKDOWN
        )
    except ValueError:
        await update.message.reply_text("❗ Noto'g'ri ID. / Invalid ID.")


# ── Broadcast ─────────────────────────────────────────────────────────────────

@admin_only
async def broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    state = context.user_data.get("broadcast_state", "ask_message")

    if state == "ask_message":
        await update.message.reply_text(
            "📢 Barcha guruhlarga yuboriladigan xabarni kiriting:\n"
            "📢 Enter the message to send to all groups:"
        )
        context.user_data["broadcast_state"] = "send"
        return WAITING_BROADCAST

    elif state == "send":
        text = update.message.text.strip()
        groups = db.get_all_groups()
        sent, failed = 0, 0
        for group in groups:
            try:
                await context.bot.send_message(
                    chat_id=group["chat_id"],
                    text=f"📢 *Xabar / Announcement*\n\n{text}",
                    parse_mode=ParseMode.MARKDOWN
                )
                sent += 1
            except Exception as e:
                logger.warning("Failed to send to %s: %s", group["chat_id"], e)
                failed += 1
        context.user_data.clear()
        await update.message.reply_text(
            f"✅ Yuborildi: {sent} ta guruh\n"
            f"❌ Xatolik: {failed} ta guruh\n\n"
            f"✅ Sent to: {sent} group(s)\n"
            f"❌ Failed: {failed} group(s)"
        )
        return ConversationHandler.END
