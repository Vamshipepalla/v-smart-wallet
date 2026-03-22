from flask import Blueprint, render_template, request
from flask_login import login_required, current_user
from backend.extensions import db
from backend.models import Income, Expense, Account, Budget, Category, Notification
from backend.utils.helpers import check_budget_alerts, get_unread_notifications
from datetime import datetime, date
import json

dashboard_bp = Blueprint('dashboard', __name__)


@dashboard_bp.route('/')
@dashboard_bp.route('/dashboard')
@login_required
def index():
    uid = current_user.id
    now = datetime.utcnow()
    month, year = now.month, now.year

    # Check budget alerts
    check_budget_alerts(uid)

    # Totals
    total_income = db.session.query(db.func.sum(Income.amount))\
        .filter_by(user_id=uid).scalar() or 0
    total_expenses = db.session.query(db.func.sum(Expense.amount))\
        .filter_by(user_id=uid).scalar() or 0
    balance = total_income - total_expenses

    # Monthly
    monthly_income = db.session.query(db.func.sum(Income.amount))\
        .filter(Income.user_id == uid,
                db.extract('month', Income.date) == month,
                db.extract('year', Income.date) == year).scalar() or 0
    monthly_expense = db.session.query(db.func.sum(Expense.amount))\
        .filter(Expense.user_id == uid,
                db.extract('month', Expense.date) == month,
                db.extract('year', Expense.date) == year).scalar() or 0

    # Monthly budget total
    monthly_budget = db.session.query(db.func.sum(Budget.amount))\
        .filter(Budget.user_id == uid,
                Budget.month == month,
                Budget.year == year).scalar() or 0
    remaining_budget = monthly_budget - monthly_expense if monthly_budget > 0 else None

    # Recent transactions (combine income + expense)
    recent_incomes = Income.query.filter_by(user_id=uid)\
        .order_by(Income.date.desc(), Income.created_at.desc()).limit(5).all()
    recent_expenses = Expense.query.filter_by(user_id=uid)\
        .order_by(Expense.date.desc(), Expense.created_at.desc()).limit(5).all()

    transactions = []
    for i in recent_incomes:
        transactions.append({
            'type': 'income', 'amount': i.amount, 'desc': i.source,
            'date': i.date, 'id': i.id
        })
    for e in recent_expenses:
        cat = Category.query.get(e.category_id) if e.category_id else None
        transactions.append({
            'type': 'expense', 'amount': e.amount, 'desc': e.description,
            'date': e.date, 'id': e.id, 'icon': cat.icon if cat else '💸'
        })
    transactions.sort(key=lambda x: x['date'], reverse=True)
    recent_transactions = transactions[:8]

    # Monthly trend data for charts (last 6 months)
    months_labels = []
    income_data = []
    expense_data = []
    for i in range(5, -1, -1):
        m = month - i
        y = year
        while m <= 0:
            m += 12
            y -= 1
        months_labels.append(datetime(y, m, 1).strftime('%b %Y'))
        inc = db.session.query(db.func.sum(Income.amount)).filter(
            Income.user_id == uid,
            db.extract('month', Income.date) == m,
            db.extract('year', Income.date) == y
        ).scalar() or 0
        exp = db.session.query(db.func.sum(Expense.amount)).filter(
            Expense.user_id == uid,
            db.extract('month', Expense.date) == m,
            db.extract('year', Expense.date) == y
        ).scalar() or 0
        income_data.append(float(inc))
        expense_data.append(float(exp))

    # Category pie data
    cat_data = db.session.query(
        Category.name, Category.color, db.func.sum(Expense.amount)
    ).join(Expense, Expense.category_id == Category.id)\
     .filter(Expense.user_id == uid,
             db.extract('month', Expense.date) == month,
             db.extract('year', Expense.date) == year)\
     .group_by(Category.id).all()

    pie_labels = [r[0] for r in cat_data]
    pie_colors = [r[1] for r in cat_data]
    pie_values = [float(r[2]) for r in cat_data]

    # Accounts
    accounts = Account.query.filter_by(user_id=uid).all()
    notifications = get_unread_notifications(uid)

    return render_template('dashboard/index.html',
        total_income=total_income,
        total_expenses=total_expenses,
        balance=balance,
        monthly_income=monthly_income,
        monthly_expense=monthly_expense,
        monthly_budget=monthly_budget,
        remaining_budget=remaining_budget,
        recent_transactions=recent_transactions,
        accounts=accounts,
        notifications=notifications,
        months_labels=json.dumps(months_labels),
        income_data=json.dumps(income_data),
        expense_data=json.dumps(expense_data),
        pie_labels=json.dumps(pie_labels),
        pie_colors=json.dumps(pie_colors),
        pie_values=json.dumps(pie_values),
        current_month=datetime(year, month, 1).strftime('%B %Y')
    )
