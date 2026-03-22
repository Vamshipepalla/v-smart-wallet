from flask import Blueprint, render_template, redirect, url_for, flash, request, session
from flask_login import login_user, logout_user, login_required, current_user
from backend.extensions import db
from backend.models import User, Account, Category
from backend.utils.helpers import generate_otp, send_otp_email
from datetime import datetime, timedelta

auth_bp = Blueprint('auth', __name__)

DEFAULT_CATEGORIES = [
    ('Food & Dining', '🍕', '#FF5722', 'expense'),
    ('Transport', '🚗', '#2196F3', 'expense'),
    ('Shopping', '🛍️', '#E91E63', 'expense'),
    ('Entertainment', '🎬', '#9C27B0', 'expense'),
    ('Health', '💊', '#4CAF50', 'expense'),
    ('Education', '📚', '#FF9800', 'expense'),
    ('Utilities', '💡', '#607D8B', 'expense'),
    ('Rent', '🏠', '#795548', 'expense'),
    ('Salary', '💼', '#4CAF50', 'income'),
    ('Freelance', '💻', '#2196F3', 'income'),
    ('Investment', '📈', '#FF9800', 'income'),
    ('Other Income', '💰', '#9C27B0', 'income'),
]


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            login_user(user, remember=True)
            next_page = request.args.get('next')
            return redirect(next_page or url_for('dashboard.index'))
        flash('Invalid email or password.', 'danger')
    return render_template('auth/login.html')


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')

        if password != confirm:
            flash('Passwords do not match.', 'danger')
            return render_template('auth/register.html')
        if len(password) < 6:
            flash('Password must be at least 6 characters.', 'danger')
            return render_template('auth/register.html')
        if User.query.filter_by(email=email).first():
            flash('Email already registered.', 'danger')
            return render_template('auth/register.html')
        if User.query.filter_by(username=username).first():
            flash('Username already taken.', 'danger')
            return render_template('auth/register.html')

        user = User(username=username, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.flush()

        # Create default accounts
        accounts = [
            Account(user_id=user.id, name='Cash Wallet', account_type='cash', balance=0, color='#4CAF50'),
            Account(user_id=user.id, name='Bank Account', account_type='bank', balance=0, color='#2196F3'),
        ]
        for acc in accounts:
            db.session.add(acc)

        # Create default categories
        for name, icon, color, cat_type in DEFAULT_CATEGORIES:
            cat = Category(user_id=user.id, name=name, icon=icon, color=color, cat_type=cat_type)
            db.session.add(cat)

        db.session.commit()
        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('auth.login'))
    return render_template('auth/register.html')


@auth_bp.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        user = User.query.filter_by(email=email).first()
        if user:
            otp = generate_otp()
            user.otp = otp
            user.otp_expiry = datetime.utcnow() + timedelta(minutes=10)
            db.session.commit()
            sent = send_otp_email(email, otp, user.username)
            if sent:
                session['reset_email'] = email
                flash('OTP sent to your email address.', 'success')
                return redirect(url_for('auth.verify_otp'))
            else:
                flash('Failed to send email. Check mail configuration.', 'danger')
        else:
            flash('No account found with that email.', 'danger')
    return render_template('auth/forgot_password.html')


@auth_bp.route('/verify-otp', methods=['GET', 'POST'])
def verify_otp():
    email = session.get('reset_email')
    if not email:
        return redirect(url_for('auth.forgot_password'))
    if request.method == 'POST':
        otp = request.form.get('otp', '').strip()
        user = User.query.filter_by(email=email).first()
        if user and user.otp == otp and user.otp_expiry > datetime.utcnow():
            session['otp_verified'] = True
            return redirect(url_for('auth.reset_password'))
        flash('Invalid or expired OTP.', 'danger')
    return render_template('auth/verify_otp.html', email=email)


@auth_bp.route('/reset-password', methods=['GET', 'POST'])
def reset_password():
    if not session.get('otp_verified') or not session.get('reset_email'):
        return redirect(url_for('auth.forgot_password'))
    if request.method == 'POST':
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')
        if password != confirm:
            flash('Passwords do not match.', 'danger')
            return render_template('auth/reset_password.html')
        if len(password) < 6:
            flash('Password must be at least 6 characters.', 'danger')
            return render_template('auth/reset_password.html')
        user = User.query.filter_by(email=session['reset_email']).first()
        if user:
            user.set_password(password)
            user.otp = None
            user.otp_expiry = None
            db.session.commit()
            session.pop('otp_verified', None)
            session.pop('reset_email', None)
            flash('Password reset successful! Please log in.', 'success')
            return redirect(url_for('auth.login'))
    return render_template('auth/reset_password.html')


@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('auth.login'))
