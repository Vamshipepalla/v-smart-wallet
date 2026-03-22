from flask import Blueprint, render_template, request
from flask_login import login_required, current_user
from backend.extensions import db
from backend.models import Income, Expense, Category
from backend.utils.helpers import get_unread_notifications
from backend.ml.predictor import predict_next_month_expenses, get_category_predictions, detect_spending_anomalies
from datetime import datetime
import json

analytics_bp = Blueprint('analytics', __name__)


@analytics_bp.route('/')
@login_required
def index():
    uid = current_user.id
    now = datetime.utcnow()

    # Last 12 months income vs expense
    months_labels = []
    income_data = []
    expense_data = []
    for i in range(11, -1, -1):
        m = now.month - i
        y = now.year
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

    # Category-wise spending (all time)
    cat_data = db.session.query(
        Category.name, Category.color, db.func.sum(Expense.amount)
    ).join(Expense, Expense.category_id == Category.id)\
     .filter(Expense.user_id == uid)\
     .group_by(Category.id).order_by(db.func.sum(Expense.amount).desc()).all()

    cat_labels = [r[0] for r in cat_data]
    cat_colors = [r[1] for r in cat_data]
    cat_values = [float(r[2]) for r in cat_data]

    # ML predictions
    prediction, pred_error = predict_next_month_expenses(uid)
    cat_predictions = get_category_predictions(uid)
    anomalies = detect_spending_anomalies(uid)

    # Savings rate per month
    savings_data = []
    for inc, exp in zip(income_data, expense_data):
        rate = ((inc - exp) / inc * 100) if inc > 0 else 0
        savings_data.append(round(rate, 1))

    notifications = get_unread_notifications(uid)

    return render_template('analytics/index.html',
        months_labels=json.dumps(months_labels),
        income_data=json.dumps(income_data),
        expense_data=json.dumps(expense_data),
        cat_labels=json.dumps(cat_labels),
        cat_colors=json.dumps(cat_colors),
        cat_values=json.dumps(cat_values),
        savings_data=json.dumps(savings_data),
        prediction=prediction,
        pred_error=pred_error,
        cat_predictions=cat_predictions,
        anomalies=anomalies,
        notifications=notifications
    )
