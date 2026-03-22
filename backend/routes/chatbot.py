from flask import Blueprint, request, render_template
from flask_login import login_required, current_user
from backend.extensions import db
from backend.models import Income, Expense, Category, Account, Budget
from backend.utils.helpers import get_unread_notifications
from datetime import datetime
import os
import json

chatbot_bp = Blueprint('chatbot', __name__)


def get_financial_context(uid):
    """Build a financial context summary for the AI."""
    now = datetime.utcnow()
    month, year = now.month, now.year

    total_income = db.session.query(db.func.sum(Income.amount)).filter_by(user_id=uid).scalar() or 0
    total_expense = db.session.query(db.func.sum(Expense.amount)).filter_by(user_id=uid).scalar() or 0

    monthly_income = db.session.query(db.func.sum(Income.amount)).filter(
        Income.user_id == uid,
        db.extract('month', Income.date) == month,
        db.extract('year', Income.date) == year
    ).scalar() or 0

    monthly_expense = db.session.query(db.func.sum(Expense.amount)).filter(
        Expense.user_id == uid,
        db.extract('month', Expense.date) == month,
        db.extract('year', Expense.date) == year
    ).scalar() or 0

    cat_data = db.session.query(
        Category.name, db.func.sum(Expense.amount)
    ).join(Expense, Expense.category_id == Category.id)\
     .filter(Expense.user_id == uid,
             db.extract('month', Expense.date) == month,
             db.extract('year', Expense.date) == year)\
     .group_by(Category.id).order_by(db.func.sum(Expense.amount).desc()).limit(5).all()

    accounts = Account.query.filter_by(user_id=uid).all()

    context = f"""User's Financial Summary:
- All-time Total Income: ₹{total_income:,.2f}
- All-time Total Expenses: ₹{total_expense:,.2f}
- Net Balance: ₹{total_income - total_expense:,.2f}
- This Month Income: ₹{monthly_income:,.2f}
- This Month Expenses: ₹{monthly_expense:,.2f}
- This Month Net: ₹{monthly_income - monthly_expense:,.2f}
- Accounts: {', '.join([f'{a.name} (₹{a.balance:,.2f})' for a in accounts])}
- Top spending categories this month: {', '.join([f'{r[0]}: ₹{r[1]:,.2f}' for r in cat_data]) or 'None yet'}"""
    return context


@chatbot_bp.route('/ask', methods=['POST'])
@login_required
def ask():
    data = request.get_json()
    user_message = data.get('message', '').strip()
    if not user_message:
        return {'response': 'Please type a message.'}

    financial_context = get_financial_context(current_user.id)
    api_key = os.getenv('ANTHROPIC_API_KEY')

    if not api_key or api_key == 'your_anthropic_api_key':
        # Fallback rule-based responses
        response = _rule_based_response(user_message, current_user.id)
        return {'response': response}

    try:
        import urllib.request
        import urllib.error

        system_prompt = f"""You are a friendly and knowledgeable financial assistant for Virtual Smart Wallet.
You help users understand their finances, give budgeting advice, and answer questions about their spending patterns.
Always be concise, helpful, and encouraging.

{financial_context}

Provide specific, actionable advice based on their actual data. Keep responses under 200 words."""

        payload = json.dumps({
            "model": "claude-sonnet-4-20250514",
            "max_tokens": 512,
            "messages": [{"role": "user", "content": user_message}],
            "system": system_prompt
        }).encode('utf-8')

        req = urllib.request.Request(
            'https://api.anthropic.com/v1/messages',
            data=payload,
            headers={
                'Content-Type': 'application/json',
                'x-api-key': api_key,
                'anthropic-version': '2023-06-01'
            }
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            result = json.loads(resp.read().decode('utf-8'))
            ai_response = result['content'][0]['text']
            return {'response': ai_response}

    except Exception as e:
        response = _rule_based_response(user_message, current_user.id)
        return {'response': response}


def _rule_based_response(message, uid):
    msg = message.lower()
    now = datetime.utcnow()
    month, year = now.month, now.year

    if any(w in msg for w in ['balance', 'total', 'how much']):
        total_income = db.session.query(db.func.sum(Income.amount)).filter_by(user_id=uid).scalar() or 0
        total_expense = db.session.query(db.func.sum(Expense.amount)).filter_by(user_id=uid).scalar() or 0
        return f"Your current net balance is ₹{total_income - total_expense:,.2f} (Total Income: ₹{total_income:,.2f}, Total Expenses: ₹{total_expense:,.2f})"

    elif any(w in msg for w in ['spend', 'expense', 'spending']):
        monthly = db.session.query(db.func.sum(Expense.amount)).filter(
            Expense.user_id == uid,
            db.extract('month', Expense.date) == month,
            db.extract('year', Expense.date) == year
        ).scalar() or 0
        return f"This month you've spent ₹{monthly:,.2f}. Check the Analytics page for a detailed category breakdown and trends!"

    elif any(w in msg for w in ['income', 'earn', 'salary']):
        monthly = db.session.query(db.func.sum(Income.amount)).filter(
            Income.user_id == uid,
            db.extract('month', Income.date) == month,
            db.extract('year', Income.date) == year
        ).scalar() or 0
        return f"Your income this month is ₹{monthly:,.2f}. Add all your income sources in the Income section to keep accurate records."

    elif any(w in msg for w in ['budget', 'limit']):
        return "You can set monthly budgets per category in the Budget section. I'll alert you when you're approaching your limits!"

    elif any(w in msg for w in ['save', 'saving', 'tip']):
        return "💡 Tips: 1) Follow the 50/30/20 rule (needs/wants/savings). 2) Track all small expenses. 3) Set budget limits for discretionary categories. 4) Review your monthly report to spot trends!"

    elif any(w in msg for w in ['predict', 'forecast', 'next month']):
        return "Check the Analytics page for ML-powered predictions of your next month's expenses based on your spending history!"

    elif any(w in msg for w in ['report', 'download', 'pdf']):
        return "You can generate and download detailed PDF reports in the Reports section. Choose monthly, yearly, or custom date ranges!"

    else:
        return "I'm your financial assistant! I can help with: balance queries, spending analysis, budgeting tips, savings advice, and more. What would you like to know about your finances?"
