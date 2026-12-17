"""הרשמה, התחברות והגנה על דפים (שלב B).

שלד משותף: השמות כאן קבועים וכל הקבצים משתמשים בהם.
את התוכן האמיתי ממלאים במשימות B2–B5, בלי לשנות את השמות.
"""
from functools import wraps

from flask import Blueprint

bp = Blueprint('auth', __name__, url_prefix='/auth')


def get_current_user():
    """מחזירה את המשתמש המחובר (Trainee או Manager), או None אם אין.

    TODO B3/B5: לקרוא את המשתמש מה-session. כרגע תמיד None.
    """
    return None


def trainee_required(view):
    """דקורטור לדפי מתאמן: רק מתאמן מחובר נכנס.

    TODO B4: להפנות להתחברות או להחזיר 403. כרגע לא חוסם כלום.
    """
    @wraps(view)
    def wrapper(*args, **kwargs):
        return view(*args, **kwargs)
    return wrapper


def manager_required(view):
    """דקורטור לדפי מנהל: רק מנהל מחובר נכנס.

    TODO B4: להפנות להתחברות או להחזיר 403. כרגע לא חוסם כלום.
    """
    @wraps(view)
    def wrapper(*args, **kwargs):
        return view(*args, **kwargs)
    return wrapper
