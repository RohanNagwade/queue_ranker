# Football Match Queue Registration

A real-time, race-condition-free football player registration web app built with **Streamlit**. Replaces the error-prone WhatsApp copy-paste registration flow with atomic, first-come-first-served (FCFS) queue assignment.

## Problem Solved

When multiple people edit and resend a shared WhatsApp player list at the same time, later messages can overwrite earlier registrations. This app eliminates that entirely: users only enter their name and click **Join Queue** — the server assigns queue numbers atomically.

## Features

- **Thread-safe FCFS registration** — no duplicate, skipped, or overwritten queue numbers
- **In-memory storage** — no database required; data lives for the session only
- **Confirmed vs Waiting list** — admin-configurable capacity
- **Automatic promotion** — when a confirmed player is removed, the first waiting player is promoted (queue numbers never change)
- **Auto-refreshing queue** — updates every 3 seconds for all viewers
- **Admin panel** — capacity, open/close registration, remove players, reset session
- **Exports** — CSV, JSON, and WhatsApp-formatted text with one-click copy
- **Search** — filter the queue by player name
- **Live statistics** — total, confirmed, waiting counts
- **Dark mode compatible** — works with Streamlit light and dark themes

## Project Structure

```
app.py              # Streamlit UI
queue_manager.py    # Thread-safe queue logic
models.py           # Player dataclass and enums
utils.py            # Formatting helpers
export.py           # CSV, JSON, WhatsApp export
requirements.txt
README.md
```

## Quick Start

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Open the URL shown in your terminal (typically `http://localhost:8501`).

## Admin access

The admin sidebar (capacity, remove players, reset, export) is **password-protected**. Players only see the registration form and queue.

### Local setup

1. Copy the example secrets file:

```bash
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
```

2. Edit `.streamlit/secrets.toml` and set your password:

```toml
[admin]
password = "your-secret-password"
```

3. Restart Streamlit, open the sidebar, enter the password under **Admin Login**.

Alternatively, set an environment variable:

```bash
export ADMIN_PASSWORD="your-secret-password"
streamlit run app.py
```

### Streamlit Cloud

In your app dashboard go to **Settings → Secrets** and add:

```toml
[admin]
password = "your-secret-password"
```

### Security notes

- Never commit `.streamlit/secrets.toml` to git (it is in `.gitignore`).
- Auth is **per browser session** — good enough for a football group admin, not enterprise-grade.
- Share the **app link** with players; keep the **admin password** private (DM only).

## Usage

### Players

1. Enter your name in the registration form.
2. Click **Join Queue**.
3. Your queue number and status (Confirmed or Waiting) appear immediately.
4. The queue table below refreshes automatically.

### Admin (sidebar)

| Action | Description |
|--------|-------------|
| Set capacity | Maximum confirmed players (default: 14) |
| Open / Close | Toggle registration |
| Remove player | Removes a player; promotes first waiting if needed |
| Reset session | Clears all data and restarts |
| Export | Download CSV, JSON, or WhatsApp list |

## Concurrency Design

All registration and admin mutations go through a single `threading.Lock()` in `QueueManager`. Queue number assignment happens inside the lock:

```python
with self._lock:
    queue_number = self._next_queue_number
    self._next_queue_number += 1
    # ... create and append player
```

This guarantees strict FCFS ordering even when many users click **Join Queue** simultaneously.

## Requirements

- Python 3.10+
- Streamlit 1.33+ (uses `@st.fragment(run_every=…)` for auto-refresh)
- Pandas 2.0+
