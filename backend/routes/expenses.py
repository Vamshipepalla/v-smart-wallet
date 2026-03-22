from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from backend.extensions import db
from backend.models import Expense, Account, Category
from backend.utils.helpers import get_unread_notifications, check_budget_alerts
from datetime import datetime, date

expenses_bp = Blueprint('expenses', __name__)


@expenses_bp.route('/')
@login_required
def index():
    uid = current_user.id
    page = request.args.get('page', 1, type=int)
    month = request.args.get('month', type=int)
    year = request.args.get('year', type=int)
    cat_filter = request.args.get('category', type=int)

    query = Expense.query.filter_by(user_id=uid)
    if month and year:
        query = query.filter(
            db.extract('month', Expense.date) == month,
            db.extract('year', Expense.date) == year
        )
    if cat_filter:
        query = query.filter_by(category_id=cat_filter)

    expenses = query.order_by(Expense.date.desc(), Expense.created_at.desc()).paginate(page=page, per_page=15)
    accounts = Account.query.filter_by(user_id=uid).all()
    categories = Category.query.filter_by(user_id=uid, cat_type='expense').all()
    total = db.session.query(db.func.sum(Expense.amount)).filter_by(user_id=uid).scalar() or 0
    notifications = get_unread_notifications(uid)

    return render_template('expenses/index.html',
        expenses=expenses, accounts=accounts, categories=categories,
        total=total, notifications=notifications,
        filter_month=month, filter_year=year, filter_cat=cat_filter
    )


@expenses_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    uid = current_user.id
    accounts = Account.query.filter_by(user_id=uid).all()
    categories = Category.query.filter_by(user_id=uid, cat_type='expense').all()

    if request.method == 'POST':
        try:
            amount = float(request.form['amount'])
            description = request.form['description'].strip()
            date_str = request.form['date']
            notes = request.form.get('notes', '').strip()
            account_id = request.form.get('account_id') or None
            category_id = request.form.get('category_id') or None

            exp = Expense(
                user_id=uid,
                amount=amount,
                description=description,
                date=datetime.strptime(date_str, '%Y-%m-%d').date(),
                notes=notes,
                account_id=int(account_id) if account_id else None,
                category_id=int(category_id) if category_id else None
            )
            db.session.add(exp)

            if account_id:
                acc = Account.query.get(int(account_id))
                if acc and acc.user_id == uid:
                    acc.balance -= amount

            db.session.commit()
            check_budget_alerts(uid)
            flash('Expense added successfully!', 'success')
            return redirect(url_for('expenses.index'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error adding expense: {str(e)}', 'danger')

    notifications = get_unread_notifications(uid)
    return render_template('expenses/form.html', action='Add', expense=None,
                           accounts=accounts, categories=categories,
                           notifications=notifications, today=date.today().isoformat())


@expenses_bp.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit(id):
    uid = current_user.id
    exp = Expense.query.filter_by(id=id, user_id=uid).first_or_404()
    accounts = Account.query.filter_by(user_id=uid).all()
    categories = Category.query.filter_by(user_id=uid, cat_type='expense').all()

    if request.method == 'POST':
        try:
            old_amount = exp.amount
            old_account_id = exp.account_id

            exp.amount = float(request.form['amount'])
            exp.description = request.form['description'].strip()
            exp.date = datetime.strptime(request.form['date'], '%Y-%m-%d').date()
            exp.notes = request.form.get('notes', '').strip()
            new_account_id = request.form.get('account_id') or None
            exp.account_id = int(new_account_id) if new_account_id else None
            exp.category_id = int(request.form['category_id']) if request.form.get('category_id') else None

            if old_account_id:
                old_acc = Account.query.get(old_account_id)
                if old_acc and old_acc.user_id == uid:
                    old_acc.balance += old_amount

            if exp.account_id:
                new_acc = Account.query.get(exp.account_id)
                if new_acc and new_acc.user_id == uid:
                    new_acc.balance -= exp.amount

            db.session.commit()
            check_budget_alerts(uid)
            flash('Expense updated successfully!', 'success')
            return redirect(url_for('expenses.index'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating expense: {str(e)}', 'danger')

    notifications = get_unread_notifications(uid)
    return render_template('expenses/form.html', action='Edit', expense=exp,
                           accounts=accounts, categories=categories,
                           notifications=notifications, today=date.today().isoformat())


@expenses_bp.route('/delete/<int:id>', methods=['POST'])
@login_required
def delete(id):
    uid = current_user.id
    exp = Expense.query.filter_by(id=id, user_id=uid).first_or_404()
    if exp.account_id:
        acc = Account.query.get(exp.account_id)
        if acc and acc.user_id == uid:
            acc.balance += exp.amount
    db.session.delete(exp)
    db.session.commit()
    flash('Expense deleted.', 'success')
    return redirect(url_for('expenses.index'))
