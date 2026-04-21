# 🎓 EventHub — College Event Registration System

A full-featured Flask web application for managing college events.

## Features
- ✅ User Registration & Login (with password hashing)
- ✅ Browse & Search Events by category
- ✅ Event Registration with capacity limits
- ✅ Email Confirmation on signup & registration
- ✅ Admin Panel (create, edit, delete events; manage users)
- ✅ SQLite database (no setup needed)
- ✅ Responsive dark-themed UI

---

## Setup Instructions

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure Email (optional but recommended)
Open `app.py` and update these lines with your Gmail credentials:
```python
app.config['MAIL_USERNAME'] = 'your-email@gmail.com'
app.config['MAIL_PASSWORD'] = 'your-app-password'   # Gmail App Password
app.config['MAIL_DEFAULT_SENDER'] = 'your-email@gmail.com'
```
> To generate a Gmail App Password: Google Account → Security → 2-Step Verification → App Passwords

### 3. Run the app
```bash
python app.py
```

Open your browser and go to: **http://127.0.0.1:5000**

---

## Default Admin Account
| Field    | Value              |
|----------|--------------------|
| Email    | admin@college.edu  |
| Password | admin123           |

> ⚠️ Change the admin password after first login in production!

---

## Project Structure
```
event_registration/
├── app.py                  # Main application + all routes
├── requirements.txt        # Python dependencies
├── instance/
│   └── events.db           # SQLite database (auto-created)
└── templates/
    ├── base.html           # Layout with nav
    ├── index.html          # Homepage
    ├── login.html          # Login page
    ├── register.html       # Sign up page
    ├── dashboard.html      # User dashboard
    ├── events.html         # Events listing
    ├── event_detail.html   # Single event page
    └── admin/
        ├── dashboard.html  # Admin panel
        ├── new_event.html  # Create event form
        └── edit_event.html # Edit event form
```

---

## Routes Overview
| Route | Description |
|-------|-------------|
| `/` | Homepage with featured events |
| `/events` | All events with search & filter |
| `/event/<id>` | Event details + register button |
| `/register` | Create new account |
| `/login` | Login page |
| `/dashboard` | User's registered events |
| `/admin` | Admin panel (admin only) |
| `/admin/event/new` | Create new event (admin only) |
