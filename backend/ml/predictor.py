import numpy as np
from datetime import datetime, timedelta
from sklearn.linear_model import LinearRegression
from backend.extensions import db
from backend.models import Expense, Income


def predict_next_month_expenses(user_id):
    """Predict next month's expenses using linear regression on historical data."""
    expenses = Expense.query.filter_by(user_id=user_id).all()
    if len(expenses) < 3:
        return None, "Not enough data for prediction (need at least 3 months of data)"

    # Group by month
    data = {}
    for e in expenses:
        key = (e.date.year, e.date.month)
        data[key] = data.get(key, 0) + e.amount

    if len(data) < 3:
        return None, "Need data from at least 3 different months"

    sorted_keys = sorted(data.keys())
    X = np.array(range(len(sorted_keys))).reshape(-1, 1)
    y = np.array([data[k] for k in sorted_keys])

    model = LinearRegression()
    model.fit(X, y)

    next_idx = len(sorted_keys)
    predicted = float(model.predict([[next_idx]])[0])
    predicted = max(0, predicted)

    # Confidence based on R²
    r2 = model.score(X, y)
    trend = "increasing" if model.coef_[0] > 0 else "decreasing"

    return {
        'predicted_amount': round(predicted, 2),
        'trend': trend,
        'r2_score': round(r2, 3),
        'months_analyzed': len(sorted_keys),
        'avg_monthly': round(float(np.mean(y)), 2),
        'last_month': round(float(y[-1]), 2)
    }, None


def get_category_predictions(user_id):
    """Predict spending per category for next month."""
    from backend.models import Category
    categories = Category.query.filter_by(user_id=user_id, cat_type='expense').all()
    predictions = []

    for cat in categories:
        expenses = Expense.query.filter_by(user_id=user_id, category_id=cat.id).all()
        if len(expenses) < 2:
            continue

        data = {}
        for e in expenses:
            key = (e.date.year, e.date.month)
            data[key] = data.get(key, 0) + e.amount

        if len(data) < 2:
            continue

        sorted_keys = sorted(data.keys())
        X = np.array(range(len(sorted_keys))).reshape(-1, 1)
        y = np.array([data[k] for k in sorted_keys])

        model = LinearRegression()
        model.fit(X, y)
        predicted = max(0, float(model.predict([[len(sorted_keys)]])[0]))

        predictions.append({
            'category': cat.name,
            'icon': cat.icon,
            'color': cat.color,
            'predicted': round(predicted, 2),
            'avg': round(float(np.mean(y)), 2),
            'trend': 'up' if model.coef_[0] > 0 else 'down'
        })

    return sorted(predictions, key=lambda x: x['predicted'], reverse=True)


def detect_spending_anomalies(user_id):
    """Detect unusual spending patterns."""
    expenses = Expense.query.filter_by(user_id=user_id).all()
    if len(expenses) < 5:
        return []

    amounts = [e.amount for e in expenses]
    mean = np.mean(amounts)
    std = np.std(amounts)
    threshold = mean + 2 * std

    anomalies = []
    for e in expenses:
        if e.amount > threshold:
            anomalies.append({
                'date': e.date.strftime('%Y-%m-%d'),
                'amount': e.amount,
                'description': e.description,
                'z_score': round((e.amount - mean) / std, 2) if std > 0 else 0
            })

    return sorted(anomalies, key=lambda x: x['amount'], reverse=True)[:5]
