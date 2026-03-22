# 💼 Virtual Smart Wallet

A full-stack personal finance manager built with Flask + MySQL.

---

## 📁 Project Structure

```
virtual_smart_wallet/
│
├── run.py                          ← Start the app from here
├── init_db.py                      ← Create database & tables
├── requirements.txt
├── .env.example                    ← Copy to .env and fill in
│
├── frontend/                       ← ALL UI files
│   ├── templates/                  ← Jinja2 HTML templates
│   │   ├── base.html               ← Master layout (sidebar, topbar, chatbot)
│   │   ├── auth/                   ← Login, Register, OTP, Reset password
│   │   ├── dashboard/              ← Main dashboard with charts
│   │   ├── income/                 ← Income list + add/edit form
│   │   ├── expenses/               ← Expense list + add/edit form
│   │   ├── accounts/               ← Account management
│   │   ├── categories/             ← Category management
│   │   ├── budget/                 ← Monthly budget tracker
│   │   ├── analytics/              ← Charts + ML predictions
│   │   ├── reports/                ← PDF reports + data tables
│   │   └── settings/               ← Profile + preferences
│   └── static/
│       ├── css/main.css            ← All styles (light/dark theme)
│       └── js/                     ← Optional JS files
│
├── backend/                        ← ALL Python logic
│   ├── __init__.py                 ← App factory (create_app)
│   ├── extensions.py               ← db, login_manager, mail, csrf
│   ├── models/
│   │   ├── __init__.py
│   │   └── models.py               ← User, Account, Category, Income,
│   │                                  Expense, Budget, Notification
│   ├── routes/
│   │   ├── auth.py                 ← Login, Register, OTP flow
│   │   ├── dashboard.py            ← Dashboard stats + charts
│   │   ├── income.py               ← Income CRUD
│   │   ├── expenses.py             ← Expense CRUD
│   │   ├── accounts.py             ← Account management
│   │   ├── categories.py           ← Category management
│   │   ├── budget.py               ← Budget CRUD + alerts
│   │   ├── analytics.py            ← Analytics + ML predictions
│   │   ├── reports.py              ← Reports + PDF download
│   │   ├── settings.py             ← Settings + notifications
│   │   └── chatbot.py              ← AI chatbot endpoint
│   ├── utils/
│   │   └── helpers.py              ← OTP, email, budget alerts, notifications
│   └── ml/
│       └── predictor.py            ← Linear regression + anomaly detection
│
└── database/
    ├── schema.sql                  ← MySQL schema (run manually)
```

---

## 🚀 Quick Start

### Step 1 — Clone & setup
```bash
git clone <repo-url>
cd virtual_smart_wallet
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### Step 2 — Configure environment
```bash
cp .env.example .env
```
Edit `.env` and set your MySQL password (or set `USE_SQLITE=true` to skip MySQL).

### Step 3 — Create database
```bash
python init_db.py
```
This creates the database and all 7 tables automatically.

**Or run the SQL manually:**
```bash
mysql -u root -p < database/schema.sql
```

### Step 4 — Run
```bash
python run.py
```
Open → **http://localhost:5000**

---

## ✨ Features

| Feature | Details |
|---|---|
| 🔐 Auth | Register, Login, OTP password reset via email |
| 💰 Income | Add, edit, delete income with account linking |
| 💸 Expenses | Full CRUD with categories, accounts, filters |
| 🏦 Accounts | Cash, Bank, UPI, Credit, Savings, Wallet types |
| 🏷️ Categories | Custom icons, colors for income & expense |
| 🎯 Budget | Monthly budget per category + threshold alerts |
| 📈 Analytics | 12-month charts, savings rate, category breakdown |
| 🤖 ML | Linear regression predictions + anomaly detection |
| 📋 Reports | Monthly/yearly/custom PDF download via ReportLab |
| 🌙 Dark Mode | Full light/dark theme toggle, saved per user |
| 💬 AI Chatbot | Claude AI assistant (rule-based fallback if no API key) |

---

## 🗄️ Database

The schema has **7 tables**: `users`, `accounts`, `categories`, `incomes`, `expenses`, `budgets`, `notifications`.

See `database/schema.sql` for the full MySQL schema with indexes.

---

## ⚙️ Environment Variables

| Variable | Description |
|---|---|
| `SECRET_KEY` | Flask session secret |
| `USE_SQLITE` | `true` = SQLite, `false` = MySQL |
| `MYSQL_*` | MySQL connection details |
| `MAIL_*` | Gmail SMTP for OTP emails |
| `ANTHROPIC_API_KEY` | Optional — AI chatbot |
