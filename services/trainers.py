"""שכבת המאמנים (D3, D4): מאמנים, הסרה והסמכות."""
import clock
from db import db_cursor


class Trainer:
    """מאמן בסטודיו. מאמן לא נמחק לעולם: בהסרה נשמר לו removal_date."""

    def __init__(self, row):
        """בונה מאמן משורה של הטבלה trainer."""
        self._id = row['id_number']
        self._full_name = row['full_name']
        self._phone = row['phone']
        self._birth_date = row['birth_date']
        self._removal_date = row['removal_date']

    @property
    def id(self):
        """תעודת הזהות, המפתח של הטבלה."""
        return self._id

    @property
    def full_name(self):
        """השם המלא."""
        return self._full_name

    @property
    def phone(self):
        """מספר הטלפון."""
        return self._phone

    @property
    def birth_date(self):
        """תאריך הלידה."""
        return self._birth_date

    @property
    def removal_date(self):
        """תאריך ההסרה מהסטודיו, או None למאמן שלא הוסר."""
        return self._removal_date

    @property
    def is_active(self):
        """פעיל = לא הוסר, או שתאריך ההסרה שלו עוד לא הגיע."""
        return self._removal_date is None or self._removal_date > clock.today()

    # ----- קריאה מה-DB -----

    @classmethod
    def find_by_id(cls, id_number):
        """המאמן עם תעודת הזהות הזו, או None."""
        with db_cursor() as cur:
            cur.execute('SELECT * FROM trainer WHERE id_number = %s', (id_number,))
            row = cur.fetchone()
        return cls(row) if row else None

    @classmethod
    def all(cls, status='active', text=''):
        """רשימת מאמנים לפי שם. status הוא 'active' (ברירת מחדל), 'removed' או 'all'.

        text: אם לא ריק, רק מאמנים שהשם, ת"ז או הטלפון שלהם מכילים אותו.
        """
        today = clock.today()
        if status == 'removed':
            where, params = 'WHERE (removal_date IS NOT NULL AND removal_date <= %s)', [today]
        elif status == 'all':
            where, params = 'WHERE TRUE', []
        else:
            where, params = 'WHERE (removal_date IS NULL OR removal_date > %s)', [today]
        if text:
            where += ' AND (full_name LIKE %s OR id_number LIKE %s OR phone LIKE %s)'
            pattern = f'%{text}%'
            params += [pattern, pattern, f'%{text.replace("-", "") or text}%']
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
        """הסרת מאמן מהיום. מחזירה את האימונים העתידיים שהוא עדיין משובץ אליהם.

        האימונים האלה לא מתבטלים, ומנהל יכול להחליף בהם מאמן דרך לוח האימונים.
        """
        # כלל (הנחיות, "אימונים ולוח פעילות"): ההסרה לא מוחקת את המאמן: פרטיו ואימוניו נשמרים לדוחות, עם תאריך ההסרה.
        with db_cursor() as cur:
            cur.execute('UPDATE trainer SET removal_date = %s WHERE id_number = %s',
                        (clock.today(), self._id))
        # כלל (הנחיות, "אימונים ולוח פעילות"): אימונים שהמאמן כבר משובץ אליהם יתקיימו כמתוכנן, אלא אם מנהל יחליף מאמן.
        return self.future_trainings()

    # ----- הסמכות (D4) -----

    @staticmethod
    def all_special_types():
        """כל סוגי האימונים המיוחדים, לפי שם. משמש לתיבות הסימון בדף ההסמכות."""
        with db_cursor() as cur:
            cur.execute('SELECT type_name FROM special_training_type ORDER BY type_name')
            return [row['type_name'] for row in cur.fetchall()]

    def certifications(self):
        """שמות הסוגים המיוחדים שהמאמן מוסמך להם, כ-set."""
        with db_cursor() as cur:
            cur.execute('SELECT type_name FROM trainer_certification WHERE trainer_id = %s',
                        (self._id,))
            return {row['type_name'] for row in cur.fetchall()}

    def _future_trainings_of_type(self, type_name):
        """האימונים העתידיים מסוג מסוים שהמאמן משובץ אליהם."""
        with db_cursor() as cur:
            cur.execute(
                'SELECT t.training_date, s.start_time '
                'FROM training t JOIN fixed_slot s ON s.slot_id = t.slot_id '
                'WHERE t.trainer_id = %s AND t.special_type_name = %s '
                'AND TIMESTAMP(t.training_date, s.start_time) > %s '
                'ORDER BY t.training_date, s.start_time',
                (self._id, type_name, clock.now()))
            return cur.fetchall()

    def update_certifications(self, wanted):
        """מעדכנת את ההסמכות לפי רשימת הסוגים שסומנו בטופס.

        מוסיפה כל סוג חדש, ומסירה כל סוג שהוריד את הסימון, חוץ מסוג שהמאמן
        משובץ אליו באימון עתידי. מחזירה רשימת שגיאות לסוגים שלא הוסרו.
        """
        current = self.certifications()
        wanted = set(wanted) & set(self.all_special_types())  # רק סוגים שקיימים באמת
        errors = []
        with db_cursor() as cur:
            for type_name in wanted - current:
                cur.execute('INSERT INTO trainer_certification (trainer_id, type_name) '
                            'VALUES (%s, %s)', (self._id, type_name))
            for type_name in current - wanted:
                # כלל (הנחיות, "אימונים ולוח פעילות"): אין להסיר הסמכה כל עוד המאמן משובץ לאימון מיוחד עתידי מאותו סוג.
                blocking = self._future_trainings_of_type(type_name)
                if blocking:
                    dates = ', '.join(f'{t["training_date"].strftime("%d.%m")} בשעה '
                                      f'{str(t["start_time"])[:-3]}' for t in blocking[:3])
                    more = f' ועוד {len(blocking) - 3}' if len(blocking) > 3 else ''
                    errors.append(f'ההסמכה ל"{type_name}" לא הוסרה: יש אימוני '
                                  f'"{type_name}" עתידיים בשיבוץ הזה: {dates}{more}.')
                    continue
                cur.execute('DELETE FROM trainer_certification '
                            'WHERE trainer_id = %s AND type_name = %s', (self._id, type_name))
        return errors
