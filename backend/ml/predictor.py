import numpy as np
from datetime import datetime, timedelta
from typing import Optional, Tuple, List
from sklearn.linear_model import LinearRegression
from collections import defaultdict
from backend.models import Expense


# ─── Constants ────────────────────────────────────────────────────────────────

MIN_MONTHS_OVERALL = 3        # Minimum months needed for overall prediction
MIN_MONTHS_CATEGORY = 3       # Minimum months needed for category prediction
ANOMALY_STD_MULTIPLIER = 2.0  # How many std deviations = anomaly
MAX_ANOMALIES = 5             # Max anomalies to return
ANOMALY_LOOKBACK_DAYS = 90    # Only look at recent data for anomaly detection


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _group_expenses_by_month(expenses: List) -> dict:
    """Group a list of expense objects into {(year, month): total_amount}."""
    data = {}
    for e in expenses:
        key = (e.date.year, e.date.month)
        data[key] = data.get(key, 0) + e.amount
    return data


def _get_next_month(year: int, month: int) -> Tuple[int, int]:
    """Return (year, month) for the month after the given one."""
    if month == 12:
        return (year + 1, 1)
    return (year, month + 1)


def _months_since_origin(year_month: Tuple[int, int], origin: Tuple[int, int]) -> int:
    """
    Return the number of months between origin and year_month.
    Correctly accounts for gaps - e.g. Jan to Jun = 5, not 1.
    """
    y, m = year_month
    oy, om = origin
    return (y - oy) * 12 + (m - om)


def _fit_monthly_model(expenses: List, min_months: int = 2) -> Optional[dict]:
    """
    Core helper: groups expenses by month, fits LinearRegression,
    and returns prediction metadata.

    Returns None if there is insufficient data.

    Args:
        expenses:   List of Expense ORM objects.
        min_months: Minimum number of distinct months required.

    Returns:
        dict with keys: predicted, trend_coef, r2, months_analyzed,
                        avg_monthly, last_month, predicted_month
        or None if data is insufficient.
    """
    data = _group_expenses_by_month(expenses)

    if len(data) < min_months:
        return None

    sorted_keys = sorted(data.keys())
    origin = sorted_keys[0]

    # Use real month offsets so gaps between months are preserved
    X = np.array([
        _months_since_origin(k, origin) for k in sorted_keys
    ]).reshape(-1, 1)
    y = np.array([data[k] for k in sorted_keys])

    model = LinearRegression()
    model.fit(X, y)

    # Predict one month ahead of the last known month
    last_x = int(X[-1][0])
    predicted = max(0.0, float(model.predict([[last_x + 1]])[0]))

    # The calendar month being predicted
    last_key = sorted_keys[-1]
    pred_year, pred_month = _get_next_month(*last_key)

    return {
        'predicted': round(predicted, 2),
        'predicted_month': f'{pred_year}-{pred_month:02d}',
        'trend_coef': float(model.coef_[0]),
        'r2': round(float(model.score(X, y)), 3),
        'months_analyzed': len(sorted_keys),
        'avg_monthly': round(float(np.mean(y)), 2),
        'last_month': round(float(y[-1]), 2),
    }


# ─── Public Functions ──────────────────────────────────────────────────────────

def predict_next_month_expenses(user_id: int) -> Tuple[Optional[dict], Optional[str]]:
    """
    Predict next month's total expenses using linear regression
    on historical monthly totals.

    Args:
        user_id: The ID of the user.

    Returns:
        (result_dict, None)  on success
        (None, error_string) on failure
    """
    expenses = Expense.query.filter_by(user_id=user_id).all()

    if len(expenses) < MIN_MONTHS_OVERALL:
        return None, (
            f"Not enough data for prediction "
            f"(need at least {MIN_MONTHS_OVERALL} months of expenses)"
        )

    result = _fit_monthly_model(expenses, min_months=MIN_MONTHS_OVERALL)

    if result is None:
        return None, (
            f"Need expense data from at least {MIN_MONTHS_OVERALL} different months"
        )

    return {
        'predicted_month':  result['predicted_month'],
        'predicted_amount': result['predicted'],
        'trend':            'increasing' if result['trend_coef'] > 0 else 'decreasing',
        'confidence_r2':    result['r2'],
        'months_analyzed':  result['months_analyzed'],
        'avg_monthly':      result['avg_monthly'],
        'last_month':       result['last_month'],
    }, None


def get_category_predictions(user_id: int) -> List[dict]:
    """
    Predict next month's spending per expense category.

    Uses a single DB query for all expenses (avoids N+1 queries),
    then fits a model per category.

    Args:
        user_id: The ID of the user.

    Returns:
        List of category prediction dicts, sorted by predicted amount descending.
    """
    from backend.models import Category

    categories = Category.query.filter_by(user_id=user_id, cat_type='expense').all()
    if not categories:
        return []

    category_ids = [c.id for c in categories]

    # Single query - avoids N+1
    all_expenses = (
        Expense.query
        .filter_by(user_id=user_id)
        .filter(Expense.category_id.in_(category_ids))
        .all()
    )

    # Group expenses by category_id in Python
    expenses_by_cat: dict = defaultdict(list)
    for e in all_expenses:
        expenses_by_cat[e.category_id].append(e)

    predictions = []
    for cat in categories:
        cat_expenses = expenses_by_cat.get(cat.id, [])
        result = _fit_monthly_model(cat_expenses, min_months=MIN_MONTHS_CATEGORY)

        if result is None:
            continue  # Not enough data for this category

        predictions.append({
            'category':        cat.name,
            'icon':            cat.icon,
            'color':           cat.color,
            'predicted_month': result['predicted_month'],
            'predicted':       result['predicted'],
            'avg':             result['avg_monthly'],
            'trend':           'up' if result['trend_coef'] > 0 else 'down',
            'confidence_r2':   result['r2'],
            'months_analyzed': result['months_analyzed'],
        })

    return sorted(predictions, key=lambda x: x['predicted'], reverse=True)


def detect_spending_anomalies(
    user_id: int,
    lookback_days: int = ANOMALY_LOOKBACK_DAYS
) -> List[dict]:
    """
    Detect unusually high expense transactions within a recent window.

    Uses z-score: transactions more than ANOMALY_STD_MULTIPLIER standard
    deviations above the mean are flagged as anomalies.

    Args:
        user_id:       The ID of the user.
        lookback_days: How many days of history to consider (default 90).

    Returns:
        List of anomaly dicts sorted by z_score descending, max MAX_ANOMALIES items.
    """
    cutoff = datetime.utcnow() - timedelta(days=lookback_days)

    expenses = (
        Expense.query
        .filter_by(user_id=user_id)
        .filter(Expense.date >= cutoff)
        .all()
    )

    if len(expenses) < 5:
        return []

    amounts = np.array([e.amount for e in expenses])
    mean = float(np.mean(amounts))
    std = float(np.std(amounts))

    # If all amounts are identical, there are no anomalies
    if std == 0:
        return []

    threshold = mean + ANOMALY_STD_MULTIPLIER * std

    anomalies = []
    for e in expenses:
        if e.amount > threshold:
            z_score = round((e.amount - mean) / std, 2)
            anomalies.append({
                'date':        e.date.strftime('%Y-%m-%d'),
                'amount':      e.amount,
                'description': e.description,
                'category':    e.category.name if e.category else 'Uncategorized',
                'z_score':     z_score,
            })

    return sorted(anomalies, key=lambda x: x['z_score'], reverse=True)[:MAX_ANOMALIES]