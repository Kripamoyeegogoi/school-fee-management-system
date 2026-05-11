# School Fee Management System

A complete Django-based school fee management application for administrative use. Built with Django 5.x, SQLite, and a custom matte UI design.

## Features

- **Dashboard** — Real-time stats, monthly collection chart, paid vs pending breakdown
- **Student Management** — Full CRUD with search and class filters
- **Fee Structure** — Define fee types, set amounts per class/year, bulk assign to students
- **Fee Collection** — Live student search, select fee heads, partial payments, auto-receipt
- **Receipts** — Auto-generated receipt numbers (RCP-2024-0001), print and PDF download
- **Defaulters** — Color-coded overdue list with PDF/Excel exports
- **Reports** — Collection report, defaulters report, student ledger — all in PDF & Excel
- **Settings** — School info, academic year management, admin password change

## Tech Stack

- Python 3.12 + Django 5.x
- SQLite (zero setup)
- ReportLab (PDF generation)
- openpyxl (Excel exports)
- Chart.js via CDN
- Bootstrap Icons via CDN
- Inter font via Google Fonts
- python-decouple (.env)
- whitenoise (static files)

## Setup

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run migrations
python manage.py migrate

# 3. Load dummy data (20 students, payments, fee structures)
python manage.py seed_data

# 4. Create admin user
python manage.py createsuperuser

# 5. Start server
python manage.py runserver
```

Open **http://127.0.0.1:8000** and login with your superuser credentials.

## Dummy Data

The `seed_data` command creates:
- Academic Year: 2024-25 (active)
- 6 Classes: 9A, 9B, 10A, 10B, 11A, 12A
- 5 Fee Types: Tuition, Exam, Sports, Library, Development
- Fee structures for all classes
- 20 students with realistic Indian names
- Payment history: 12 fully paid, 5 partially paid, 3 defaulters

All dummy data is fully editable and deletable from the UI.

## Project Structure

```
school_fee_system/
├── manage.py
├── .env
├── requirements.txt
├── school_fee_system/     # Django project settings
├── core/                  # Dashboard, settings, auth
├── students/              # Student CRUD
├── fees/                  # Fee structure, collection, receipts, defaulters
├── reports/               # PDF & Excel report generation
├── templates/             # All HTML templates
│   ├── base.html
│   ├── core/
│   ├── students/
│   ├── fees/
│   └── reports/
└── static/
    └── css/style.css
```
