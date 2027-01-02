# PomoTask

A full-stack productivity app combining **Pomodoro time tracking**, **task management**, **goal planning**, and a **calendar** view — built with React Native (Expo) on the frontend and Django REST Framework + MongoDB on the backend.

---

## Screenshots

### Login
![Login Screen](screenshots/login.png)

### Tasks
![Tasks Screen](screenshots/tasks.png)

### Pomodoro Timer
![Pomodoro Timer](screenshots/pomodoro.png)

### Calendar
![Calendar Screen](screenshots/calendar.png)

### Goals
![Goals Screen](screenshots/goals.png)

---

## Features

### Task Management
- Create, edit, and complete tasks with a quick-add bar at the bottom
- Filter tasks by **My Day**, **Important**, **Planned**, and **History**
- Tag tasks and pin tags to the home sidebar for quick filtering
- Per-task metadata: due date, planned date, time range, time estimate, tags
- Mark tasks as important (starred) or part of My Day (lightbulb)
- Create standalone repeating tasks with daily, selected weekday, every N days, weekly or monthly schedules. Weekly and monthly planned days are optional. Set a due date when creating a repeating task.
- Repeating tasks are generated as needed. The task list shows the next occurrence when there is no open occurrence in the series.
- Repeating task cards show a repeat chip with their frequency, such as **Every 2 weeks**.
- Editing a repeating task includes a **Change all occurrences** checkbox. When selected, repeatable task details (title, importance, time, notes, tags, and goal) update the series defaults and open occurrences from that date forward. Completion state, occurrence dates, and completed occurrences remain unchanged.
- My Day drag-and-drop order is saved per calendar day. Other task views keep their own saved order.
- Task edits, schedule changes, completion changes, timer actions, and task ordering are appended to a backend-only task history collection.
- When a task due date changes, its schedule status defaults to **Postponed** or **Preponed** based on the direction of the move. Task edit allows the status to be overridden. Calendar drag-and-drop derives it in the backend.
- Completing a task before its planned start date or start time marks it **Preponed**.

### Points
- Track habits by marking scheduled daily or periodic items as achieved.
- Configure repeat intervals and optional weekly or monthly planned days. Enable **Show as task** when adding or editing an item to include it in Tasks and Calendar, and set its planned time range.
- Remove an item from **Manage items** using the trash icon. Previous results remain in the dashboard history and open linked tasks are hidden.
- The dashboard shows monthly achievement overall and by item. Weekly periods run Sunday through Saturday, and monthly periods follow calendar months.

### Pomodoro Timer
- Per-task overall time tracker (hours:minutes:seconds stopwatch)
- Built-in Pomodoro cycle: 4 focus sessions → long break (auto-advance)
- Configurable focus / short break / long break durations via settings modal
- Progress bar and cycle indicators
- Timer state synced to the backend so it persists across sessions
- Audio alert when a session ends

### Calendar
- FullCalendar integration with **Day**, **Week**, **Month**, and **List** views
- Tasks and activities rendered as colour-coded events
- **Drag-and-drop** to reschedule tasks (snaps to 15-minute intervals)
- Click or drag an empty slot to create a task; **Shift + drag** to log an activity
- Live "now" indicator
- Completed tasks remain visible and use green styling, like achieved Point tasks.

### Goals
- **Yearly goals** — set objectives for the year; browse across multiple years
- **Monthly goals** — break yearly goals into monthly milestones; browse by month
- Animated progress bars on the dashboard show monthly goal completion
- Full CRUD with inline edit/delete

### Analytics Dashboard
- Pie chart: **Planned vs Unplanned** tasks
- Pie chart: **Today's Progress** (Todo vs Done)
- Pie chart: **Task Schedule Status** (On Time, Postponed, and Preponed tasks)
- Monthly goals progress list with animated bars
- Monthly Points achievement, including per-item totals and percentages

Schedule-change counts use the task's saved `schedule_change_status`; the dashboard does not recalculate status on each request. The backend-only `TaskHistory` collection stores one append-only event per task action with a task ID, title snapshot, event type, source, timestamp, and a native MongoDB array of field-level before/after values. Empty-value equivalences are normalized to avoid no-op entries, and `initial_due_date` stays internal. It is not exposed in the UI yet.

### My Day widgets
- The Windows desktop panel shows open My Day tasks and refreshes every 15 seconds while signed in.
- The Android home-screen widget ships with the Android app and shows open My Day tasks. Background refresh uses Android WorkManager with a 15-minute periodic interval. Android may delay execution depending on device settings and connectivity.
- See [Windows setup](#windows-my-day-panel) and [Android setup](#android-my-day-widget).

---

## Tech Stack

### Frontend
| Library | Purpose |
|---|---|
| React Native 0.81 + Expo 54 | Cross-platform mobile & web app |
| Expo Router 6 | File-based routing |
| React Native Paper | Material Design UI components |
| FullCalendar 6 | Interactive calendar (web) |
| react-native-chart-kit | Pie charts |
| Lucide React Native | Icon set |
| Axios | HTTP client |
| dayjs | Date manipulation |

### Backend
| Library | Purpose |
|---|---|
| Django 4.1 | Web framework |
| Django REST Framework 3.15 | REST API |
| MongoDB + djongo / mongoengine | Database |
| PyJWT | Authentication |
| APScheduler | Background job scheduling |
| Google API Python Client | Google Calendar integration |
| Docker | Containerised deployment |

---

## Project Structure

```
Pomotask/
├── react-native/          # Expo React Native frontend
│   ├── app/
│   │   ├── (tabs)/
│   │   │   ├── index.tsx      # Tasks screen
│   │   │   ├── dashboard.tsx  # Analytics dashboard
│   │   │   ├── goals.tsx      # Goals screen
│   │   │   └── calendar.tsx   # Calendar screen
│   │   ├── pomodoro.tsx       # Pomodoro timer
│   │   └── login.tsx          # Login screen
│   ├── components/            # Reusable UI components
│   ├── src/                   # API clients, contexts, utilities
│   └── assets/                # Images, sounds
│
├── django/                # Django REST backend
│   ├── Task/              # Task app (CRUD, timer, tags)
│   ├── Goal/              # Goal app (yearly & monthly)
│   ├── General/           # Dashboard & analytics
│   ├── PomoTask/          # Project settings
│   ├── Dockerfile
│   └── requirements.txt
│
└── screenshots/           # App screenshots (add yours here)
```

---

## Getting Started

### Backend

```bash
cd django

# Create and activate virtual environment
python -m venv .venv
.venv\Scripts\activate      # Windows
# source .venv/bin/activate # macOS/Linux

pip install -r requirements.txt

# Configure environment variables (see .env.example)
python manage.py migrate
python manage.py runserver
```

### Frontend

```bash
cd react-native
npm install

npm run web       # Run in browser
npm run android   # Run on Android
npm run ios       # Run on iOS (macOS only)
```

### Everything with Docker Compose

A single [`docker-compose.yml`](docker-compose.yml) at the repo root builds and runs
MongoDB, the Django backend, and the React Native web frontend together:

Copy `.env.example` to `.env` at the repository root, then fill in the values required by Compose. In addition to the Mongo credentials, set `SECRET_KEY`, `DB_USER`, `DB_PASSWORD`, `AUTH_USERNAME`, `AUTH_PASSWORD`, `JWT_SECRET`, `EXPO_PUBLIC_API_BASE_URL_MS1` and `EXPO_PUBLIC_API_BASE_URL_MS2`. The DB user and password must match the Mongo root credentials for a fresh database. Set the API URLs before building the web image. For local development, also copy `django/.env.example` and `react-native/.env.example` to their respective `.env` files.

```powershell
Copy-Item .env.example .env
# Edit .env before continuing
docker compose up -d --build
docker compose ps
```

| Service | Container | Host Port |
|---|---|---|
| MongoDB | `pomotask_mongo` | **27017** |
| Django backend | `pomotask_django` | **4310** |
| React Native web | `pomotask_react_native` | **4392** |

Mongo data is persisted in the named volume `pomotask_mongo_data` (mapped to
`/data/db`), so it survives `docker compose down` / container recreation — only
`docker compose down -v` removes it. The `django` service's `DB_HOST` is pinned to
`mongo` in `docker-compose.yml` so it always reaches the database over the compose
network, regardless of any other `DB_HOST` value.

Open the web app at [http://localhost:4392](http://localhost:4392). To rebuild and apply changes to running containers, use `docker compose up -d --build`. To build only, use `docker compose build django react-native`.

### Windows My Day panel

The panel uses Windows PowerShell 5.1 and WPF. Set `EXPO_PUBLIC_API_BASE_URL_MS1` in `react-native/.env` to the backend API URL. From the repository root, launch it with

```powershell
wscript.exe //B //NoLogo "windows-widget\Launch My Day.js"
```

Sign in on first launch. The panel restores the saved session for the same Windows account and API URL. Drag the header to move it and press **Alt+F4** to close it. For automatic startup, place a shortcut to the launcher in the Windows Startup folder (`shell:startup`). See the [panel README](windows-widget/README.md) for details.

### Android My Day widget

Set `EXPO_PUBLIC_API_BASE_URL_MS1` in `react-native/.env` to a reachable HTTPS backend URL before building. Install the Android app built from this project, sign in, then add **My Day** from the launcher’s widget picker. The widget is included in the app APK. Background updates require connectivity and may be delayed by Android’s battery restrictions.

For a local Android development build, run

```powershell
Set-Location react-native
npm install
npm run android
```

For a release build with the Android SDK and Gradle configured, run `.\gradlew.bat assembleRelease` from `react-native/android` on Windows. The APK is under `app/build/outputs/apk/release/`. Rebuild after changing the API URL or native widget code.

### Scheduled notifications and backups

The Django container starts cron automatically. It checks task reminders and the daily plan every minute using the notification commands in `django/crontab_reminders`. Set `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` and `NOTIFICATION_TIMEZONE` in the root `.env` to enable Telegram delivery and select the local timezone.

The Telegram daily plan lists each timed task as `HH:mm · Task title` and groups tasks without a start time under **No time set**. Titles wrap naturally on mobile. Use `python manage.py daily_plan_notification --dry-run` from the Django directory to check the scheduled send time without sending a message.

The backup job runs daily at 02:00 container time from `django/crontab_backup`. Configure `DROPBOX_REFRESH_TOKEN`, `DROPBOX_APP_KEY` and `DROPBOX_APP_SECRET` in the root `.env` for Dropbox uploads. A short-lived `DROPBOX_ACCESS_TOKEN` is also supported. Backups are organized under `/DB Backups/Pomotask/YYYY-MM/`. If Dropbox is unconfigured, the job skips the backup. Logs are in `/var/log/pomotask_reminders.log`, `/var/log/pomotask_daily_plan.log` and `/var/log/pomotask_backup.log` inside the Django container.

---

## Adding Screenshots

Place your screenshots in the `screenshots/` folder using these filenames:

| File | Screen |
|---|---|
| `screenshots/login.png` | Login screen |
| `screenshots/tasks.png` | Tasks list |
| `screenshots/pomodoro.png` | Pomodoro timer |
| `screenshots/calendar.png` | Calendar view |
| `screenshots/goals.png` | Goals screen |
| `screenshots/dashboard.png` | Analytics dashboard |

---

## CI/CD Deployment (Jenkins)

The repo root contains a single [`Jenkinsfile`](Jenkinsfile) that replaces the old
`django/docker.bat` + manual `react-native` build workflow. One pipeline run drives
[`docker-compose.yml`](docker-compose.yml) to build both app images and (re)start all
three containers — MongoDB, Django, and the React Native web frontend.

### Prerequisites on the Jenkins agent
- Docker **and** the Docker Compose plugin (`docker compose` CLI) installed, with the
  Jenkins service/user allowed to run `docker` commands (e.g. added to the `docker`
  group on Linux)
- Network access to pull the base images (`mongo:7`, `python:3.10-slim`,
  `node:20-alpine`, `nginx:stable-alpine`) and to reach this Git repository

### Credentials to configure in Jenkins

`docker-compose.yml` reads its variables from the root `.env`. The frontend API
URLs are passed as build arguments and included in the static web bundle at build
time. The pipeline also writes the backend and frontend `.env` files from Jenkins
credentials. Create these under **Manage Jenkins → Credentials**:

| Credential ID | Type | Contents |
|---|---|---|
| `pomotask-root-env` | Secret file | Full root `.env`, including all required Compose variables listed in [Everything with Docker Compose](#everything-with-docker-compose). Add optional notification and backup variables here as needed. |
| `pomotask-django-env` | Secret file | Full contents of `django/.env` — see `django/.env.example` for the keys: `ALLOWED_HOSTS`, `SECRET_KEY`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `AUTH_USERNAME`, `AUTH_PASSWORD`, `JWT_SECRET`, `JWT_EXPIRY_MINUTES`, `MONGO_CONTAINER_ID`, `MONGO_ADMIN_USER`, `MONGO_ADMIN_PASSWORD`, `BACKUP_EMAIL`, `GMAIL_APP_PASSWORD` |
| `pomotask-react-native-env` | Secret file | Full contents of `react-native/.env` — see `react-native/.env.example` for the keys: `EXPO_PUBLIC_API_BASE_URL_MS1`, `EXPO_PUBLIC_API_BASE_URL_MS2` |

If the Jenkins job pulls this repository over SSH/HTTPS with restricted access, also
add a **Username with password** or **SSH key** credential and select it in the job's
*Pipeline → SCM* configuration (this is separate from the three secret files above and
isn't referenced inside the `Jenkinsfile` itself).

### Setting up the pipeline job
1. In Jenkins, create a new **Pipeline** job (or a **Multibranch Pipeline** if you
   want every branch built automatically).
2. Under **Pipeline**, set *Definition* to **Pipeline script from SCM**, choose **Git**,
   point it at this repository, and set the script path to `Jenkinsfile`.
3. Add the three **Secret file** credentials listed above (`pomotask-root-env`,
   `pomotask-django-env`, `pomotask-react-native-env`) before the first run.
4. Run the job. On success it will:
   - write the root `.env`, `django/.env`, and `react-native/.env` from the secret
     file credentials
   - run `docker compose up -d --build`, which builds the `django` and
     `react-native` images, pulls `mongo:7` if needed, and (re)creates all three
     containers — publishing the backend on port **4310** and the frontend on
     port **4392**
   - prune dangling images left over from the previous build
5. (Optional) Add a webhook or polling trigger on the job to redeploy automatically
   on every push to `master`.

### Notes
- The pipeline assumes a Linux Jenkins agent (`sh` steps). If your agent is Windows,
  replace the `sh` blocks in `Jenkinsfile` with `bat` equivalents.
- MongoDB is now managed by `docker-compose.yml` itself, with its data persisted in
  the named volume `pomotask_mongo_data` — it survives container recreation and
  agent reboots. `MONGO_CONTAINER_ID` in `django/.env` (used only by the unrelated
  `django/db_backup.sh` script) should be set to `pomotask_mongo`.
- All three services use `restart: unless-stopped`, so they come back up after an
  agent reboot without needing the pipeline to run again.
