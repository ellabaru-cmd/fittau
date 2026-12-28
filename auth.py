"""הרשמה, התחברות והגנה על דפים (שלב B).

שלד משותף: השמות כאן קבועים וכל הקבצים משתמשים בהם.
את התוכן האמיתי ממלאים במשימות B2–B5, בלי לשנות את השמות.
"""
import re
from functools import wraps

from flask import Blueprint, abort, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

import clock
from services.users import Manager, Trainee, User

bp = Blueprint('auth', __name__, url_prefix='/auth')

# מה ששמור ב-session['role'] -> איזו מחלקה טוענת את המשתמש
ROLE_CLASSES = {'trainee': Trainee, 'manager': Manager}

REGISTER_FIELDS = ['id_number', 'full_name', 'phone', 'birth_date', 'email',
                   'password', 'city', 'street', 'house_number']


def get_current_user():
    """מחזירה את המשתמש המחובר (Trainee או Manager), או None אם אין.

    הפרטים נשמרים ב-session בהתחברות (B3). כדי לא לפנות ל-DB כמה פעמים
    באותה בקשה, המשתמש נשמר ב-g עד סוף הבקשה.
    """
    if 'current_user' not in g:
        cls = ROLE_CLASSES.get(session.get('role'))
        g.current_user = cls.find_by_id(session.get('user_id')) if cls else None
    return g.current_user


# ---------------------------------------------------------------------
# B4: הגנה על דפים
# ---------------------------------------------------------------------
def login_required(role):
    """דקורטור עם פרמטר: רק משתמש מחובר בתפקיד role נכנס לדף.

    - לא מחובר בכלל: הפניה להתחברות.
    - מחובר בתפקיד אחר (למשל מתאמן בדף מנהל): שגיאה 403.
    """

    def decorator(view):
        @wraps(view)  # שומר את שם הפונקציה המקורית, ש-url_for צריך
        def wrapper(*args, **kwargs):
            user = get_current_user()
            if user is None:
                flash('יש להתחבר כדי להיכנס לדף הזה.', 'error')
                return redirect(url_for('auth.login'))
            if user.role != role:
                abort(403)
            return view(*args, **kwargs)

        return wrapper

    return decorator


# השמות שסוכמו בשלד המשותף. כל הקבצים משתמשים בהם.
trainee_required = login_required('trainee')
manager_required = login_required('manager')


# דפי שגיאה לכל האתר. app_errorhandler של Blueprint חל על כל האפליקציה,
# ולכן לא צריך לגעת ב-app.py.
@bp.app_errorhandler(403)
def forbidden(e):
    return render_template('errors/403.html'), 403


@bp.app_errorhandler(404)
def not_found(e):
    return render_template('errors/404.html'), 404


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


# ---------------------------------------------------------------------
# B3: התחברות והתנתקות
# ---------------------------------------------------------------------
@bp.route('/login', methods=['GET', 'POST'])
def login():
    """מנהל או מתאמן נכנסים עם דוא״ל וסיסמה."""
    user = get_current_user()
    if user:  # כבר מחובר: ישר לדף הבית שלו
        return redirect(user.home_url())

    if request.method == 'GET':
        return render_template('auth/login.html', email='')

    email = request.form.get('email', '').strip().lower()
    password = request.form.get('password', '')

    # מחפשים קודם בטבלת המנהלים ואחר כך בטבלת המתאמנים
    user = Manager.find_by_email(email) or Trainee.find_by_email(email)

    # הודעה אחת לשני המקרים, כדי לא לגלות אם הדוא״ל קיים במערכת
    if user is None or not check_password_hash(user.password_hash, password):
        flash('דוא״ל או סיסמה שגויים.', 'error')
        return render_template('auth/login.html', email=email)

    if user.role == 'trainee' and not user.is_approved:
        flash('ההרשמה שלך עדיין ממתינה לאישור של מנהל.', 'error')
        return render_template('auth/login.html', email=email)

    session.clear()  # מתחילים session נקי לכל התחברות
    session['user_id'] = user.id
    session['role'] = user.role
    flash(f'שלום {user.full_name}!', 'success')
    return redirect(user.home_url())


@bp.route('/logout')
def logout():
    session.clear()
    flash('התנתקת מהמערכת.', 'success')
    return redirect(url_for('auth.login'))
