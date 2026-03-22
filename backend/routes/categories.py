from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from backend.extensions import db
from backend.models import Category, Expense
from backend.utils.helpers import get_unread_notifications

categories_bp = Blueprint('categories', __name__)

ICONS = ['🍕','🚗','🛍️','🎬','💊','📚','💡','🏠','💼','💻','📈','💰','✈️','🎮','🏋️','🎵','📱','🍺','☕','🐾','💈','🎓','🏥','⛽','🎁','🏦','💳','🏪','🌐','🎯']


@categories_bp.route('/')
@login_required
def index():
    uid = current_user.id
    categories = Category.query.filter_by(user_id=uid).all()
    notifications = get_unread_notifications(uid)
    expense_cats = [c for c in categories if c.cat_type == 'expense']
    income_cats = [c for c in categories if c.cat_type == 'income']
    return render_template('categories/index.html',
        expense_cats=expense_cats, income_cats=income_cats,
        notifications=notifications, icons=ICONS)


@categories_bp.route('/add', methods=['POST'])
@login_required
def add():
    uid = current_user.id
    try:
        name = request.form['name'].strip()
        cat_type = request.form['cat_type']
        icon = request.form.get('icon', '💰')
        color = request.form.get('color', '#FF5722')
        cat = Category(user_id=uid, name=name, cat_type=cat_type, icon=icon, color=color)
        db.session.add(cat)
        db.session.commit()
        flash('Category created!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error: {str(e)}', 'danger')
    return redirect(url_for('categories.index'))


@categories_bp.route('/edit/<int:id>', methods=['POST'])
@login_required
def edit(id):
    uid = current_user.id
    cat = Category.query.filter_by(id=id, user_id=uid).first_or_404()
    try:
        cat.name = request.form['name'].strip()
        cat.icon = request.form.get('icon', cat.icon)
        cat.color = request.form.get('color', cat.color)
        db.session.commit()
        flash('Category updated!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error: {str(e)}', 'danger')
    return redirect(url_for('categories.index'))


@categories_bp.route('/delete/<int:id>', methods=['POST'])
@login_required
def delete(id):
    uid = current_user.id
    cat = Category.query.filter_by(id=id, user_id=uid).first_or_404()
    Expense.query.filter_by(category_id=id).update({'category_id': None})
    db.session.delete(cat)
    db.session.commit()
    flash('Category deleted.', 'success')
    return redirect(url_for('categories.index'))
