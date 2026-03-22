from flask_mail import Message
from backend.extensions import mail, db
from backend.models import Notification, Budget, Expense, Category
import random
import string
from datetime import datetime, timedelta


def generate_otp(length=6):
    return ''.join(random.choices(string.digits, k=length))


def send_otp_email(email, otp, username='User'):
    try:
        msg = Message(
            subject='Virtual Smart Wallet - Password Reset OTP',
            recipients=[email]
        )
        msg.html = f"""
        <div style="font-family:Arial,sans-serif;max-width:500px;margin:auto;padding:30px;
                    background:#f9f9f9;border-radius:10px;border:1px solid #ddd;">
            <h2 style="color:#4f46e5;">Virtual Smart Wallet</h2>
            <p>Hello <strong>{username}</strong>,</p>
            <p>Your OTP for password reset is:</p>
            <div style="text-align:center;margin:20px 0;">
                <span style="font-size:36px;font-weight:bold;letter-spacing:8px;
                             color:#4f46e5;background:#eef2ff;padding:15px 30px;
                             border-radius:8px;display:inline-block;">{otp}</span>
            </div>
            <p>This OTP is valid for <strong>10 minutes</strong>.</p>
            <p>If you did not request this, please ignore this email.</p>
            <hr style="border:none;border-top:1px solid #eee;margin:20px 0;">
            <p style="color:#888;font-size:12px;">Virtual Smart Wallet — Your Financial Companion</p>
        </div>
        """
        mail.send(msg)
        return True
    except Exception as e:
        print(f"Mail error: {e}")
        return False


def check_budget_alerts(user_id):
    """Check all budgets and create notifications if threshold exceeded."""
    now = datetime.utcnow()
    budgets = Budget.query.filter_by(user_id=user_id).all()
    alerts = []
    for budget in budgets:
        spent = db.session.query(db.func.sum(Expense.amount)).filter(
            Expense.user_id == user_id,
            Expense.category_id == budget.category_id,
            db.extract('month', Expense.date) == budget.month,
            db.extract('year', Expense.date) == budget.year
        ).scalar() or 0

        pct = (spent / budget.amount * 100) if budget.amount > 0 else 0
        cat = Category.query.get(budget.category_id)
        cat_name = cat.name if cat else 'Overall'

        if pct >= 100:
            msg = f"⚠️ Budget EXCEEDED for {cat_name}! Spent ₹{spent:.0f} of ₹{budget.amount:.0f} ({pct:.0f}%)"
            _add_notification(user_id, msg, 'danger')
            alerts.append({'category': cat_name, 'pct': pct, 'type': 'danger'})
        elif pct >= budget.alert_threshold:
            msg = f"🔔 Budget alert for {cat_name}: {pct:.0f}% used (₹{spent:.0f}/₹{budget.amount:.0f})"
            _add_notification(user_id, msg, 'warning')
            alerts.append({'category': cat_name, 'pct': pct, 'type': 'warning'})
    return alerts


def _add_notification(user_id, message, notif_type='info'):
    recent = Notification.query.filter_by(
        user_id=user_id, message=message, is_read=False
    ).first()
    if not recent:
        notif = Notification(user_id=user_id, message=message, notif_type=notif_type)
        db.session.add(notif)
        db.session.commit()


def get_unread_notifications(user_id):
    return Notification.query.filter_by(user_id=user_id, is_read=False)\
        .order_by(Notification.created_at.desc()).limit(10).all()


def format_currency(amount, currency='INR'):
    symbol = '₹' if currency == 'INR' else '$'
    return f"{symbol}{amount:,.2f}"
