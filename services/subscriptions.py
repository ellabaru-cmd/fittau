"""מנויים: מצב מנוי של מתאמן (C1), ובהמשך תוכניות ורכישה (C3).

תאריך הסיום לא נשמר בטבלה. מחשבים אותו: start_date + duration_months.
המנוי בתוקף מ-start_date (כולל) ועד הסוף (לא כולל), כמו בדוחות.
"""
from datetime import timedelta

import clock
from db import db_cursor


def current_purchase(trainee_id, day=None):
    """הרכישה שמכסה את היום day (ברירת מחדל: היום), או None.

    מחזירה dict עם plan_name, start_date ו-last_day (היום האחרון של המנוי).
    """
    day = day or clock.today()
    with db_cursor() as cur:
        cur.execute("""
            SELECT SP.plan_name, SP.start_date,
                   SP.start_date + INTERVAL PL.duration_months MONTH AS end_date
            FROM subscription_purchase AS SP
            JOIN subscription_plan AS PL ON PL.plan_name = SP.plan_name
            WHERE SP.trainee_id = %s
              AND SP.purchased_at <= %s
              AND SP.start_date <= %s
              AND %s < SP.start_date + INTERVAL PL.duration_months MONTH
            ORDER BY SP.start_date DESC
            LIMIT 1
        """, (trainee_id, clock.now(), day, day))
        row = cur.fetchone()
    if row:
        row['last_day'] = row['end_date'] - timedelta(days=1)
    return row


def subscription_status(trainee):
    """מנוי בתוקף = הצהרת בריאות חתומה + רכישה שמכסה את היום.

    מחזירה dict: active (bool), purchase (או None), health_signed (bool).
    """
    purchase = current_purchase(trainee.id)
    return {
        'active': bool(purchase) and trainee.health_signed,
        'purchase': purchase,
        'health_signed': trainee.health_signed,
    }
