from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from backend.extensions import db
from backend.models import Budget, Category, Expense
from backend.utils.helpers import get_unread_notifications
from datetime import datetime

budget_bp = Blueprint('budget', __name__)


@budget_bp.route('/')
@budget_bp.route('/<int:year>/<int:month>')
@login_required
def index(year=None, month=None):
    uid = current_user.id
    now = datetime.utcnow()
    if not year:
        year = now.year
    if not month:
        month = now.month

    budgets = Budget.query.filter_by(user_id=uid, month=month, year=year).all()
    categories = Category.query.filter_by(user_id=uid, cat_type='expense').all()
    notifications = get_unread_notifications(uid)

    budget_status = []
    total_budget = 0
    total_spent = 0
    for b in budgets:
        spent = db.session.query(db.func.sum(Expense.amount)).filter(
            Expense.user_id == uid,
            Expense.category_id == b.category_id,
            db.extract('month', Expense.date) == month,
            db.extract('year', Expense.date) == year
        ).scalar() or 0
        cat = Category.query.get(b.category_id) if b.category_id else None
        pct = (spent / b.amount * 100) if b.amount > 0 else 0
        status = 'danger' if pct >= 100 else ('warning' if pct >= b.alert_threshold else 'success')
        total_budget += b.amount
        total_spent += spent
        budget_status.append({
            'budget': b,
            'category': cat,
            'spent': spent,
            'remaining': max(0, b.amount - spent),
            'pct': round(pct, 1),
            'status': status
        })

    return render_template('budget/index.html',
        budget_status=budget_status,
        categories=categories,
        notifications=notifications,
        total_budget=total_budget,
        total_spent=total_spent,
        current_month=month,
        current_year=year,
        month_name=datetime(year, month, 1).strftime('%B %Y')
    )


@budget_bp.route('/add', methods=['POST'])
@login_required
def add():
    uid = current_user.id
    try:
        category_id = request.form.get('category_id') or None
        amount = float(request.form['amount'])
        month = int(request.form['month'])
        year = int(request.form['year'])
        alert_threshold = float(request.form.get('alert_threshold', 80))

        existing = Budget.query.filter_by(
            user_id=uid, category_id=category_id, month=month, year=year
        ).first()
        if existing:
            existing.amount = amount
            existing.alert_threshold = alert_threshold
        else:
            b = Budget(user_id=uid, category_id=int(category_id) if category_id else None,
                      amount=amount, month=month, year=year, alert_threshold=alert_threshold)
            db.session.add(b)
        db.session.commit()
        flash('Budget saved!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error: {str(e)}', 'danger')
    yr = int(request.form.get('year', 2024))
    mo = int(request.form.get('month', 1))
    return redirect(url_for('budget.index', year=yr, month=mo))


@budget_bp.route('/delete/<int:id>', methods=['POST'])
@login_required
def delete(id):
    uid = current_user.id
    b = Budget.query.filter_by(id=id, user_id=uid).first_or_404()
    db.session.delete(b)
    db.session.commit()
    flash('Budget deleted.', 'success')
    return redirect(url_for('budget.index'))
