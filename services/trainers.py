"""שכבת המאמנים (D3, D4): מאמנים, הסרה והסמכות."""
import clock
from db import db_cursor


class Trainer:
    """מאמן במכון. מאמן לא נמחק לעולם: בהסרה נשמר לו removal_date."""

    def __init__(self, row):
        self._id = row['id_number']
        self._full_name = row['full_name']
        self._phone = row['phone']
        self._birth_date = row['birth_date']
        self._removal_date = row['removal_date']

    @property
    def id(self):
        return self._id

    @property
    def full_name(self):
        return self._full_name

    @property
    def phone(self):
        return self._phone

    @property
    def birth_date(self):
        return self._birth_date

    @property
    def removal_date(self):
        return self._removal_date

    @property
    def is_active(self):
        """פעיל = לא הוסר, או שתאריך ההסרה שלו עוד לא הגיע."""
        return self._removal_date is None or self._removal_date > clock.today()

    # ----- קריאה מה-DB -----

    @classmethod
    def find_by_id(cls, id_number):
        with db_cursor() as cur:
            cur.execute('SELECT * FROM trainer WHERE id_number = %s', (id_number,))
            row = cur.fetchone()
        return cls(row) if row else None

    @classmethod
    def all(cls, status='active'):
        """רשימת מאמנים לפי שם. status הוא 'active' (ברירת מחדל), 'removed' או 'all'."""
        today = clock.today()
        if status == 'removed':
            where, params = 'WHERE removal_date IS NOT NULL AND removal_date <= %s', (today,)
        elif status == 'all':
            where, params = '', ()
        else:
            where, params = 'WHERE removal_date IS NULL OR removal_date > %s', (today,)
        with db_cursor() as cur:
            cur.execute(f'SELECT * FROM trainer {where} ORDER BY full_name', params)
            rows = cur.fetchall()
        return [cls(row) for row in rows]

    # ----- שינויים ב-DB -----

    @staticmethod
    def create(data):
        """מאמן חדש מהטופס. מתחיל כפעיל (בלי תאריך הסרה)."""
        with db_cursor() as cur:
            cur.execute('INSERT INTO trainer (id_number, full_name, phone, birth_date) '
                        'VALUES (%s, %s, %s, %s)',
                        (data['id_number'], data['full_name'], data['phone'], data['birth_date']))

    def update(self, data):
        """עדכון פרטים. תעודת הזהות היא המפתח, ולכן לא משתנה."""
        with db_cursor() as cur:
            cur.execute('UPDATE trainer SET full_name = %s, phone = %s, birth_date = %s '
                        'WHERE id_number = %s',
                        (data['full_name'], data['phone'], data['birth_date'], self._id))

    def future_trainings(self):
        """האימונים שהמאמן משובץ אליהם ועוד לא התחילו (תאריך ושעה אחרי עכשיו)."""
        with db_cursor() as cur:
            cur.execute(
                'SELECT t.training_date, s.start_time, t.special_type_name '
                'FROM training t JOIN fixed_slot s ON s.slot_id = t.slot_id '
                'WHERE t.trainer_id = %s AND TIMESTAMP(t.training_date, s.start_time) > %s '
                'ORDER BY t.training_date, s.start_time',
                (self._id, clock.now()))
            return cur.fetchall()

    def remove(self):
        """הסרת מאמן מהיום. מחזירה רשימת שגיאות: ריקה = ההסרה בוצעה.

        אסור להסיר מאמן שמשובץ לאימון עתידי: קודם מחליפים לו מאמן באימונים האלה.
        """
        future = self.future_trainings()
        if future:
            first = future[0]
            return [f'אי אפשר להסיר את {self._full_name}: יש {len(future)} אימונים עתידיים בשיבוץ הזה, '
                    f'הראשון ב-{first["training_date"].strftime("%d.%m.%Y")}. '
                    'קודם צריך להחליף מאמן באימונים האלה.']
        with db_cursor() as cur:
            cur.execute('UPDATE trainer SET removal_date = %s WHERE id_number = %s',
                        (clock.today(), self._id))
        return []
