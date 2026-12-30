"""מתאמנים מהצד של המנהל (D2, D9): אישור מתאמנים חדשים, ובהמשך חיפוש וצפייה."""
from db import db_cursor


def pending():
    """מתאמנים שנרשמו ועוד מחכים לאישור, מהוותיק לחדש."""
    with db_cursor() as cur:
        cur.execute('SELECT id_number, full_name, email, phone, registration_date, '
                    'health_declaration_signed '
                    'FROM trainee WHERE is_approved = 0 '
                    'ORDER BY registration_date, full_name')
        return cur.fetchall()


def approve(trainee_id):
    """מאשרת מתאמן ממתין. מחזירה את שמו, או None אם אין מתאמן ממתין עם תעודת הזהות הזו."""
    # כלל (הנחיות, "רקע"): רק אחרי שמנהל אישר את המתאמן הוא יכול לרכוש מנוי. אין צורך לתעד מי אישר.
    with db_cursor() as cur:
        cur.execute('SELECT full_name FROM trainee WHERE id_number = %s AND is_approved = 0',
                    (trainee_id,))
        row = cur.fetchone()
        if row is None:
            return None
        cur.execute('UPDATE trainee SET is_approved = 1 WHERE id_number = %s', (trainee_id,))
    return row['full_name']


# ---------------------------------------------------------------------
# D9: צפייה במתאמנים
# ---------------------------------------------------------------------
def search(text=''):
    """כל המתאמנים, או רק אלה שהשם, ת"ז, הדוא"ל או הטלפון שלהם מכילים את הטקסט."""
    text = (text or '').strip()
    sql = ('SELECT id_number, full_name, email, phone, registration_date, is_approved '
           'FROM trainee')
    params = ()
    if text:
        sql += ' WHERE full_name LIKE %s OR id_number LIKE %s OR email LIKE %s OR phone LIKE %s'
        pattern = f'%{text}%'
        # הטלפונים שמורים בלי מקף, ולכן מחפשים גם בלעדיו
        params = (pattern, pattern, pattern, f'%{text.replace("-", "") or text}%')
    with db_cursor() as cur:
        cur.execute(sql + ' ORDER BY full_name', params)
        return cur.fetchall()


def find(trainee_id):
    """כל הפרטים של מתאמן אחד, או None."""
    with db_cursor() as cur:
        cur.execute('SELECT id_number, full_name, email, phone, birth_date, city, street, '
                    'house_number, registration_date, health_declaration_signed, is_approved '
                    'FROM trainee WHERE id_number = %s', (trainee_id,))
        return cur.fetchone()


def purchases(trainee_id):
    """כל רכישות המנוי של המתאמן, מהחדשה לישנה, עם תאריך הסיום."""
    with db_cursor() as cur:
        cur.execute('SELECT SP.plan_name, SP.purchased_at, SP.amount_paid, SP.start_date, '
                    'SP.start_date + INTERVAL PL.duration_months MONTH - INTERVAL 1 DAY AS last_day '
                    'FROM subscription_purchase SP '
                    'JOIN subscription_plan PL ON PL.plan_name = SP.plan_name '
                    'WHERE SP.trainee_id = %s ORDER BY SP.start_date DESC', (trainee_id,))
        return cur.fetchall()


def registrations(trainee_id):
    """כל ההרשמות של המתאמן, פעילות ומבוטלות, מהאימון החדש לישן."""
    with db_cursor() as cur:
        cur.execute('SELECT TIMESTAMP(R.training_date, FS.start_time) AS starts_at, '
                    'T.special_type_name, TR.full_name AS trainer_name, '
                    'R.registered_at, R.status, R.cancelled_at, R.is_paid, R.amount_paid '
                    'FROM registration R '
                    'JOIN training T ON T.slot_id = R.slot_id AND T.training_date = R.training_date '
                    'JOIN fixed_slot FS ON FS.slot_id = R.slot_id '
                    'JOIN trainer TR ON TR.id_number = T.trainer_id '
                    'WHERE R.trainee_id = %s ORDER BY starts_at DESC', (trainee_id,))
        return cur.fetchall()
