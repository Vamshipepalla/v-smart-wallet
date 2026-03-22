from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from backend.extensions import db
from backend.models import Income, Account
from backend.utils.helpers import get_unread_notifications
from datetime import datetime, date

income_bp = Blueprint('income', __name__)


@income_bp.route('/')
@login_required
def index():
    uid = current_user.id
    page = request.args.get('page', 1, type=int)
    month = request.args.get('month', type=int)
    year = request.args.get('year', type=int)

    query = Income.query.filter_by(user_id=uid)
    if month and year:
        query = query.filter(
            db.extract('month', Income.date) == month,
            db.extract('year', Income.date) == year
        )

    incomes = query.order_by(Income.date.desc(), Income.created_at.desc()).paginate(page=page, per_page=15)
    accounts = Account.query.filter_by(user_id=uid).all()
    total = db.session.query(db.func.sum(Income.amount)).filter_by(user_id=uid).scalar() or 0
    notifications = get_unread_notifications(uid)

    return render_template('income/index.html',
        incomes=incomes, accounts=accounts, total=total,
        notifications=notifications,
        filter_month=month, filter_year=year
    )


@income_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    uid = current_user.id
    accounts = Account.query.filter_by(user_id=uid).all()
    if request.method == 'POST':
        try:
            amount = float(request.form['amount'])
            source = request.form['source'].strip()
            date_str = request.form['date']
            notes = request.form.get('notes', '').strip()
            account_id = request.form.get('account_id') or None

            inc = Income(
                user_id=uid,
                amount=amount,
                source=source,
                date=datetime.strptime(date_str, '%Y-%m-%d').date(),
                notes=notes,
                account_id=int(account_id) if account_id else None
            )
            db.session.add(inc)

            # Update account balance
            if account_id:
                acc = Account.query.get(int(account_id))
                if acc and acc.user_id == uid:
                    acc.balance += amount

            db.session.commit()
            flash('Income added successfully!', 'success')
            return redirect(url_for('income.index'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error adding income: {str(e)}', 'danger')

    notifications = get_unread_notifications(uid)
    return render_template('income/form.html', action='Add', income=None,
                           accounts=accounts, notifications=notifications,
                           today=date.today().isoformat())


@income_bp.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit(id):
    uid = current_user.id
    inc = Income.query.filter_by(id=id, user_id=uid).first_or_404()
    accounts = Account.query.filter_by(user_id=uid).all()

    if request.method == 'POST':
        try:
            old_amount = inc.amount
            old_account_id = inc.account_id

            inc.amount = float(request.form['amount'])
            inc.source = request.form['source'].strip()
            inc.date = datetime.strptime(request.form['date'], '%Y-%m-%d').date()
            inc.notes = request.form.get('notes', '').strip()
            new_account_id = request.form.get('account_id') or None
            inc.account_id = int(new_account_id) if new_account_id else None

            # Revert old account balance
            if old_account_id:
                old_acc = Account.query.get(old_account_id)
                if old_acc and old_acc.user_id == uid:
                    old_acc.balance -= old_amount

            # Add to new account balance
            if inc.account_id:
                new_acc = Account.query.get(inc.account_id)
                if new_acc and new_acc.user_id == uid:
                    new_acc.balance += inc.amount

            db.session.commit()
            flash('Income updated successfully!', 'success')
            return redirect(url_for('income.index'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating income: {str(e)}', 'danger')

    notifications = get_unread_notifications(uid)
    return render_template('income/form.html', action='Edit', income=inc,
                           accounts=accounts, notifications=notifications,
                           today=date.today().isoformat())


@income_bp.route('/delete/<int:id>', methods=['POST'])
@login_required
def delete(id):
    uid = current_user.id
    inc = Income.query.filter_by(id=id, user_id=uid).first_or_404()
    if inc.account_id:
        acc = Account.query.get(inc.account_id)
        if acc and acc.user_id == uid:
            acc.balance -= inc.amount
    db.session.delete(inc)
    db.session.commit()
    flash('Income deleted.', 'success')
    return redirect(url_for('income.index'))
