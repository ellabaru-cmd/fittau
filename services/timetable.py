"""לוח האימונים של המתאמן (C4): שבועיים קדימה, עם תפוסה ומצב ההרשמה שלו."""
from datetime import timedelta

import clock
import config
from db import db_cursor
from services.registrations import DAY_NAMES, ends_at

KINDS = {'regular': 'רגיל', 'special': 'מיוחד'}


def window_end(now=None):
    """הרגע האחרון שבו אימון עוד נחשב בחלון ההרשמה (14 יום מעכשיו)."""
    return (now or clock.now()) + timedelta(days=config.WINDOW_DAYS)


def trainee_view(trainee_id, kind=None):
    """האימונים שמתחילים מעכשיו ועד 14 יום קדימה, מקובצים לפי יום.

    לכל אימון: קיבולת, מספר הרשומים הפעילים, מקומות פנויים
    והמצב של המתאמן: 'active' (רשומה), 'cancelled' (ביטלה) או None.
    kind: 'regular' או 'special' לסינון. כל ערך אחר = בלי סינון.
    """
    # כלל (הנחיות, "אימונים ולוח פעילות"): למתאמן מוצגים רק אימונים שנקבעו ונמצאים בחלון ההרשמה.
    now = clock.now()
    params = [config.MAX_REGULAR_PARTICIPANTS, trainee_id, now, window_end(now)]
    kind_filter = ''
    if kind in KINDS:
        kind_filter = 'AND FS.training_kind = %s'
        params.append(kind)

    with db_cursor() as cur:
        cur.execute(f"""
            SELECT T.slot_id, T.training_date,
                   TIMESTAMP(T.training_date, FS.start_time) AS starts_at,
                   FS.day_of_week, FS.training_kind,
                   T.special_type_name, ST.difficulty, ST.registration_price AS price,
                   TR.full_name AS trainer_name,
                   COALESCE(ST.max_participants, %s) AS capacity,
                   COUNT(R.trainee_id) AS registered,
                   ME.status AS my_status
            FROM training AS T
            JOIN fixed_slot AS FS ON FS.slot_id = T.slot_id
            JOIN trainer AS TR ON TR.id_number = T.trainer_id
            LEFT JOIN special_training_type AS ST ON ST.type_name = T.special_type_name
            LEFT JOIN registration AS R
                 ON R.slot_id = T.slot_id AND R.training_date = T.training_date
                AND R.status = 'active'
            LEFT JOIN registration AS ME
                 ON ME.slot_id = T.slot_id AND ME.training_date = T.training_date
                AND ME.trainee_id = %s
            WHERE TIMESTAMP(T.training_date, FS.start_time) > %s
              AND TIMESTAMP(T.training_date, FS.start_time) <= %s
              {kind_filter}
            GROUP BY T.slot_id, T.training_date, FS.start_time, FS.day_of_week,
                     FS.training_kind, T.special_type_name, ST.difficulty,
                     ST.registration_price, ST.max_participants, TR.full_name, ME.status
            ORDER BY starts_at
        """, params)
        rows = cur.fetchall()

    # קיבוץ לפי יום ב-Python: רשימה של ימים, ובכל יום רשימת האימונים שלו
    days = []
    for row in rows:
        row['free'] = max(row['capacity'] - row['registered'], 0)
        row['day_name'] = DAY_NAMES[row['day_of_week'] - 1]
        row['ends_at'] = ends_at(row['starts_at'])
        if not days or days[-1]['date'] != row['training_date']:
            days.append({'date': row['training_date'], 'day_name': row['day_name'],
                         'trainings': []})
        days[-1]['trainings'].append(row)
    return days
