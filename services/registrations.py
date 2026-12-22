"""הרשמות של מתאמן לאימונים: בשלב הזה רק קריאה (C1). ההרשמה והביטול יגיעו ב-C5 וב-C6."""
from datetime import date

import clock
import config
from db import db_cursor

DAY_NAMES = ['ראשון', 'שני', 'שלישי', 'רביעי', 'חמישי', 'שישי', 'שבת']


def upcoming_for(trainee_id):
    """ההרשמות הפעילות של המתאמן לאימונים שעוד לא הסתיימו, מהקרוב לרחוק."""
    with db_cursor() as cur:
        cur.execute("""
            SELECT TIMESTAMP(T.training_date, FS.start_time) AS starts_at,
                   FS.day_of_week,
                   FS.training_kind,
                   T.special_type_name,
                   TR.full_name AS trainer_name,
                   R.is_paid, R.amount_paid
            FROM registration AS R
            JOIN training AS T
                 ON T.slot_id = R.slot_id AND T.training_date = R.training_date
            JOIN fixed_slot AS FS ON FS.slot_id = T.slot_id
            JOIN trainer AS TR ON TR.id_number = T.trainer_id
            WHERE R.trainee_id = %s
              AND R.status = 'active'
              AND TIMESTAMP(T.training_date, FS.start_time) + INTERVAL %s MINUTE > %s
            ORDER BY starts_at
        """, (trainee_id, config.TRAINING_MINUTES, clock.now()))
        rows = cur.fetchall()
    for row in rows:
        row['day_name'] = DAY_NAMES[row['day_of_week'] - 1]
    return rows


def free_specials_used(trainee_id, day=None):
    """כמה הרשמות פעילות ללא תשלום לאימונים מיוחדים יש למתאמן בחודש של day.

    החודש נקבע לפי תאריך האימון, ולא לפי מועד ההרשמה (לפי ההנחיות).
    """
    day = day or clock.today()
    month_start = date(day.year, day.month, 1)
    with db_cursor() as cur:
        cur.execute("""
            SELECT COUNT(*) AS used
            FROM registration AS R
            JOIN training AS T
                 ON T.slot_id = R.slot_id AND T.training_date = R.training_date
            WHERE R.trainee_id = %s
              AND R.status = 'active'
              AND R.is_paid = FALSE
              AND T.special_type_name IS NOT NULL
              AND T.training_date >= %s
              AND T.training_date < %s + INTERVAL 1 MONTH
        """, (trainee_id, month_start, month_start))
        return cur.fetchone()['used']
