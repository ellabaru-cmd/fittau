"""שכבת הלוח (שלב D): סוגי אימונים מיוחדים. בהמשך גם לוח האימונים והשיבוץ."""
from decimal import Decimal, InvalidOperation

from db import db_cursor

# הגבלות של סוג אימון מיוחד. אותם ערכים כמו ה-CHECK בסכמה,
# כדי שהמשתמש יקבל הודעה ברורה במקום שגיאה של MySQL
MIN_DIFFICULTY, MAX_DIFFICULTY = 1, 5
MIN_PARTICIPANTS, MAX_PARTICIPANTS = 1, 20


class SpecialType:
    """סוג של אימון מיוחד, למשל TRX: דרגת קושי, מקסימום משתתפים ומחיר הרשמה."""

    def __init__(self, row):
        self._name = row['type_name']
        self._difficulty = row['difficulty']
        self._max_participants = row['max_participants']
        self._price = row['registration_price']

    @property
    def name(self):
        return self._name

    @property
    def difficulty(self):
        return self._difficulty

    @property
    def max_participants(self):
        return self._max_participants

    @property
    def price(self):
        return self._price

    @classmethod
    def all(cls):
        with db_cursor() as cur:
            cur.execute('SELECT * FROM special_training_type ORDER BY type_name')
            return [cls(row) for row in cur.fetchall()]

    @classmethod
    def find(cls, name):
        with db_cursor() as cur:
            cur.execute('SELECT * FROM special_training_type WHERE type_name = %s', (name,))
            row = cur.fetchone()
        return cls(row) if row else None

    @staticmethod
    def validate(form, is_new):
        """בודקת את הטופס לפני INSERT או UPDATE. מחזירה (שגיאות, ערכים נקיים)."""
        errors = []
        name = form.get('type_name', '').strip()
        if is_new:
            if not name:
                errors.append('יש לתת שם לסוג האימון.')
            elif len(name) > 50:
                errors.append('שם הסוג יכול להכיל עד 50 תווים.')
            elif SpecialType.find(name):
                errors.append(f'כבר קיים סוג אימון בשם "{name}".')

        try:
            difficulty = int(form.get('difficulty', ''))
            if not MIN_DIFFICULTY <= difficulty <= MAX_DIFFICULTY:
                raise ValueError
        except ValueError:
            difficulty = None
            errors.append(f'דרגת הקושי צריכה להיות מספר שלם בין {MIN_DIFFICULTY} ל-{MAX_DIFFICULTY}.')

        try:
            max_participants = int(form.get('max_participants', ''))
            if not MIN_PARTICIPANTS <= max_participants <= MAX_PARTICIPANTS:
                raise ValueError
        except ValueError:
            max_participants = None
            errors.append(f'מקסימום המשתתפים צריך להיות מספר שלם בין {MIN_PARTICIPANTS} ל-{MAX_PARTICIPANTS}.')

        try:
            price = Decimal(form.get('registration_price', ''))
            if price < 0 or price >= 1000000:
                raise InvalidOperation
        except InvalidOperation:
            price = None
            errors.append('המחיר צריך להיות מספר, 0 ומעלה.')

        values = {'type_name': name, 'difficulty': difficulty,
                  'max_participants': max_participants, 'registration_price': price}
        return errors, values

    @staticmethod
    def create(values):
        with db_cursor() as cur:
            cur.execute('INSERT INTO special_training_type '
                        '(type_name, difficulty, max_participants, registration_price) '
                        'VALUES (%s, %s, %s, %s)',
                        (values['type_name'], values['difficulty'],
                         values['max_participants'], values['registration_price']))

    def update(self, values):
        """עדכון קושי, מקסימום ומחיר. השם הוא המפתח, ולכן לא משתנה.

        שינוי מחיר לא משנה הרשמות קודמות, כי בכל הרשמה נשמר amount_paid.
        """
        with db_cursor() as cur:
            cur.execute('UPDATE special_training_type '
                        'SET difficulty = %s, max_participants = %s, registration_price = %s '
                        'WHERE type_name = %s',
                        (values['difficulty'], values['max_participants'],
                         values['registration_price'], self._name))
