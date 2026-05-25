"""
Bilingual message templates — Uzbek & English.
All user-facing strings live here.
"""

# ── Lesson reminders ──────────────────────────────────────────────────────────

def before_lesson(topic: str, lesson_type: str, minutes: int,
                  volume: str = "", unit: str = "") -> str:
    type_uz = "Muhokama darsi" if lesson_type == "discussion" else "Klinik holat ko'rish darsi"
    type_en = "Discussion lesson" if lesson_type == "discussion" else "Case review lesson"
    vol_line = f"\n📚 *Volume / Bo'lim:* {volume}" if volume else ""
    unit_line = f"\n📖 *Unit:* {unit}" if unit else ""
    return (
        f"⏰ *{minutes} daqiqadan so'ng dars boshlanadi!*\n"
        f"⏰ *Lesson starts in {minutes} minutes!*\n\n"
        f"📋 *{type_uz} / {type_en}*\n"
        f"🔬 *Mavzu / Topic:* {topic}"
        f"{vol_line}{unit_line}\n\n"
        f"✅ Ishtirok etishingizni tasdiqlang: /checkin\n"
        f"✅ Confirm your attendance: /checkin"
    )


def lesson_started(topic: str, lesson_type: str, volume: str = "", unit: str = "") -> str:
    type_uz = "Muhokama darsi" if lesson_type == "discussion" else "Klinik holat ko'rish"
    type_en = "Discussion" if lesson_type == "discussion" else "Case Review"
    vol_line = f"\n📚 *Volume / Bo'lim:* {volume}" if volume else ""
    unit_line = f"\n📖 *Unit:* {unit}" if unit else ""
    return (
        f"🟢 *DARS BOSHLANDI! / LESSON HAS STARTED!*\n\n"
        f"📋 *{type_uz} / {type_en}*\n"
        f"🔬 *Mavzu / Topic:* {topic}"
        f"{vol_line}{unit_line}\n\n"
        f"📝 Hozir kirish: /checkin\n"
        f"📝 Check in now: /checkin\n\n"
        f"Omad tilaymiz! 💪 Good luck! 💪"
    )


def after_lesson(topic: str, lesson_type: str) -> str:
    type_uz = "muhokama darsi" if lesson_type == "discussion" else "klinik holat ko'rish darsi"
    type_en = "discussion lesson" if lesson_type == "discussion" else "case review lesson"
    return (
        f"✅ *Dars tugadi / Lesson completed!*\n\n"
        f"Bugungi *{type_uz}* ({topic}) yakunlandi.\n"
        f"Today's *{type_en}* ({topic}) is done.\n\n"
        f"📌 *Eslatma / Reminder:*\n"
        f"• Savol bankidagi tegishli savollarni ishlang 📝\n"
        f"• Complete the relevant question bank exercises 📝\n"
        f"• Keyingi darsga tayyorlaning 📖\n"
        f"• Prepare for the next session 📖\n\n"
        f"Savollaringiz bo'lsa, bu guruhga yozing! 💬\n"
        f"Post your questions in this group! 💬"
    )


# ── Exam notifications ────────────────────────────────────────────────────────

def exam_reminder(exam_name: str, exam_date: str, days_left: int,
                  description: str = "") -> str:
    desc_line = f"\n📄 {description}" if description else ""
    if days_left == 0:
        header_uz = "🚨 BUGUN IMTIHON!"
        header_en = "🚨 EXAM IS TODAY!"
    else:
        header_uz = f"⚠️ Imtihongacha {days_left} kun qoldi!"
        header_en = f"⚠️ {days_left} day(s) until the exam!"
    return (
        f"{header_uz}\n{header_en}\n\n"
        f"📋 *{exam_name}*\n"
        f"📅 *Sana / Date:* {exam_date}"
        f"{desc_line}\n\n"
        f"🎯 Tayyorgarligingizni tekshiring!\n"
        f"🎯 Review your preparation!\n\n"
        f"💪 Hammaga omad! / Good luck everyone!"
    )


# ── Attendance ────────────────────────────────────────────────────────────────

def checkin_success(full_name: str, topic: str) -> str:
    return (
        f"✅ *{full_name}*, siz qayd etildingiz!\n"
        f"✅ *{full_name}*, you are checked in!\n\n"
        f"📖 Bugungi mavzu / Today's topic: *{topic}*\n\n"
        f"Zo'r! Darsda faol bo'ling! 🌟\n"
        f"Great! Stay active in the lesson! 🌟"
    )


def checkin_already(full_name: str) -> str:
    return (
        f"ℹ️ *{full_name}*, siz allaqachon qayd etilgansiz.\n"
        f"ℹ️ *{full_name}*, you are already checked in."
    )


def no_lesson_today() -> str:
    return (
        "❌ Bugun faol dars topilmadi.\n"
        "❌ No active lesson found for today."
    )


def attendance_report(topic: str, lesson_date: str, count: int, names: list) -> str:
    name_list = "\n".join(f"  {i+1}. {n}" for i, n in enumerate(names)) or "  —"
    return (
        f"📊 *Davomat hisoboti / Attendance Report*\n\n"
        f"📖 {topic}\n"
        f"📅 {lesson_date}\n"
        f"👥 Jami / Total: *{count} ta*\n\n"
        f"*Qatnashchilar / Attendees:*\n{name_list}"
    )


# ── Schedule ──────────────────────────────────────────────────────────────────

def schedule_message(lessons: list) -> str:
    if not lessons:
        return (
            "📅 Kelgusi darslar mavjud emas.\n"
            "📅 No upcoming lessons found."
        )
    lines = ["📅 *Kelgusi darslar / Upcoming lessons:*\n"]
    for l in lessons[:10]:
        ltype = "💬 Muhokama" if l["lesson_type"] == "discussion" else "🔬 Klinik holat"
        lines.append(
            f"• *{l['lesson_date']}* — {ltype}\n"
            f"  📖 {l['topic']}"
        )
    return "\n".join(lines)


# ── Admin messages ────────────────────────────────────────────────────────────

ADMIN_HELP = """
🛠 *Admin buyruqlari / Admin commands*

*Guruhlar / Groups:*
/addgroup — Yangi guruh qo'shish / Add a group
/listgroups — Barcha guruhlar / List all groups
/removegroup — Guruhni o'chirish / Remove a group

*Darslar / Lessons:*
/addlesson — Dars qo'shish / Add a lesson
/listlessons — Darslarni ko'rish / List lessons
/removelesson — Dars o'chirish / Remove a lesson

*Imtihonlar / Exams:*
/addexam — Imtihon qo'shish / Add an exam
/listexams — Imtihonlarni ko'rish / List exams
/removeexam — Imtihon o'chirish / Remove an exam

*Boshqa / Other:*
/broadcast — Barcha guruhlarga xabar / Message all groups
/cancel — Amalni bekor qilish / Cancel current action
"""

STUDENT_HELP = """
📚 *USMLE Academy Bot*

/schedule — Kelgusi darslar / Upcoming lessons
/checkin  — Darsga qayd bo'lish / Check in to today's lesson
/help     — Yordam / Help

❓ Savollar uchun admin bilan bog'laning.
❓ Contact your admin for questions.
"""

WELCOME = (
    "👋 *USMLE Academy botiga xush kelibsiz!*\n"
    "👋 *Welcome to USMLE Academy Bot!*\n\n"
    "Bu bot sizga dars jadvalingizdagi barcha yangiliklar,\n"
    "eslatmalar va imtihon xabarlari haqida xabar beradi.\n\n"
    "This bot will notify you about lessons, reminders,\n"
    "and exam announcements.\n\n"
    "/help — Barcha buyruqlar / All commands"
)
