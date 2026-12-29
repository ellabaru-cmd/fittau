"""הרשמות של מתאמן לאימונים: קריאה (C1), הרשמה בטרנזקציה (C5, C6) וביטול (C7)."""
from datetime import date, timedelta

import clock
import config
from db import db_cursor, get_db

DAY_NAMES = ['ראשון', 'שני', 'שלישי', 'רביעי', 'חמישי', 'שישי', 'שבת']


def ends_at(starts_at):
    """שעת הסיום של אימון. משך האימון אחיד לכל האימונים, ולכן היא מחושבת ולא נשמרת."""
    return starts_at + timedelta(minutes=config.TRAINING_MINUTES)


class BusinessRuleError(Exception):
    """הפעולה נחסמה בגלל כלל עסקי. ההודעה מוצגת למתאמן כמו שהיא."""


class PaymentRequired(Exception):
    """המכסה החינמית לאימונים מיוחדים בחודש נגמרה: צריך אישור תשלום (C6)."""

    def __init__(self, training):
        """training: פרטי האימון, כדי שמסך האישור יוכל להציג את המחיר."""
        super().__init__('ההרשמה לאימון הזה בתשלום.')
        self.training = training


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
        row['ends_at'] = ends_at(row['starts_at'])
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


def week_start(day):
    """יום ראשון של השבוע (ראשון–שבת) שבו נמצא day."""
    return day - timedelta(days=day.isoweekday() % 7)


def register(trainee, slot_id, training_date, confirm_paid=False):
    """רושמת מתאמן לאימון. כל הבדיקות וההכנסה רצות בטרנזקציה אחת.

    שורת האימון ננעלת ב-SELECT ... FOR UPDATE, כך ששני מתאמנים שנרשמים
    באותו רגע למקום האחרון לא יכולים לעבור את בדיקת התפוסה יחד.
    מחזירה את פרטי האימון. זורקת BusinessRuleError כשכלל נחסם,
    ו-PaymentRequired כשנדרש תשלום ועוד לא אושר (confirm_paid=False).
    """
    from services.subscriptions import subscription_status  # כדי להימנע מייבוא מעגלי
    from services.timetable import window_end

    conn = get_db()
    # READ COMMITTED: אחרי שהנעילה משתחררת, הספירות רואות את מה שהטרנזקציה
    # הקודמת שמרה. בברירת המחדל (REPEATABLE READ) הן היו רואות "צילום" ישן,
    # ושני מתאמנים היו נרשמים למקום האחרון (נבדק עם שני threads).
    conn.start_transaction(isolation_level='READ COMMITTED')
    cur = conn.cursor(dictionary=True)
    try:
        now = clock.now()
        # נעילת שורת האימון קודם כל, עד סוף הטרנזקציה
        cur.execute("""
            SELECT T.slot_id, T.training_date, FS.training_kind, T.special_type_name,
                   TIMESTAMP(T.training_date, FS.start_time) AS starts_at,
                   COALESCE(ST.max_participants, %s) AS capacity,
                   ST.registration_price AS price
            FROM training AS T
            JOIN fixed_slot AS FS ON FS.slot_id = T.slot_id
            LEFT JOIN special_training_type AS ST ON ST.type_name = T.special_type_name
            WHERE T.slot_id = %s AND T.training_date = %s
            FOR UPDATE OF T
        """, (config.MAX_REGULAR_PARTICIPANTS, slot_id, training_date))
        training = cur.fetchone()
        if training is None:
            raise BusinessRuleError('האימון לא נמצא.')
        training['ends_at'] = ends_at(training['starts_at'])

        # 1-2. מנוי בתוקף והצהרה חתומה
        # כלל (הנחיות, "רקע"): רק בעל מנוי בתוקף מבצע פעולות שקשורות לאימונים.
        status = subscription_status(trainee)
        if not status['purchase']:
            raise BusinessRuleError('אין לך מנוי בתוקף.')
        if not status['health_signed']:
            raise BusinessRuleError('צריך לחתום על הצהרת הבריאות לפני ההרשמה.')

        # 3-4. חלון של 14 יום, והאימון עוד לא התחיל
        # כלל (הנחיות, "אימונים ולוח פעילות"): ההרשמה פתוחה בחלון ההרשמה (14 יום) ועד מועד תחילת האימון.
        if training['starts_at'] <= now:
            raise BusinessRuleError('האימון כבר התחיל, ואי אפשר להירשם אליו.')
        if training['starts_at'] > window_end(now):
            raise BusinessRuleError(f'אפשר להירשם רק לאימונים ב-{config.WINDOW_DAYS} הימים הקרובים.')

        # 5. לא רשומה כבר, ולא ביטלה בעבר
        # כלל (הנחיות, "אימונים ולוח פעילות"): לאחר ביטול הרשמה לאימון, אי אפשר להירשם אליו מחדש.
        cur.execute("""
            SELECT status FROM registration
            WHERE trainee_id = %s AND slot_id = %s AND training_date = %s
        """, (trainee.id, slot_id, training_date))
        existing = cur.fetchone()
        if existing and existing['status'] == 'active':
            raise BusinessRuleError('את כבר רשומה לאימון הזה.')
        if existing:
            raise BusinessRuleError('ביטלת את ההרשמה לאימון הזה, ולא ניתן להירשם אליו שוב.')

        # 6. מקום פנוי
        # כלל (הנחיות, "אימונים ולוח פעילות"): עד 20 משתתפים ברגיל, ועד המקסימום של הסוג במיוחד (הרשמות פעילות).
        cur.execute("""
            SELECT COUNT(*) AS n FROM registration
            WHERE slot_id = %s AND training_date = %s AND status = 'active'
        """, (slot_id, training_date))
        if cur.fetchone()['n'] >= training['capacity']:
            raise BusinessRuleError('האימון מלא.')

        # 7. אימון רגיל: מכסה שבועית. אימון מיוחד: חינם או בתשלום.
        is_paid, amount = False, 0
        if training['training_kind'] == 'regular':
            # כלל (הנחיות, "אימונים ולוח פעילות"): עד 3 הרשמות פעילות לאימונים רגילים בשבוע ראשון-שבת, לפי תאריך האימון.
            start = week_start(training['training_date'])
            cur.execute("""
                SELECT COUNT(*) AS n
                FROM registration AS R
                JOIN fixed_slot AS FS ON FS.slot_id = R.slot_id
                WHERE R.trainee_id = %s AND R.status = 'active'
                  AND FS.training_kind = 'regular'
                  AND R.training_date >= %s AND R.training_date < %s
            """, (trainee.id, start, start + timedelta(days=7)))
            if cur.fetchone()['n'] >= config.WEEKLY_REGULAR_LIMIT:
                raise BusinessRuleError(
                    f'הגעת למכסה של {config.WEEKLY_REGULAR_LIMIT} אימונים רגילים '
                    f'בשבוע של {start.strftime("%d.%m")}.')
        # כלל (הנחיות, "אימונים ולוח פעילות"): 2 הרשמות חינם למיוחד בחודש של האימון, ואחר כך תשלום באישור.
        elif free_specials_used(trainee.id, training['training_date']) >= config.FREE_SPECIAL_PER_MONTH:
            if not confirm_paid:
                raise PaymentRequired(training)
            is_paid, amount = True, training['price']

        cur.execute("""
            INSERT INTO registration
                (trainee_id, slot_id, training_date, registered_at, status, is_paid, amount_paid)
            VALUES (%s, %s, %s, %s, 'active', %s, %s)
        """, (trainee.id, slot_id, training_date, now, is_paid, amount))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()

    training['is_paid'], training['amount_paid'] = is_paid, amount
    return training


def history_for(trainee_id):
    """כל ההרשמות של המתאמן, כולל מבוטלות: (עתידיים, שעברו).

    עתידי = אימון שעוד לא התחיל, ולכן עוד אפשר לבטל אותו.
    העתידיים מהקרוב לרחוק, ואלה שעברו מהאחרון לראשון.
    """
    now = clock.now()
    with db_cursor() as cur:
        cur.execute("""
            SELECT R.slot_id, R.training_date, R.status, R.registered_at, R.cancelled_at,
                   R.is_paid, R.amount_paid,
                   TIMESTAMP(T.training_date, FS.start_time) AS starts_at,
                   FS.day_of_week, T.special_type_name,
                   TR.full_name AS trainer_name
            FROM registration AS R
            JOIN training AS T
                 ON T.slot_id = R.slot_id AND T.training_date = R.training_date
            JOIN fixed_slot AS FS ON FS.slot_id = T.slot_id
            JOIN trainer AS TR ON TR.id_number = T.trainer_id
            WHERE R.trainee_id = %s
            ORDER BY starts_at
        """, (trainee_id,))
        rows = cur.fetchall()
    for row in rows:
        row['day_name'] = DAY_NAMES[row['day_of_week'] - 1]
        row['ends_at'] = ends_at(row['starts_at'])
    future = [r for r in rows if r['starts_at'] > now]
    past = [r for r in rows if r['starts_at'] <= now][::-1]
    return future, past


def cancel(trainee_id, slot_id, training_date):
    """מבטלת הרשמה פעילה לפני תחילת האימון. השורה נשארת עם status='cancelled'.

    אין מחיקה ואין החזר. מחזירה את ההרשמה (כולל is_paid) כדי שאפשר יהיה
    להציג הודעה מתאימה. זורקת BusinessRuleError כשאי אפשר לבטל.
    """
    conn = get_db()
    conn.start_transaction(isolation_level='READ COMMITTED')
    cur = conn.cursor(dictionary=True)
    try:
        now = clock.now()
        cur.execute("""
            SELECT R.status, R.is_paid, R.amount_paid, T.special_type_name,
                   TIMESTAMP(T.training_date, FS.start_time) AS starts_at
            FROM registration AS R
            JOIN training AS T
                 ON T.slot_id = R.slot_id AND T.training_date = R.training_date
            JOIN fixed_slot AS FS ON FS.slot_id = T.slot_id
            WHERE R.trainee_id = %s AND R.slot_id = %s AND R.training_date = %s
            FOR UPDATE OF R
        """, (trainee_id, slot_id, training_date))
        reg = cur.fetchone()
        if reg is None:
            raise BusinessRuleError('ההרשמה לא נמצאה.')
        if reg['status'] == 'cancelled':
            raise BusinessRuleError('ההרשמה הזו כבר בוטלה.')
        if reg['starts_at'] <= now:
            raise BusinessRuleError('אפשר לבטל רק לפני תחילת האימון.')

        # כלל (הנחיות, "אימונים ולוח פעילות"): ביטול לא מוחק את ההרשמה ולא מחזיר תשלום. השורה נשמרת לדוחות.

        cur.execute("""
            UPDATE registration SET status = 'cancelled', cancelled_at = %s
            WHERE trainee_id = %s AND slot_id = %s AND training_date = %s
        """, (now, trainee_id, slot_id, training_date))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
    return reg
