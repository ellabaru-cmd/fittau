"""שכבת הלוח (שלב D): סוגי אימונים מיוחדים. בהמשך גם לוח האימונים והשיבוץ."""
from datetime import datetime, time, timedelta
from decimal import Decimal, InvalidOperation

import clock
import config
from db import db_cursor
from services.registrations import ends_at


# הגבלות של סוג אימון מיוחד. אותם ערכים כמו ה-CHECK בסכמה,
# כדי שהמשתמש יקבל הודעה ברורה במקום שגיאה של MySQL
MIN_DIFFICULTY, MAX_DIFFICULTY = 1, 5
MIN_PARTICIPANTS, MAX_PARTICIPANTS = 1, 20


class SpecialType:
    """סוג של אימון מיוחד, למשל Reformer Pilates: דרגת קושי, מקסימום משתתפים ומחיר הרשמה."""

    def __init__(self, row):
        """בונה סוג אימון משורה של special_training_type."""
        self._name = row['type_name']
        self._difficulty = row['difficulty']
        self._max_participants = row['max_participants']
        self._price = row['registration_price']

    @property
    def name(self):
        """שם הסוג, המפתח של הטבלה."""
        return self._name

    @property
    def difficulty(self):
        """דרגת קושי, מספר שלם בין 1 ל-5."""
        return self._difficulty

    @property
    def max_participants(self):
        """מספר המשתתפים המירבי באימון מהסוג הזה, בין 1 ל-20."""
        return self._max_participants

    @property
    def price(self):
        """מחיר הרשמה בתשלום, אחרי שנגמרו ההרשמות החינמיות של החודש."""
        return self._price

    @classmethod
    def all(cls, text=''):
        """כל הסוגים לפי שם, או רק אלה שהשם שלהם מכיל את הטקסט."""
        with db_cursor() as cur:
            cur.execute('SELECT * FROM special_training_type WHERE type_name LIKE %s '
                        'ORDER BY type_name', (f'%{text}%',))
            return [cls(row) for row in cur.fetchall()]

    @classmethod
    def find(cls, name):
        """הסוג בשם הזה, או None."""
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
        """מוסיפה סוג חדש מהערכים שעברו את validate."""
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


# ---------------------------------------------------------------------
# D6: לוח שבועי ושיבוץ אימונים
# ---------------------------------------------------------------------
DAY_NAMES = ['ראשון', 'שני', 'שלישי', 'רביעי', 'חמישי', 'שישי', 'שבת']


class ScheduleError(Exception):
    """השיבוץ נחסם בגלל כלל עסקי. ההודעה מוצגת למנהל כמו שהיא."""


def week_start(day):
    """יום ראשון של השבוע (ראשון עד שבת) שבו נמצא day."""
    return day - timedelta(days=day.isoweekday() % 7)


def day_of_week(day):
    """מספר היום כמו בטבלה fixed_slot: 1 = ראשון, 7 = שבת."""
    return day.isoweekday() % 7 + 1


def _trainings(where, params):
    """האימונים שעונים על התנאי, לפי מועד: מאמן, דרגת קושי, רשומים פעילים ומקומות פנויים."""
    with db_cursor() as cur:
        cur.execute(
            'SELECT t.slot_id, t.training_date, t.special_type_name, tr.full_name AS trainer_name, '
            'fs.start_time, fs.training_kind, st.difficulty, '
            'COALESCE(st.max_participants, %s) AS capacity, COUNT(r.trainee_id) AS registered '
            'FROM training t JOIN trainer tr ON tr.id_number = t.trainer_id '
            'JOIN fixed_slot fs ON fs.slot_id = t.slot_id '
            'LEFT JOIN special_training_type st ON st.type_name = t.special_type_name '
            'LEFT JOIN registration r ON r.slot_id = t.slot_id '
            "AND r.training_date = t.training_date AND r.status = 'active' "
            f'WHERE {where} '
            'GROUP BY t.slot_id, t.training_date, t.special_type_name, tr.full_name, '
            'fs.start_time, fs.training_kind, st.difficulty, st.max_participants '
            'ORDER BY t.training_date, fs.start_time',
            [config.MAX_REGULAR_PARTICIPANTS, *params])
        rows = cur.fetchall()
    for row in rows:
        row['free'] = max(row['capacity'] - row['registered'], 0)
    return rows


def _schedule_row(slot, day, training):
    """שורה אחת בלוח של המנהל: מועד, שעות, והאימון שקיים בו או None."""
    starts_at = datetime.combine(day, time()) + slot['start_time']
    return {'slot': slot, 'starts_at': starts_at, 'ends_at': ends_at(starts_at),
            'is_past': starts_at <= clock.now(), 'training': training}


def week_view(start):
    """הלוח של שבוע אחד: לכל יום, כל המועדים הקבועים שלו, ולכל מועד האימון שקיים בו או None."""
    end = start + timedelta(days=6)
    with db_cursor() as cur:
        cur.execute('SELECT * FROM fixed_slot ORDER BY day_of_week, start_time')
        slots = cur.fetchall()
    trainings = {(row['slot_id'], row['training_date']): row
                 for row in _trainings('t.training_date BETWEEN %s AND %s', (start, end))}

    days = []
    for i in range(7):
        day = start + timedelta(days=i)
        rows = [_schedule_row(slot, day, trainings.get((slot['slot_id'], day)))
                for slot in slots if slot['day_of_week'] == day_of_week(day)]
        days.append({'date': day, 'day_name': DAY_NAMES[i], 'rows': rows})
    return days


def search_upcoming(text):
    """אימונים שעוד לא התחילו, שהסוג או המאמן שלהם מכילים את הטקסט, מקובצים לפי יום."""
    pattern = f'%{text}%'
    # לאימון רגיל אין סוג, ולכן מחפשים בשם שמוצג בלוח
    found = _trainings(
        "TIMESTAMP(t.training_date, fs.start_time) > %s AND "
        "(COALESCE(t.special_type_name, 'אימון רגיל') LIKE %s OR tr.full_name LIKE %s)",
        (clock.now(), pattern, pattern))
    days = []
    for training in found:
        day = training['training_date']
        if not days or days[-1]['date'] != day:
            days.append({'date': day, 'day_name': DAY_NAMES[day_of_week(day) - 1], 'rows': []})
        days[-1]['rows'].append(_schedule_row(training, day, training))
    return days


def free_slots(from_day, days_ahead=14, search_days=366):
    """מועדים בלי אימון, לטופס ההוספה: מהמועד הפנוי הראשון החל מ-from_day, ושבועיים קדימה.

    מחזירה רשימת ימים, ובכל יום שורות כמו בלוח. ריקה אם אין מועד פנוי ב-search_days הימים.
    """
    with db_cursor() as cur:
        cur.execute('SELECT * FROM fixed_slot ORDER BY day_of_week, start_time')
        slots = cur.fetchall()
        cur.execute('SELECT slot_id, training_date FROM training WHERE training_date >= %s',
                    (from_day,))
        taken = {(row['slot_id'], row['training_date']) for row in cur.fetchall()}

    days = []
    for i in range(search_days):
        day = from_day + timedelta(days=i)
        if days and day >= days[0]['date'] + timedelta(days=days_ahead):
            break
        rows = [_schedule_row(slot, day, None) for slot in slots
                if slot['day_of_week'] == day_of_week(day) and (slot['slot_id'], day) not in taken]
        rows = [row for row in rows if not row['is_past']]
        if rows:
            days.append({'date': day, 'day_name': DAY_NAMES[day_of_week(day) - 1], 'rows': rows})
    return days


def find_slot(slot_id):
    """מועד קבוע אחד מ-fixed_slot (יום, שעה וסוג אימון), או None."""
    with db_cursor() as cur:
        cur.execute('SELECT * FROM fixed_slot WHERE slot_id = %s', (slot_id,))
        return cur.fetchone()


def training_exists(slot_id, training_date):
    """האם כבר קיים אימון במועד הקבוע הזה בתאריך הזה."""
    with db_cursor() as cur:
        cur.execute('SELECT 1 FROM training WHERE slot_id = %s AND training_date = %s',
                    (slot_id, training_date))
        return cur.fetchone() is not None


def types_with_trainers(on_date):
    """סוגים מיוחדים שיש להם לפחות מאמן אחד פעיל ומוסמך בתאריך הזה (כלל מטבלת הכללים)."""
    with db_cursor() as cur:
        cur.execute(
            'SELECT DISTINCT c.type_name FROM trainer_certification c '
            'JOIN trainer tr ON tr.id_number = c.trainer_id '
            'WHERE tr.removal_date IS NULL OR tr.removal_date > %s '
            'ORDER BY c.type_name', (on_date,))
        return [row['type_name'] for row in cur.fetchall()]


def eligible_trainers(on_date, type_name=None):
    """מאמנים שאפשר לשבץ: פעילים בתאריך האימון, ובאימון מיוחד גם מוסמכים לסוג."""
    sql = ('SELECT tr.id_number, tr.full_name FROM trainer tr '
           'WHERE (tr.removal_date IS NULL OR tr.removal_date > %s) ')
    params = [on_date]
    if type_name:
        sql += ('AND EXISTS (SELECT 1 FROM trainer_certification c '
                'WHERE c.trainer_id = tr.id_number AND c.type_name = %s) ')
        params.append(type_name)
    with db_cursor() as cur:
        cur.execute(sql + 'ORDER BY tr.full_name', params)
        return cur.fetchall()


def create_training(slot_id, training_date, trainer_id, type_name, manager_id):
    """משבצת אימון חדש במועד קבוע ובתאריך מסוים. זורקת ScheduleError אם כלל נשבר."""
    slot = find_slot(slot_id)
    # כלל (הנחיות, "אימונים ולוח פעילות"): אימון נקבע במועד קבוע, ולכן התאריך חייב להיות באותו יום בשבוע.
    if slot is None or slot['day_of_week'] != day_of_week(training_date):
        raise ScheduleError('המועד שנבחר לא מתאים לתאריך.')
    if datetime.combine(training_date, time()) + slot['start_time'] <= clock.now():
        raise ScheduleError('אי אפשר לשבץ אימון במועד שכבר עבר.')
    # כלל (הנחיות, "אימונים ולוח פעילות"): בכל מועד קבוע יתקיים לכל היותר אימון אחד בכל תאריך.
    if training_exists(slot_id, training_date):
        raise ScheduleError('כבר קיים אימון במועד הזה.')

    if slot['training_kind'] == 'special':
        # כלל (הנחיות, "אימונים ולוח פעילות"): לא ניתן לקבוע אימון מיוחד מסוג שאין לו לפחות מאמן מוסמך אחד.
        if type_name not in types_with_trainers(training_date):
            raise ScheduleError('יש לבחור סוג אימון מיוחד שיש לו מאמן מוסמך.')
    else:
        type_name = None  # באימון רגיל אין סוג
    # כלל (הנחיות, "אימונים ולוח פעילות"): משבצים רק מאמן פעיל, ובאימון מיוחד רק מאמן מוסמך לסוג.
    if trainer_id not in {t['id_number'] for t in eligible_trainers(training_date, type_name)}:
        raise ScheduleError('המאמן שנבחר לא פעיל, או לא מוסמך לסוג האימון.')

    with db_cursor() as cur:
        cur.execute('INSERT INTO training (slot_id, training_date, trainer_id, assigned_by, '
                    'special_type_name) VALUES (%s, %s, %s, %s, %s)',
                    (slot_id, training_date, trainer_id, manager_id, type_name))


# ---------------------------------------------------------------------
# D7: החלפת מאמן או סוג
# ---------------------------------------------------------------------
def get_training(slot_id, training_date):
    """אימון אחד עם המועד שלו, המאמן ומספר הרשומים הפעילים. None אם אין כזה."""
    with db_cursor() as cur:
        cur.execute(
            'SELECT t.slot_id, t.training_date, t.trainer_id, t.special_type_name, '
            'fs.start_time, fs.day_of_week, fs.training_kind, tr.full_name AS trainer_name, '
            "(SELECT COUNT(*) FROM registration r WHERE r.slot_id = t.slot_id "
            "AND r.training_date = t.training_date AND r.status = 'active') AS registered "
            'FROM training t JOIN fixed_slot fs ON fs.slot_id = t.slot_id '
            'JOIN trainer tr ON tr.id_number = t.trainer_id '
            'WHERE t.slot_id = %s AND t.training_date = %s', (slot_id, training_date))
        row = cur.fetchone()
    if row:
        row['starts_at'] = datetime.combine(row['training_date'], time()) + row['start_time']
        row['is_past'] = row['starts_at'] <= clock.now()
    return row


def change_trainer(slot_id, training_date, trainer_id, manager_id):
    """מחליפה מאמן. שומרת את המנהל שהחליף ב-assigned_by, וההרשמות נשארות כמו שהן."""
    training = get_training(slot_id, training_date)
    if training is None or training['is_past']:
        raise ScheduleError('אי אפשר לשנות אימון שכבר התחיל או עבר.')
    allowed = eligible_trainers(training_date, training['special_type_name'])
    if trainer_id not in {t['id_number'] for t in allowed}:
        raise ScheduleError('המאמן שנבחר לא פעיל, או לא מוסמך לסוג האימון.')
    # כלל (הנחיות, "אימונים ולוח פעילות"): בהחלפת מאמן נשמר המנהל שהחליף, וההרשמות לא מתבטלות.
    with db_cursor() as cur:
        cur.execute('UPDATE training SET trainer_id = %s, assigned_by = %s '
                    'WHERE slot_id = %s AND training_date = %s',
                    (trainer_id, manager_id, slot_id, training_date))


def change_special_type(slot_id, training_date, type_name, trainer_id, manager_id):
    """מחליפה את הסוג של אימון מיוחד, יחד עם מאמן מוסמך לסוג החדש.

    מותר רק כשאין לאימון הרשמות פעילות, כי הנרשמים בחרו את הסוג הקודם.
    """
    training = get_training(slot_id, training_date)
    if training is None or training['is_past']:
        raise ScheduleError('אי אפשר לשנות אימון שכבר התחיל או עבר.')
    if training['training_kind'] != 'special':
        raise ScheduleError('רק לאימון מיוחד יש סוג.')
    # כלל (הנחיות, "אימונים ולוח פעילות"): שינוי סוג אימון מיוחד אפשרי רק כל עוד אין לו הרשמות פעילות.
    if training['registered'] > 0:
        raise ScheduleError(f'אי אפשר להחליף סוג: יש {training["registered"]} הרשמות פעילות לאימון.')
    if type_name not in types_with_trainers(training_date):
        raise ScheduleError('יש לבחור סוג אימון מיוחד שיש לו מאמן מוסמך.')
    if trainer_id not in {t['id_number'] for t in eligible_trainers(training_date, type_name)}:
        raise ScheduleError('המאמן שנבחר לא פעיל, או לא מוסמך לסוג החדש.')
    with db_cursor() as cur:
        cur.execute('UPDATE training SET special_type_name = %s, trainer_id = %s, assigned_by = %s '
                    'WHERE slot_id = %s AND training_date = %s',
                    (type_name, trainer_id, manager_id, slot_id, training_date))
