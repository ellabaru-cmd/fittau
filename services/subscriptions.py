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

    מחזירה dict: active (bool), purchase (או None), health_signed (bool),
    ו-covered_until: היום האחרון שמכוסה, כולל מנויים שנרכשו מראש ברצף.
    """
    # כלל (הנחיות, "רקע"): מנוי בתוקף = הצהרת בריאות חתומה + תשלום שמכסה את התקופה הנוכחית.
    purchase = current_purchase(trainee.id)
    covered_until = next_start_date(trainee.id) - timedelta(days=1) if purchase else None
    return {
        'active': bool(purchase) and trainee.health_signed,
        'purchase': purchase,
        'health_signed': trainee.health_signed,
        'covered_until': covered_until,
    }


# ---------------------------------------------------------------------
# C3: רכישת מנוי
# ---------------------------------------------------------------------
def plans():
    """כל תוכניות המנוי עם המחיר הנוכחי שלהן."""
    with db_cursor() as cur:
        cur.execute('SELECT plan_name, duration_months, price '
                    'FROM subscription_plan ORDER BY duration_months')
        return cur.fetchall()


def find_plan(plan_name):
    """תוכנית מנוי אחת (שם, משך בחודשים ומחיר), או None."""
    with db_cursor() as cur:
        cur.execute('SELECT plan_name, duration_months, price '
                    'FROM subscription_plan WHERE plan_name = %s', (plan_name,))
        return cur.fetchone()


def next_start_date(trainee_id):
    """מנוי חדש מתחיל היום, או ביום שאחרי סוף המנוי האחרון אם הוא עוד לא נגמר.

    כך מנוי שנרכש מראש לא "מבזבז" ימים שכבר שולמו.
    """
    # כלל (הנחיות, "רקע"): בלי מנוי שטרם הסתיים, המנוי מתחיל ביום הרכישה. אחרת, ביום שאחרי סוף התקופה האחרונה.
    today = clock.today()
    with db_cursor() as cur:
        # end_date הוא היום הראשון שכבר לא מכוסה, כלומר היום שאחרי סוף המנוי
        cur.execute("""
            SELECT MAX(SP.start_date + INTERVAL PL.duration_months MONTH) AS end_date
            FROM subscription_purchase AS SP
            JOIN subscription_plan AS PL ON PL.plan_name = SP.plan_name
            WHERE SP.trainee_id = %s AND SP.purchased_at <= %s
        """, (trainee_id, clock.now()))
        end_date = cur.fetchone()['end_date']
    return max(today, end_date) if end_date else today


def quote(trainee_id, plan_name):
    """מה הרכישה תהיה, בלי לשמור כלום: תוכנית, תאריכים וסכום. None אם אין תוכנית כזו."""
    plan = find_plan(plan_name)
    if plan is None:
        return None
    start = next_start_date(trainee_id)
    with db_cursor() as cur:
        # אותו חישוב חודשים כמו בכל השאילתות, כדי שסופי חודש יתנהגו זהה
        cur.execute('SELECT CAST(%s AS DATE) + INTERVAL %s MONTH AS end_date', (start, plan['duration_months']))
        end_date = cur.fetchone()['end_date']
    return {
        'plan_name': plan['plan_name'],
        'duration_months': plan['duration_months'],
        'price': plan['price'],
        'start_date': start,
        'last_day': end_date - timedelta(days=1),
    }


def purchase(trainee, plan_name):
    """רוכשת מנוי ומחזירה את פרטי הרכישה.

    amount_paid נשמר לפי המחיר של היום, כך ששינוי מחיר עתידי (D8) לא משנה רכישות קודמות.
    """
    # כלל (הנחיות, "רקע"): רק מתאמן שמנהל אישר יכול לרכוש מנוי.
    if not trainee.is_approved:
        raise ValueError('רק מתאמן שאושר יכול לרכוש מנוי.')
    q = quote(trainee.id, plan_name)
    if q is None:
        raise ValueError('תוכנית המנוי לא קיימת.')
    # כלל (הנחיות, "רקע"): לכל רכישה נשמרים סוג המנוי, מועד הרכישה והסכום ששולם בפועל.
    with db_cursor() as cur:
        cur.execute("""
            INSERT INTO subscription_purchase
                (trainee_id, plan_name, purchased_at, amount_paid, start_date)
            VALUES (%s, %s, %s, %s, %s)
        """, (trainee.id, q['plan_name'], clock.now(), q['price'], q['start_date']))
    return q
