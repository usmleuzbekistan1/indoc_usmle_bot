# USMLE Academy Telegram Bot — Setup Guide

## What this bot does

| When | What the bot sends |
|------|--------------------|
| 60 min before lesson | Reminder with attendance button |
| 10 min before lesson | Final reminder |
| Lesson start time | "Lesson has started!" + check-in button |
| 90 min after start | Post-lesson summary + attendance report |
| 7, 3, 1 days before exam | Exam countdown notification |
| Exam day | "Exam is today!" alert |

All messages are bilingual: **Uzbek + English**.

---

## Step 1 — Get your Bot Token

1. Open Telegram and search for **@BotFather**
2. Send `/newbot`
3. Choose a name: e.g. `USMLE Academy Bot`
4. Choose a username: e.g. `usmle_academy_bot`
5. BotFather gives you a token like: `7123456789:AAHxxx...`
6. Copy it — you need it in Step 3.

---

## Step 2 — Find your Admin ID

1. Open Telegram and search for **@userinfobot**
2. Send `/start`
3. It replies with your user ID (a number like `987654321`)
4. Copy it.

---

## Step 3 — Install & configure

```bash
# Clone / copy the bot folder to your server
cd usmle_bot

# Install dependencies
pip install -r requirements.txt

# Edit config.py — set your token and admin ID
nano config.py
```

In `config.py`, change these two lines:
```python
BOT_TOKEN = "7123456789:AAHxxx..."   # ← your token from BotFather
ADMIN_IDS = [987654321]              # ← your Telegram user ID
```

Also check the lesson time:
```python
DEFAULT_LESSON_HOUR   = 10   # Change to your actual lesson start hour (24h)
DEFAULT_LESSON_MINUTE = 0
TIMEZONE = "Asia/Tashkent"   # Already set for Tashkent
```

---

## Step 4 — Run the bot

```bash
python bot.py
```

You should see: `Bot started. Polling…`

---

## Step 5 — Register your groups

1. **Add the bot to each Telegram group** (make it an admin so it can post)
2. In each group, send: `/addgroup`
3. The bot asks for the group name — type it and send
4. The group is now registered ✅

Repeat for all 4–10 groups.

---

## Step 6 — Load your content plan (recommended)

Edit `sample_content_plan.csv` with your real USMLE curriculum:

```
week,day,lesson_type,topic,volume,unit,notes
1,1,discussion,Biochemistry Basics,Volume 1,Unit 1,
1,2,case_review,Enzyme Deficiency Cases,Volume 1,Unit 1,
...
```

- **day 1** = Monday (discussion)
- **day 2** = Tuesday (case review)
- **day 3** = Wednesday (discussion)
- **day 4** = Thursday (case review)
- **day 5** = Friday (discussion)
- **day 6** = Saturday (case review)

Then import it:
```bash
python import_content_plan.py sample_content_plan.csv --start-date 2025-09-01
```

This automatically creates lessons for **every registered group**.

---

## Step 7 — Add exams

In any group (as admin), send:
```
/addexam
```
Follow the prompts to enter the exam name, date, and group.

---

## Admin commands reference

| Command | What it does |
|---------|-------------|
| `/admin` | Show all admin commands |
| `/addgroup` | Register this chat as a group |
| `/listgroups` | Show all registered groups |
| `/removegroup <chat_id>` | Remove a group |
| `/addlesson` | Add a single lesson manually |
| `/listlessons` | Show upcoming lessons for this group |
| `/removelesson <id>` | Delete a lesson |
| `/addexam` | Add an exam |
| `/listexams` | Show upcoming exams |
| `/removeexam <id>` | Delete an exam |
| `/broadcast` | Send a message to ALL groups |
| `/cancel` | Cancel current action |

---

## Student commands

| Command | What it does |
|---------|-------------|
| `/start` | Welcome message |
| `/help` | Show commands |
| `/schedule` | Show upcoming lessons |
| `/checkin` | Check in to today's lesson |

---

## Running 24/7 on a server (Railway — free)

1. Go to **railway.app** and sign up
2. Create a new project → Deploy from GitHub (or upload files)
3. Add environment variables:
   - `BOT_TOKEN` = your token
   - `ADMIN_IDS` = your user ID
4. Set start command: `python bot.py`
5. Deploy ✅

---

## Running on your own Linux server (systemd)

```bash
# Create service file
sudo nano /etc/systemd/system/usmle_bot.service
```

```ini
[Unit]
Description=USMLE Academy Telegram Bot
After=network.target

[Service]
WorkingDirectory=/home/youruser/usmle_bot
ExecStart=/usr/bin/python3 bot.py
Restart=always
Environment=BOT_TOKEN=YOUR_TOKEN_HERE
Environment=ADMIN_IDS=987654321

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable usmle_bot
sudo systemctl start usmle_bot
sudo systemctl status usmle_bot
```

---

## Attendance reports

After each lesson (90 min after start), the bot automatically posts
an attendance report showing who checked in. You can also view stats
by listing lessons with `/listlessons`.

---

## Need help?

Contact your developer or open the bot's README on GitHub.
