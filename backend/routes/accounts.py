from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from backend.extensions import db
from backend.models import Account, Income, Expense
from backend.utils.helpers import get_unread_notifications

accounts_bp = Blueprint('accounts', __name__)

ACCOUNT_TYPES = ['cash', 'bank', 'upi', 'credit', 'savings', 'wallet']
COLORS = ['#4CAF50', '#2196F3', '#FF5722', '#9C27B0', '#FF9800', '#607D8B', '#E91E63', '#00BCD4']


@accounts_bp.route('/')
@login_required
def index():
    uid = current_user.id
    accounts = Account.query.filter_by(user_id=uid).all()
    notifications = get_unread_notifications(uid)
    account_stats = []
    for acc in accounts:
        inc = db.session.query(db.func.sum(Income.amount)).filter_by(account_id=acc.id).scalar() or 0
        exp = db.session.query(db.func.sum(Expense.amount)).filter_by(account_id=acc.id).scalar() or 0
        account_stats.append({'account': acc, 'total_income': inc, 'total_expense': exp})
    return render_template('accounts/index.html', account_stats=account_stats,
                           notifications=notifications, account_types=ACCOUNT_TYPES, colors=COLORS)


@accounts_bp.route('/add', methods=['POST'])
@login_required
def add():
    uid = current_user.id
    try:
        name = request.form['name'].strip()
        acc_type = request.form['account_type']
        balance = float(request.form.get('balance', 0))
        color = request.form.get('color', '#4CAF50')
        acc = Account(user_id=uid, name=name, account_type=acc_type, balance=balance, color=color)
        db.session.add(acc)
        db.session.commit()
        flash('Account created!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error: {str(e)}', 'danger')
    return redirect(url_for('accounts.index'))


@accounts_bp.route('/edit/<int:id>', methods=['POST'])
@login_required
def edit(id):
    uid = current_user.id
    acc = Account.query.filter_by(id=id, user_id=uid).first_or_404()
    try:
        acc.name = request.form['name'].strip()
        acc.account_type = request.form['account_type']
        acc.color = request.form.get('color', acc.color)
        db.session.commit()
        flash('Account updated!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error: {str(e)}', 'danger')
    return redirect(url_for('accounts.index'))


@accounts_bp.route('/delete/<int:id>', methods=['POST'])
@login_required
def delete(id):
    uid = current_user.id
    acc = Account.query.filter_by(id=id, user_id=uid).first_or_404()
    # Unlink transactions
    Income.query.filter_by(account_id=id).update({'account_id': None})
    Expense.query.filter_by(account_id=id).update({'account_id': None})
    db.session.delete(acc)
    db.session.commit()
    flash('Account deleted.', 'success')
    return redirect(url_for('accounts.index'))
