"""Management reports (stage E): one function per report, each returns a list of rows.

The queries come from sql/reports.sql (Part A). The fixed date @now was replaced
by a parameter, so every report can run "as of" any moment.
"""
import config
from db import db_cursor


def _run(sql, params=()):
    """Run a report query and return all rows as dictionaries."""
    with db_cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def occupancy_by_slot(now):
    """Report 1 (3.1): trainings held and average participants per fixed slot."""
    sql = """
        SELECT FS.day_of_week,
               FS.start_time,
               FS.training_kind,
               COUNT(DISTINCT T.training_date) AS num_trainings,
               CASE
                   WHEN COUNT(DISTINCT T.training_date) = 0 THEN 0
                   ELSE ROUND(COUNT(R.trainee_id) / COUNT(DISTINCT T.training_date), 2)
               END AS avg_participants
        FROM fixed_slot AS FS
             LEFT JOIN training AS T
                  ON FS.slot_id = T.slot_id
                  AND TIMESTAMP(T.training_date, FS.start_time)
                      + INTERVAL %s MINUTE <= %s
             LEFT JOIN registration AS R
                  ON T.slot_id = R.slot_id
                  AND T.training_date = R.training_date
                  AND R.status = 'active'
        GROUP BY FS.slot_id, FS.day_of_week, FS.start_time, FS.training_kind
        ORDER BY avg_participants DESC, num_trainings DESC
    """
    return _run(sql, (config.TRAINING_MINUTES, now))


def preferences_by_age_group(now):
    """Report 2 (3.2): registrations by age group, kind and time of day."""
    sql = """
        SELECT CASE
                   WHEN TIMESTAMPDIFF(YEAR, TR.birth_date, P.now_ts) <= 25 THEN 'עד 25'
                   WHEN TIMESTAMPDIFF(YEAR, TR.birth_date, P.now_ts) <= 35 THEN '26-35'
                   WHEN TIMESTAMPDIFF(YEAR, TR.birth_date, P.now_ts) <= 45 THEN '36-45'
                   WHEN TIMESTAMPDIFF(YEAR, TR.birth_date, P.now_ts) <= 55 THEN '46-55'
                   ELSE '56+'
               END AS age_group,
               COUNT(DISTINCT R.trainee_id) AS num_trainees,
               COUNT(*) AS num_registrations,
               SUM(FS.training_kind = 'special') AS special_regs,
               SUM(FS.start_time < '12:00:00') AS morning_regs,
               SUM(FS.start_time >= '12:00:00' AND FS.start_time < '17:00:00') AS noon_regs,
               SUM(FS.start_time >= '17:00:00') AS evening_regs,
               SUM(R.amount_paid) AS extra_payments
        FROM (SELECT CAST(%s AS DATETIME) AS now_ts) AS P
             CROSS JOIN registration AS R
             JOIN trainee AS TR ON TR.id_number = R.trainee_id
             JOIN training AS T ON T.slot_id = R.slot_id
                  AND T.training_date = R.training_date
             JOIN fixed_slot AS FS ON FS.slot_id = T.slot_id
        WHERE R.status = 'active'
          AND TIMESTAMP(T.training_date, FS.start_time)
              + INTERVAL %s MINUTE <= P.now_ts
        GROUP BY age_group
        ORDER BY MIN(TIMESTAMPDIFF(YEAR, TR.birth_date, P.now_ts))
    """
    return _run(sql, (now, config.TRAINING_MINUTES))


def trainer_activity(now):
    """Report 3 (3.3): trainings held and active registrations per trainer."""
    sql = """
        SELECT TR.id_number,
               TR.full_name,
               COUNT(DISTINCT CASE WHEN FS.training_kind = 'regular' THEN T.slot_id END,
                     T.training_date) AS regular_trainings,
               COUNT(CASE WHEN FS.training_kind = 'regular' THEN R.trainee_id END) AS regular_regs,
               COUNT(DISTINCT CASE WHEN FS.training_kind = 'special' THEN T.slot_id END,
                     T.training_date) AS special_trainings,
               COUNT(CASE WHEN FS.training_kind = 'special' THEN R.trainee_id END) AS special_regs,
               COUNT(DISTINCT T.slot_id, T.training_date) AS total_trainings
        FROM trainer AS TR
             JOIN training AS T ON TR.id_number = T.trainer_id
             JOIN fixed_slot AS FS ON T.slot_id = FS.slot_id
             LEFT JOIN registration AS R
                  ON T.slot_id = R.slot_id
                  AND T.training_date = R.training_date
                  AND R.status = 'active'
        WHERE TIMESTAMP(T.training_date, FS.start_time)
              + INTERVAL %s MINUTE <= %s
        GROUP BY TR.id_number, TR.full_name
        ORDER BY total_trainings DESC, TR.full_name
    """
    return _run(sql, (config.TRAINING_MINUTES, now))


def special_entitlement_usage(now):
    """Report 4 (3.4): free and paid special registrations per trainee and month."""
    sql = """
        SELECT TR.id_number,
               TR.full_name,
               DATE_FORMAT(R.training_date, '%Y-%m') AS reg_month,
               SUM(CASE WHEN R.status = 'active' THEN 1 ELSE 0 END) AS active_special_regs,
               SUM(CASE WHEN R.status = 'active' AND R.is_paid = FALSE THEN 1 ELSE 0 END) AS free_regs,
               SUM(CASE WHEN R.is_paid = TRUE THEN 1 ELSE 0 END) AS paid_regs,
               SUM(R.amount_paid) AS total_extra_paid
        FROM registration AS R
             JOIN trainee AS TR ON TR.id_number = R.trainee_id
             JOIN training AS T ON T.slot_id = R.slot_id
                  AND T.training_date = R.training_date
        WHERE T.special_type_name IS NOT NULL
          AND R.registered_at <= %s
        GROUP BY TR.id_number, TR.full_name, reg_month
        ORDER BY TR.full_name, reg_month
    """
    return _run(sql, (now,))


def daily_summary(now):
    """Report 5 (3.5): trainings, registrations, cancellations and extra payments per day."""
    sql = """
        SELECT T.training_date,
               COUNT(DISTINCT T.slot_id) AS num_trainings,
               SUM(CASE WHEN R.status = 'active' THEN 1 ELSE 0 END) AS active_regs,
               SUM(CASE WHEN R.status = 'cancelled' THEN 1 ELSE 0 END) AS cancelled_regs,
               SUM(CASE WHEN R.amount_paid IS NULL THEN 0 ELSE R.amount_paid END) AS total_extra_paid
        FROM training AS T
             JOIN fixed_slot AS FS ON FS.slot_id = T.slot_id
             LEFT JOIN registration AS R
                  ON R.slot_id = T.slot_id
                  AND R.training_date = T.training_date
        WHERE TIMESTAMP(T.training_date, FS.start_time)
              + INTERVAL %s MINUTE <= %s
        GROUP BY T.training_date
        ORDER BY T.training_date
    """
    return _run(sql, (config.TRAINING_MINUTES, now))


def _scalar(sql, params):
    """Run a query that returns a single number, and return that number (0 if empty)."""
    rows = _run(sql, params)
    value = list(rows[0].values())[0] if rows else None
    return value if value is not None else 0


def manager_summary(now):
    """Report 6: key figures for the manager, as of now and since the start of the month."""
    month_start = now.replace(day=1, hour=0, minute=0, second=0)
    today = now.date()

    active_subs = _scalar("""
        SELECT COUNT(DISTINCT TR.id_number)
        FROM trainee AS TR
             JOIN subscription_purchase AS SP ON SP.trainee_id = TR.id_number
             JOIN subscription_plan AS PL ON PL.plan_name = SP.plan_name
        WHERE TR.is_approved = 1 AND TR.health_declaration_signed = 1
          AND SP.purchased_at <= %s
          AND SP.start_date <= %s
          AND %s < SP.start_date + INTERVAL PL.duration_months MONTH
    """, (now, today, today))

    approved = _scalar("""
        SELECT COUNT(*) FROM trainee
        WHERE is_approved = 1 AND registration_date <= %s
    """, (today,))

    pending = _scalar("""
        SELECT COUNT(*) FROM trainee
        WHERE is_approved = 0 AND registration_date <= %s
    """, (today,))

    month_regs = _scalar("""
        SELECT COUNT(*) FROM registration
        WHERE registered_at BETWEEN %s AND %s
    """, (month_start, now))

    month_cancels = _scalar("""
        SELECT COUNT(*) FROM registration
        WHERE status = 'cancelled' AND cancelled_at BETWEEN %s AND %s
    """, (month_start, now))

    occupancy = _scalar("""
        SELECT ROUND(100 * SUM(X.active_regs) / SUM(X.capacity), 1)
        FROM (SELECT COUNT(R.trainee_id) AS active_regs,
                     COALESCE(ST.max_participants, %s) AS capacity
              FROM training AS T
                   JOIN fixed_slot AS FS ON FS.slot_id = T.slot_id
                   LEFT JOIN special_training_type AS ST
                        ON ST.type_name = T.special_type_name
                   LEFT JOIN registration AS R
                        ON R.slot_id = T.slot_id
                        AND R.training_date = T.training_date
                        AND R.status = 'active'
              WHERE T.training_date >= %s
                AND TIMESTAMP(T.training_date, FS.start_time) + INTERVAL %s MINUTE <= %s
              GROUP BY T.slot_id, T.training_date, ST.max_participants) AS X
    """, (config.MAX_REGULAR_PARTICIPANTS, month_start.date(), config.TRAINING_MINUTES, now))

    subscription_income = _scalar("""
        SELECT SUM(amount_paid) FROM subscription_purchase
        WHERE purchased_at BETWEEN %s AND %s
    """, (month_start, now))

    extra_income = _scalar("""
        SELECT SUM(amount_paid) FROM registration
        WHERE is_paid = 1 AND registered_at BETWEEN %s AND %s
    """, (month_start, now))

    return [
        {'metric': 'מנויים בתוקף', 'value': active_subs},
        {'metric': 'מתאמנים מאושרים בלי מנוי בתוקף', 'value': approved - active_subs},
        {'metric': 'ממתינים לאישור מנהל', 'value': pending},
        {'metric': 'הרשמות לאימונים מתחילת החודש', 'value': month_regs},
        {'metric': 'ביטולי הרשמה מתחילת החודש', 'value': month_cancels},
        {'metric': 'תפוסה ממוצעת באימונים שהתקיימו החודש (%)', 'value': occupancy},
        {'metric': 'הכנסות ממנויים מתחילת החודש (₪)', 'value': subscription_income},
        {'metric': 'הכנסות מתשלומים נוספים מתחילת החודש (₪)', 'value': extra_income},
    ]


# Every report the manager can open: URL key -> title, explanation, function and columns.
# Each column is (field name, Hebrew header, display format).
REPORTS = {
    'summary': {
        'title': 'סיכום מנהלים',
        'description': 'מנויים, ממתינים, הרשמות והכנסות: המספרים המרכזיים נכון לתאריך הדוח ומתחילת החודש.',
        'function': manager_summary,
        'columns': [('metric', 'מדד', 'text'), ('value', 'ערך', 'number')],
    },
    'occupancy': {
        'title': 'תפוסה לפי מועד קבוע',
        'description': 'לכל מועד בלוח השבועי: כמה אימונים התקיימו בו וכמה משתתפים הגיעו בממוצע. '
                       'עוזר לזהות מועדים מבוקשים ומועדים חלשים.',
        'function': occupancy_by_slot,
        'columns': [('day_of_week', 'יום', 'day'), ('start_time', 'שעה', 'time'),
                    ('training_kind', 'סוג', 'kind'), ('num_trainings', 'אימונים שהתקיימו', 'int'),
                    ('avg_participants', 'ממוצע משתתפים', 'decimal')],
    },
    'age_groups': {
        'title': 'העדפות מתאמנים לפי קבוצת גיל',
        'description': 'לכל קבוצת גיל: כמה מתאמנים נרשמו, לאילו אימונים ובאיזה חלק של היום, '
                       'וכמה שילמו על אימונים מיוחדים נוספים.',
        'function': preferences_by_age_group,
        'columns': [('age_group', 'קבוצת גיל', 'text'), ('num_trainees', 'מתאמנים', 'int'),
                    ('num_registrations', 'הרשמות', 'int'), ('special_regs', 'מתוכן מיוחדים', 'int'),
                    ('morning_regs', 'בוקר', 'int'), ('noon_regs', 'צהריים', 'int'),
                    ('evening_regs', 'ערב', 'int'), ('extra_payments', 'תשלומים נוספים', 'money')],
    },
    'trainers': {
        'title': 'פעילות מאמנים',
        'description': 'לכל מאמן: כמה אימונים רגילים ומיוחדים העביר בפועל, וכמה מתאמנים היו רשומים אליהם.',
        'function': trainer_activity,
        'columns': [('full_name', 'מאמן', 'text'), ('regular_trainings', 'אימונים רגילים', 'int'),
                    ('regular_regs', 'הרשמות לרגילים', 'int'),
                    ('special_trainings', 'אימונים מיוחדים', 'int'),
                    ('special_regs', 'הרשמות למיוחדים', 'int'),
                    ('total_trainings', 'סך אימונים', 'int')],
    },
    'special_usage': {
        'title': 'ניצול הזכאות לאימונים מיוחדים',
        'description': 'לכל מתאמן ולכל חודש: כמה הרשמות לאימונים מיוחדים היו חינם וכמה בתשלום, '
                       'וכמה שילם בסך הכול.',
        'function': special_entitlement_usage,
        'columns': [('full_name', 'מתאמן', 'text'), ('reg_month', 'חודש', 'month'),
                    ('active_special_regs', 'הרשמות פעילות', 'int'), ('free_regs', 'מתוכן חינם', 'int'),
                    ('paid_regs', 'בתשלום (כולל בוטלו)', 'int'),
                    ('total_extra_paid', 'סך תשלום נוסף', 'money')],
    },
    'daily': {
        'title': 'סיכום יומי',
        'description': 'לכל יום שבו התקיימו אימונים: מספר האימונים, ההרשמות, הביטולים והתשלומים הנוספים.',
        'function': daily_summary,
        'columns': [('training_date', 'תאריך', 'date'), ('num_trainings', 'אימונים', 'int'),
                    ('active_regs', 'הרשמות פעילות', 'int'), ('cancelled_regs', 'ביטולים', 'int'),
                    ('total_extra_paid', 'תשלומים נוספים', 'money')],
    },
}
