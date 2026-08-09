# TrekManager 🏔️

A Flask-based Trekking Management Application with three roles: **Admin**, **Trek Staff**, and **Trekker (User)**. Features a retro terminal UI theme.

---

## Setup & Run

```bash
# 1. Create virtual environment
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the app
flask --app run.py run --debug
# OR
python run.py
```

The app runs at **http://127.0.0.1:5000**

The SQLite database is auto-created at `instance/trekking.db` on first run.

---

## Default Admin Login

| Field    | Value       |
|----------|-------------|
| Username | `admin`     |
| Password | `admin123`  |

---

## Seed Demo Data

To populate the database with sample staff and trekker accounts for demonstration:

```bash
python3 seedDemo.py
```

This creates 3 approved staff accounts and 5 trekker accounts (password for all: `demo123`). Safe to re-run — existing usernames are skipped.

---

## Role Flows

### Admin
- Login → Dashboard (stats + bookings chart)
- **Treks**: Add / Edit / Delete / Assign staff
- **Staff**: Approve pending registrations / Blacklist
- **Users**: View all trekkers / Blacklist
- **Bookings**: Full history across all treks

### Trek Staff
- Self-register → wait for admin approval → Login
- Dashboard shows assigned treks + occupancy
- Manage slots, status (Open/Closed/Completed), and participant list

### Trekker (User)
- Self-register → Login
- Explore and filter Open treks
- Book a trek (blocked if full or not Open)
- Cancel bookings (status preserved, never deleted)
- Edit own profile

---

## Project Structure

```
trekking_app/
├── run.py              ← entry point
├── app.py              ← Flask factory + seeding
├── config.py           ← SQLite config
├── models.py           ← SQLAlchemy models (User, Trek, Booking)
├── requirements.txt
├── routes/
│   ├── auth.py         ← register / login / logout
│   ├── admin.py        ← admin blueprint
│   ├── staff.py        ← staff blueprint
│   └── user.py         ← user/trekker blueprint
├── templates/
│   ├── base.html
│   ├── auth/           ← login.html, register.html
│   ├── admin/          ← dashboard, treks, staff, users, bookings
│   ├── staff/          ← dashboard, trek_detail, participants
│   └── user/           ← dashboard, trek_detail, my_bookings, profile
├── static/css/
│   └── style.css       ← retro terminal theme
└── instance/
    └── trekking.db     ← auto-generated SQLite DB
```

---

## Data Models

| Model   | Key Fields |
|---------|-----------|
| User    | id, username, email, password_hash, role (admin/staff/user), is_approved, is_blacklisted |
| Trek    | id, name, location, difficulty, duration_days, available_slots, total_slots, assigned_staff_id, status, start_date, end_date |
| Booking | id, user_id, trek_id, booking_date, status (Booked/Cancelled/Completed) |

---

## Business Rules Enforced

- No overbooking: `available_slots` decremented on book, incremented on cancel
- Only `Open` treks can be booked
- Only the assigned staff member can edit their trek
- Blacklisted users/staff are denied login
- Staff pending approval cannot access dashboard
- Bookings are **never deleted** — only status changes
