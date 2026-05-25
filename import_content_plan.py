"""
Content plan importer.

The admin creates a simple CSV file with the full USMLE content plan,
then runs this script to bulk-load it into the database and
auto-generate lessons for each registered group.

CSV format (with header):
  week,day,lesson_type,topic,volume,unit,notes

  - week:         1, 2, 3, ...
  - day:          1-6 within the week (1=Mon-equivalent, 6=Sat-equivalent)
  - lesson_type:  discussion | case_review
  - topic:        lesson topic
  - volume:       e.g. "Volume 1" (optional)
  - unit:         e.g. "Unit 3" (optional)
  - notes:        any notes (optional)

Usage:
  python import_content_plan.py content_plan.csv --start-date 2025-09-01
  python import_content_plan.py content_plan.csv --start-date 2025-09-01 --clear

The script maps each week/day to a real calendar date starting from --start-date
(which should be a Monday) and inserts lessons for every registered group.
"""

import csv
import sys
import argparse
from datetime import date, timedelta
import database as db

# Week schedule mapping:
# Day 1 = Monday    (discussion)
# Day 2 = Tuesday   (case_review)
# Day 3 = Wednesday (discussion)
# Day 4 = Thursday  (case_review)
# Day 5 = Friday    (discussion)
# Day 6 = Saturday  (case_review)
DAY_OFFSET = {1: 0, 2: 1, 3: 2, 4: 3, 5: 4, 6: 5}  # day_number -> days after Monday


def day_to_date(start_monday: date, week: int, day: int) -> date:
    week_offset = (week - 1) * 7
    day_offset = DAY_OFFSET.get(day, 0)
    return start_monday + timedelta(days=week_offset + day_offset)


def run(csv_path: str, start_date_str: str, clear: bool):
    db.init_db()

    start_date = date.fromisoformat(start_date_str)
    if start_date.weekday() != 0:
        print("⚠️  Warning: start-date is not a Monday. Dates may be misaligned.")

    if clear:
        db.clear_content_plan()
        print("🗑  Existing content plan cleared.")

    groups = db.get_all_groups()
    if not groups:
        print("⚠️  No groups registered yet. Lessons won't be created for groups.")

    inserted_plan = 0
    inserted_lessons = 0

    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            week    = int(row["week"])
            day     = int(row["day"])
            ltype   = row["lesson_type"].strip()
            topic   = row["topic"].strip()
            volume  = row.get("volume", "").strip()
            unit    = row.get("unit", "").strip()
            notes   = row.get("notes", "").strip()

            # Save to content_plan table
            db.add_content_plan_entry(week, day, ltype, topic, volume, unit, notes)
            inserted_plan += 1

            # Calculate real date
            lesson_date = day_to_date(start_date, week, day).isoformat()

            # Create lesson for every group
            for group in groups:
                db.add_lesson(group["id"], lesson_date, ltype, topic, volume, unit)
                inserted_lessons += 1

    print(f"✅ Content plan: {inserted_plan} entries imported.")
    print(f"✅ Lessons created: {inserted_lessons} across {len(groups)} group(s).")
    print(f"   Start date: {start_date_str}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Import USMLE content plan from CSV")
    parser.add_argument("csv_file", help="Path to CSV file")
    parser.add_argument("--start-date", required=True,
                        help="Start date (YYYY-MM-DD, must be a Monday)")
    parser.add_argument("--clear", action="store_true",
                        help="Clear existing content plan before importing")
    args = parser.parse_args()
    run(args.csv_file, args.start_date, args.clear)
