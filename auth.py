"""הרשמה, התחברות והגנה על דפים (שלב B).

שלד משותף: השמות כאן קבועים וכל הקבצים משתמשים בהם.
את התוכן האמיתי ממלאים במשימות B2–B5, בלי לשנות את השמות.
"""
import re
from functools import wraps

from flask import Blueprint, flash, redirect, render_template, request, url_for
from werkzeug.security import generate_password_hash

import clock
from services.users import Trainee, User

bp = Blueprint('auth', __name__, url_prefix='/auth')

REGISTER_FIELDS = ['id_number', 'full_name', 'phone', 'birth_date', 'email',
                   'password', 'city', 'street', 'house_number']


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


# ---------------------------------------------------------------------
# B2: הרשמת מתאמן
# ---------------------------------------------------------------------
def _register_errors(form):
    """בודקת את טופס ההרשמה ומחזירה רשימת הודעות שגיאה. רשימה ריקה = הכל תקין."""
    if any(not form.get(field) for field in REGISTER_FIELDS):
        return ['יש למלא את כל השדות.']

    errors = []
    if not re.fullmatch(r'\d{9}', form['id_number']):
        errors.append('תעודת זהות צריכה לכלול 9 ספרות.')
    if not re.fullmatch(r'0\d{8,9}', form['phone'].replace('-', '')):
        errors.append('מספר הטלפון אינו תקין.')
    if not User.valid_email(form['email']):
        errors.append('כתובת הדוא״ל אינה תקינה.')
    if len(form['password']) < 6:
        errors.append('הסיסמה צריכה לכלול לפחות 6 תווים.')
    # תאריך מ-input מסוג date מגיע כמחרוזת YYYY-MM-DD, ולכן אפשר להשוות כמחרוזות
    if form['birth_date'] >= clock.today().isoformat():
        errors.append('תאריך הלידה אינו תקין.')

    # בדיקות מול בסיס הנתונים רק אם הפורמט תקין
    if not errors:
        if User.email_taken(form['email']):
            errors.append('כתובת הדוא״ל כבר רשומה במערכת.')
        if Trainee.find_by_id(form['id_number']):
            errors.append('תעודת הזהות כבר רשומה במערכת.')
    return errors


@bp.route('/register', methods=['GET', 'POST'])
def register():
    """מתאמן חדש נרשם בעצמו, ומחכה לאישור של מנהל."""
    if request.method == 'GET':
        return render_template('auth/register.html', form={})

    # מנקים רווחים מכל השדות חוץ מהסיסמה
    form = {k: (v if k == 'password' else v.strip()) for k, v in request.form.items()}
    form['email'] = form.get('email', '').lower()

    errors = _register_errors(form)
    if errors:
        for message in errors:
            flash(message, 'error')
        # מחזירים את הטופס עם מה שכבר הוקלד, כדי שלא יצטרכו להקליד הכל מחדש
        return render_template('auth/register.html', form=form)

    Trainee.create(form, generate_password_hash(form['password']), clock.today())
    flash('ההרשמה התקבלה! אפשר יהיה להתחבר אחרי שמנהל יאשר אותך.', 'success')
    return redirect(url_for('auth.login'))


@bp.route('/login')
def login():
    """TODO B3: טופס התחברות. כרגע רק מציג את ההודעות, כדי שההפניה מההרשמה תעבוד."""
    return render_template('auth/login.html')
