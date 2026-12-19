"""דפי המנהל (שלב D)."""
from flask import Blueprint, render_template

import clock
from auth import manager_required
from db import db_cursor

bp = Blueprint('manager', __name__, url_prefix='/manager')


def _dashboard_counts():
    """המונים של דף הבית של המנהל, נכון להיום."""
    today = clock.today()
    with db_cursor() as cur:
        # מתאמנים שנרשמו ועוד מחכים לאישור של מנהל
        cur.execute('SELECT COUNT(*) AS n FROM trainee WHERE is_approved = 0')
        pending = cur.fetchone()['n']

        # אימונים שמתקיימים היום
        cur.execute('SELECT COUNT(*) AS n FROM training WHERE training_date = %s', (today,))
        trainings_today = cur.fetchone()['n']

        # מאמנים פעילים: לא הוסרו, או שתאריך ההסרה שלהם עוד לא הגיע
        cur.execute('SELECT COUNT(*) AS n FROM trainer '
                    'WHERE removal_date IS NULL OR removal_date > %s', (today,))
        active_trainers = cur.fetchone()['n']

    return {
        'pending': pending,
        'trainings_today': trainings_today,
        'active_trainers': active_trainers,
    }


@bp.route('/')
@manager_required
def home():
    """דף הבית של המנהל (D1): מונים וקישורים לכל אזורי הניהול."""
    return render_template('manager/home.html',
                           counts=_dashboard_counts(),
                           today=clock.today())
