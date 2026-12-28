"""הנתונים של דף הבית (F4): סוגי האימונים, המנויים, שעות הפעילות ומספרים על הסטודיו.

הכל נקרא מה-DB, כך שכשהמנהלת משנה מחיר או מוסיפה סוג אימון, דף הבית מתעדכן לבד.
"""
import os
from datetime import datetime, timedelta

from flask import current_app, url_for

import clock
import config
from db import db_cursor
from services.subscriptions import plans

DAY_NAMES = ['ראשון', 'שני', 'שלישי', 'רביעי', 'חמישי', 'שישי', 'שבת']

# תיאור קצר לכל סוג אימון. סוג חדש שהמנהלת מוסיפה מקבל את התיאור הכללי.
DESCRIPTIONS = {
    'Reformer Pilates': 'עבודה על מכשיר הרפורמר: חיזוק עמוק של מרכז הגוף, יציבה וגמישות.',
    'Mat Pilates': 'פילאטיס על מזרן עם משקל הגוף. שליטה, נשימה וחיזוק שקט אבל מורגש.',
    'Barre': 'שילוב של בלט, פילאטיס ויוגה ליד המוט. תנועות קטנות, שריפה גדולה.',
    'Power Gym': 'אימון כוח עם משקולות חופשיות, מוטות וקטלבלים. להתחזק באמת.',
    'Vinyasa Yoga': 'זרימה של תנוחות בקצב הנשימה. מאריך, מרכך ומרגיע.',
    'Sculpt': 'עיצוב הגוף עם משקולות קלות וחזרות רבות, בקצב שמחזיק את הדופק גבוה.',
    'Spinning': 'אופניים בקבוצה, מוזיקה חזקה ואינטרוולים. אנרגיה של מסיבה.',
    'Mobility': 'טווחי תנועה, מפרקים בריאים ושחרור. הבסיס לכל אימון אחר.',
    'Handstand': 'עמידת ידיים צעד אחר צעד: כוח בכתפיים, איזון וביטחון.',
}
DEFAULT_DESCRIPTION = 'אימון מיוחד בקבוצה קטנה, עם מאמן מוסמך.'

# תמונה לכל סוג אימון, מתוך static/img/photos. סוג בלי תמונה מקבל רקע סגול-שחור.
IMAGES = {
    'Reformer Pilates': 'reformer.jpg',
    'Mat Pilates': 'mat-pilates.jpg',
    'Barre': 'barre.jpg',
    'Power Gym': 'power-gym.jpg',
    'Vinyasa Yoga': 'yoga.jpg',
    'Sculpt': 'sculpt.jpg',
    'Spinning': 'spinning.jpg',
    'Mobility': 'mobility.jpg',
    'Handstand': 'handstand.jpg',
}


def photo(filename):
    """הכתובת של תמונה מ-static/img/photos, או None אם הקובץ עוד לא נוסף."""
    if not filename:
        return None
    path = os.path.join(str(current_app.static_folder), 'img', 'photos', filename)
    if not os.path.exists(path):
        return None
    return url_for('static', filename=f'img/photos/{filename}')


def special_types():
    """כל סוגי האימונים המיוחדים, מהקל לקשה, עם תיאור קצר."""
    with db_cursor() as cur:
        cur.execute('SELECT type_name, difficulty, max_participants, registration_price '
                    'FROM special_training_type ORDER BY difficulty, type_name')
        rows = cur.fetchall()
    for row in rows:
        row['description'] = DESCRIPTIONS.get(row['type_name'], DEFAULT_DESCRIPTION)
        row['image'] = photo(IMAGES.get(row['type_name']))
    return rows


def opening_hours():
    """לכל יום בשבוע: שעת האימון הראשון ושעת הסיום של האחרון, או None אם אין אימונים."""
    with db_cursor() as cur:
        cur.execute('SELECT day_of_week, MIN(start_time) AS first, MAX(start_time) AS last '
                    'FROM fixed_slot GROUP BY day_of_week')
        by_day = {row['day_of_week']: row for row in cur.fetchall()}
    hours = []
    midnight = datetime(2000, 1, 1)
    for number, name in enumerate(DAY_NAMES, start=1):
        row = by_day.get(number)
        if row is None:
            hours.append({'day': name, 'hours': None})
            continue
        opens = midnight + row['first']
        closes = midnight + row['last'] + timedelta(minutes=config.TRAINING_MINUTES)
        hours.append({'day': name, 'hours': f'{opens:%H:%M}–{closes:%H:%M}'})
    return hours


def studio_numbers():
    """מספרים לשורת הנתונים: אימונים בשבוע ומאמנים פעילים."""
    with db_cursor() as cur:
        cur.execute('SELECT COUNT(*) AS n FROM fixed_slot')
        per_week = cur.fetchone()['n']
        cur.execute('SELECT COUNT(*) AS n FROM trainer '
                    'WHERE removal_date IS NULL OR removal_date > %s', (clock.today(),))
        trainers = cur.fetchone()['n']
    return {'per_week': per_week, 'trainers': trainers}


def page_data():
    """כל מה שהתבנית index.html צריכה."""
    return {
        'types': special_types(),
        'plans': plans(),
        'hours': opening_hours(),
        'numbers': studio_numbers(),
        'weekly_limit': config.WEEKLY_REGULAR_LIMIT,
        'free_specials': config.FREE_SPECIAL_PER_MONTH,
        'window_days': config.WINDOW_DAYS,
        'hero_image': photo('hero.jpg'),
        'studio_image': photo('studio.jpg'),
    }
