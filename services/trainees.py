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
    with db_cursor() as cur:
        cur.execute('SELECT full_name FROM trainee WHERE id_number = %s AND is_approved = 0',
                    (trainee_id,))
        row = cur.fetchone()
        if row is None:
            return None
        cur.execute('UPDATE trainee SET is_approved = 1 WHERE id_number = %s', (trainee_id,))
    return row['full_name']
