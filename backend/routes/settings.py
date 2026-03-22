from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from backend.extensions import db
from backend.models import Notification
from backend.utils.helpers import get_unread_notifications

settings_bp = Blueprint('settings', __name__)


@settings_bp.route('/')
@login_required
def index():
    notifications = get_unread_notifications(current_user.id)
    all_notifications = Notification.query.filter_by(user_id=current_user.id)\
        .order_by(Notification.created_at.desc()).limit(20).all()
    return render_template('settings/index.html',
        notifications=notifications, all_notifications=all_notifications)


@settings_bp.route('/update-profile', methods=['POST'])
@login_required
def update_profile():
    username = request.form.get('username', '').strip()
    email = request.form.get('email', '').strip().lower()
    from backend.models import User
    if not username or not email:
        flash('Username and email are required.', 'danger')
        return redirect(url_for('settings.index'))
    existing = User.query.filter(User.email == email, User.id != current_user.id).first()
    if existing:
        flash('Email already in use.', 'danger')
        return redirect(url_for('settings.index'))
    current_user.username = username
    current_user.email = email
    db.session.commit()
    flash('Profile updated!', 'success')
    return redirect(url_for('settings.index'))


@settings_bp.route('/change-password', methods=['POST'])
@login_required
def change_password():
    old_pass = request.form.get('old_password', '')
    new_pass = request.form.get('new_password', '')
    confirm = request.form.get('confirm_password', '')
    if not current_user.check_password(old_pass):
        flash('Current password is incorrect.', 'danger')
        return redirect(url_for('settings.index'))
    if new_pass != confirm:
        flash('New passwords do not match.', 'danger')
        return redirect(url_for('settings.index'))
    if len(new_pass) < 6:
        flash('Password must be at least 6 characters.', 'danger')
        return redirect(url_for('settings.index'))
    current_user.set_password(new_pass)
    db.session.commit()
    flash('Password changed successfully!', 'success')
    return redirect(url_for('settings.index'))


@settings_bp.route('/update-preferences', methods=['POST'])
@login_required
def update_preferences():
    current_user.theme = request.form.get('theme', 'light')
    current_user.notify_budget = 'notify_budget' in request.form
    current_user.notify_email = 'notify_email' in request.form
    db.session.commit()
    flash('Preferences saved!', 'success')
    return redirect(url_for('settings.index'))


@settings_bp.route('/toggle-theme', methods=['POST'])
@login_required
def toggle_theme():
    current_user.theme = 'dark' if current_user.theme == 'light' else 'light'
    db.session.commit()
    from flask import jsonify
    return {'theme': current_user.theme}


@settings_bp.route('/mark-notifications-read', methods=['GET', 'POST'])
@login_required
def mark_notifications_read():
    Notification.query.filter_by(user_id=current_user.id, is_read=False).update({'is_read': True})
    db.session.commit()
    return redirect(url_for('settings.index'))
