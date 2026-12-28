"""שעון מרכזי: מקור הזמן היחיד בפרויקט.

כל הקוד משתמש ב-now() ולא ב-datetime.now() או ב-NOW() של MySQL,
כדי שהזמן יהיה תמיד לפי שעון ישראל, גם כשהשרת בענן רץ ב-UTC.
"""
from datetime import datetime
from zoneinfo import ZoneInfo

import config


def now():
    """מחזירה את התאריך והשעה עכשיו בישראל, בלי אזור זמן (כמו DATETIME ב-MySQL).

    אם ב-.env מוגדר FAKE_NOW, מחזירה את הזמן הזה במקום. משמש לבדיקות בלבד.
    """
    if config.FAKE_NOW:
        return datetime.strptime(config.FAKE_NOW, '%Y-%m-%d %H:%M')
    return datetime.now(ZoneInfo(config.TIMEZONE)).replace(tzinfo=None)


def today():
    """מחזירה את התאריך של היום בישראל."""
    return now().date()
