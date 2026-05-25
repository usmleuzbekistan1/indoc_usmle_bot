"""
SQLite database helpers.
All persistent state lives here.
"""

import sqlite3
import logging
from contextlib import contextmanager
from config import DB_PATH

logger = logging.getLogger(__name__)


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    """Create all tables on first run."""
    with get_conn() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS groups (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            chat_id     INTEGER UNIQUE NOT NULL,
            name        TEXT NOT NULL,
            lesson_hour INTEGER DEFAULT 10,
            lesson_min  INTEGER DEFAULT 0,
            active      INTEGER DEFAULT 1,
            created_at  TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS lessons (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id    INTEGER REFERENCES groups(id) ON DELETE CASCADE,
            lesson_date TEXT NOT NULL,           -- YYYY-MM-DD
            lesson_type TEXT NOT NULL,           -- 'discussion' | 'case_review'
            topic       TEXT NOT NULL,
            volume      TEXT,
            unit        TEXT,
            notified_before INTEGER DEFAULT 0,
            notified_start  INTEGER DEFAULT 0,
            notified_after  INTEGER DEFAULT 0,
            created_at  TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS exams (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id    INTEGER REFERENCES groups(id) ON DELETE CASCADE,
            exam_date   TEXT NOT NULL,           -- YYYY-MM-DD
            exam_name   TEXT NOT NULL,
            description TEXT,
            notified_7  INTEGER DEFAULT 0,
            notified_3  INTEGER DEFAULT 0,
            notified_1  INTEGER DEFAULT 0,
            notified_day INTEGER DEFAULT 0,
            created_at  TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS attendance (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            lesson_id   INTEGER REFERENCES lessons(id) ON DELETE CASCADE,
            user_id     INTEGER NOT NULL,
            username    TEXT,
            full_name   TEXT,
            checked_in  TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS content_plan (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            week_number INTEGER NOT NULL,
            day_number  INTEGER NOT NULL,          -- 1-6 within the week
            lesson_type TEXT NOT NULL,
            topic       TEXT NOT NULL,
            volume      TEXT,
            unit        TEXT,
            notes       TEXT
        );
        """)
    logger.info("Database initialised at %s", DB_PATH)


# ── Groups ────────────────────────────────────────────────────────────────────

def upsert_group(chat_id: int, name: str, lesson_hour: int = 10, lesson_min: int = 0):
    with get_conn() as conn:
        conn.execute("""
            INSERT INTO groups (chat_id, name, lesson_hour, lesson_min)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(chat_id) DO UPDATE SET
                name = excluded.name,
                lesson_hour = excluded.lesson_hour,
                lesson_min  = excluded.lesson_min,
                active = 1
        """, (chat_id, name, lesson_hour, lesson_min))


def get_all_groups():
    with get_conn() as conn:
        return conn.execute("SELECT * FROM groups WHERE active = 1").fetchall()


def get_group_by_chat(chat_id: int):
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM groups WHERE chat_id = ? AND active = 1", (chat_id,)
        ).fetchone()


def deactivate_group(chat_id: int):
    with get_conn() as conn:
        conn.execute("UPDATE groups SET active = 0 WHERE chat_id = ?", (chat_id,))


def update_group_time(chat_id: int, hour: int, minute: int):
    with get_conn() as conn:
        conn.execute(
            "UPDATE groups SET lesson_hour=?, lesson_min=? WHERE chat_id=?",
            (hour, minute, chat_id)
        )


# ── Lessons ───────────────────────────────────────────────────────────────────

def add_lesson(group_id: int, lesson_date: str, lesson_type: str,
               topic: str, volume: str = "", unit: str = ""):
    with get_conn() as conn:
        conn.execute("""
            INSERT INTO lessons (group_id, lesson_date, lesson_type, topic, volume, unit)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (group_id, lesson_date, lesson_type, topic, volume, unit))


def get_lessons_for_group(group_id: int, upcoming_only: bool = False):
    with get_conn() as conn:
        if upcoming_only:
            return conn.execute("""
                SELECT * FROM lessons
                WHERE group_id = ? AND lesson_date >= date('now')
                ORDER BY lesson_date
            """, (group_id,)).fetchall()
        return conn.execute(
            "SELECT * FROM lessons WHERE group_id = ? ORDER BY lesson_date",
            (group_id,)
        ).fetchall()


def get_lesson_by_id(lesson_id: int):
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM lessons WHERE id = ?", (lesson_id,)
        ).fetchone()


def delete_lesson(lesson_id: int):
    with get_conn() as conn:
        conn.execute("DELETE FROM lessons WHERE id = ?", (lesson_id,))


def get_todays_lessons():
    with get_conn() as conn:
        return conn.execute("""
            SELECT l.*, g.chat_id, g.name as group_name,
                   g.lesson_hour, g.lesson_min
            FROM lessons l
            JOIN groups g ON g.id = l.group_id
            WHERE l.lesson_date = date('now') AND g.active = 1
        """).fetchall()


def mark_lesson_notified(lesson_id: int, stage: str):
    """stage: 'before' | 'start' | 'after'"""
    col = {"before": "notified_before", "start": "notified_start",
           "after": "notified_after"}.get(stage)
    if col:
        with get_conn() as conn:
            conn.execute(f"UPDATE lessons SET {col} = 1 WHERE id = ?", (lesson_id,))


# ── Exams ─────────────────────────────────────────────────────────────────────

def add_exam(group_id: int, exam_date: str, exam_name: str, description: str = ""):
    with get_conn() as conn:
        conn.execute("""
            INSERT INTO exams (group_id, exam_date, exam_name, description)
            VALUES (?, ?, ?, ?)
        """, (group_id, exam_date, exam_name, description))


def get_exams_for_group(group_id: int, upcoming_only: bool = False):
    with get_conn() as conn:
        if upcoming_only:
            return conn.execute("""
                SELECT * FROM exams
                WHERE group_id = ? AND exam_date >= date('now')
                ORDER BY exam_date
            """, (group_id,)).fetchall()
        return conn.execute(
            "SELECT * FROM exams WHERE group_id = ? ORDER BY exam_date",
            (group_id,)
        ).fetchall()


def delete_exam(exam_id: int):
    with get_conn() as conn:
        conn.execute("DELETE FROM exams WHERE id = ?", (exam_id,))


def get_upcoming_exams_all_groups():
    with get_conn() as conn:
        return conn.execute("""
            SELECT e.*, g.chat_id, g.name as group_name
            FROM exams e
            JOIN groups g ON g.id = e.group_id
            WHERE e.exam_date >= date('now') AND g.active = 1
            ORDER BY e.exam_date
        """).fetchall()


def mark_exam_notified(exam_id: int, days_before: int):
    col_map = {7: "notified_7", 3: "notified_3", 1: "notified_1", 0: "notified_day"}
    col = col_map.get(days_before)
    if col:
        with get_conn() as conn:
            conn.execute(f"UPDATE exams SET {col} = 1 WHERE id = ?", (exam_id,))


# ── Attendance ────────────────────────────────────────────────────────────────

def record_checkin(lesson_id: int, user_id: int, username: str, full_name: str):
    with get_conn() as conn:
        existing = conn.execute(
            "SELECT id FROM attendance WHERE lesson_id=? AND user_id=?",
            (lesson_id, user_id)
        ).fetchone()
        if not existing:
            conn.execute("""
                INSERT INTO attendance (lesson_id, user_id, username, full_name)
                VALUES (?, ?, ?, ?)
            """, (lesson_id, user_id, username, full_name))
            return True
        return False  # already checked in


def get_attendance(lesson_id: int):
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM attendance WHERE lesson_id = ? ORDER BY checked_in",
            (lesson_id,)
        ).fetchall()


def get_attendance_stats(group_id: int):
    with get_conn() as conn:
        return conn.execute("""
            SELECT a.full_name, a.username, COUNT(*) as sessions_attended
            FROM attendance a
            JOIN lessons l ON l.id = a.lesson_id
            WHERE l.group_id = ?
            GROUP BY a.user_id
            ORDER BY sessions_attended DESC
        """, (group_id,)).fetchall()


# ── Content plan ──────────────────────────────────────────────────────────────

def add_content_plan_entry(week: int, day: int, lesson_type: str,
                           topic: str, volume: str = "", unit: str = "", notes: str = ""):
    with get_conn() as conn:
        conn.execute("""
            INSERT INTO content_plan (week_number, day_number, lesson_type, topic, volume, unit, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (week, day, lesson_type, topic, volume, unit, notes))


def get_content_plan():
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM content_plan ORDER BY week_number, day_number"
        ).fetchall()


def clear_content_plan():
    with get_conn() as conn:
        conn.execute("DELETE FROM content_plan")
