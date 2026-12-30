"""דפי המתאמן (שלב C)."""
from functools import wraps

from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, url_for

import clock
import config
from auth import get_current_user, trainee_required
from services import registrations, subscriptions, timetable

bp = Blueprint('trainee', __name__, url_prefix='/trainee')


def active_subscription_required(view):
    """לוח האימונים ופעולות ההרשמה פתוחים רק למתאמן עם מנוי בתוקף והצהרה חתומה.

    בא אחרי @trainee_required, ולכן כאן כבר ידוע שהמשתמש מחובר כמתאמן.
    """

    @wraps(view)
    def wrapper(*args, **kwargs):
        status = subscriptions.subscription_status(get_current_user())
        if not status['active']:
            if status['purchase'] and not status['health_signed']:
                flash('כדי להירשם לאימונים צריך לחתום קודם על הצהרת הבריאות.', 'error')
                return redirect(url_for('trainee.health'))
            flash('לוח האימונים פתוח רק למנויים. אפשר לרכוש מנוי כאן.', 'error')
            return redirect(url_for('trainee.buy'))
        return view(*args, **kwargs)

    return wrapper


@bp.route('/')
@trainee_required
def home():
    """דף הבית של המתאמן: מצב מנוי, הצהרת בריאות, האימונים הקרובים ומיוחדים חינמיים."""
    user = get_current_user()
    free_used = registrations.free_specials_used(user.id)
    return render_template(
        'trainee/home.html',
        today=clock.today(),
        status=subscriptions.subscription_status(user),
        upcoming=registrations.upcoming_for(user.id),
        free_used=free_used,
        free_left=max(config.FREE_SPECIAL_PER_MONTH - free_used, 0),
        free_total=config.FREE_SPECIAL_PER_MONTH,
    )


@bp.route('/health', methods=['GET', 'POST'])
@trainee_required
def health():
    """הצהרת בריאות: חתימה חד-פעמית. אחרי החתימה אין אפשרות לבטל."""
    user = get_current_user()
    if user.health_signed:
        flash('כבר חתמת על הצהרת הבריאות.', 'success')
        return redirect(url_for('trainee.home'))

    if request.method == 'POST':
        # תיבת סימון שלא סומנה לא נשלחת בטופס בכלל
        if request.form.get('agree') != 'yes':
            flash('כדי לחתום צריך לסמן את תיבת האישור.', 'error')
            return render_template('trainee/health.html')
        user.sign_health_declaration()
        flash('הצהרת הבריאות נחתמה. תודה!', 'success')
        return redirect(url_for('trainee.home'))

    return render_template('trainee/health.html')


@bp.route('/buy', methods=['GET', 'POST'])
@trainee_required
def buy():
    """רכישת מנוי בשני שלבים: בחירת תוכנית, ואז מסך אישור עם תאריכים וסכום."""
    user = get_current_user()

    if request.method == 'GET':
        return render_template('trainee/buy.html', plans=subscriptions.plans(),
                               start=subscriptions.next_start_date(user.id))

    plan_name = request.form.get('plan_name', '')
    q = subscriptions.quote(user.id, plan_name)
    if q is None:
        flash('יש לבחור תוכנית מנוי.', 'error')
        return redirect(url_for('trainee.buy'))

    # שלב 1: הצגת מסך האישור. שום דבר עוד לא נשמר.
    if request.form.get('confirm') != 'yes':
        return render_template('trainee/buy_confirm.html', q=q)

    # שלב 2: אישור. הסכום והתאריכים מחושבים מחדש בשרת, ולא נלקחים מהטופס.
    try:
        done = subscriptions.purchase(user, plan_name)
    except ValueError as e:
        flash(str(e), 'error')
        return redirect(url_for('trainee.home'))
    flash(f'רכשת מנוי {done["plan_name"]} '
          f'מ-{done["start_date"].strftime("%d.%m.%Y")} '
          f'עד {done["last_day"].strftime("%d.%m.%Y")}.', 'success')
    return redirect(url_for('trainee.home'))


@bp.route('/schedule')
@trainee_required
@active_subscription_required
def schedule():
    """לוח האימונים לשבועיים הקרובים, עם סינון לפי סוג (?kind=regular או special)."""
    kind = request.args.get('kind', '')
    if kind not in timetable.KINDS:
        kind = ''
    days = timetable.trainee_view(get_current_user().id, kind)
    # ?day= מגיע אחרי הרשמה: היום שלידו מוצגת ההודעה. יום שלא מופיע בלוח = הודעה בראש הדף.
    focus_day = next((d['date'] for d in days
                      if d['date'].isoformat() == request.args.get('day')), None)
    return render_template('trainee/schedule.html', days=days, focus_day=focus_day,
                           kind=kind, kinds=timetable.KINDS,
                           window_days=config.WINDOW_DAYS)


@bp.route('/register', methods=['POST'])
@trainee_required
@active_subscription_required
def register():
    """הרשמה לאימון מהלוח. הבדיקות עצמן נמצאות ב-registrations.register."""
    kind = request.form.get('kind') or None
    try:
        slot_id = int(request.form.get('slot_id', ''))
        training_date = date.fromisoformat(request.form.get('training_date', ''))
    except ValueError:
        flash('האימון לא נמצא.', 'error')
        return redirect(url_for('trainee.schedule', kind=kind))
    # חוזרים ליום של האימון בלוח, ולא לתחילת הדף
    day = training_date.isoformat()
    back = url_for('trainee.schedule', kind=kind, day=day, _anchor=f'day-{day}')

    # confirm=1 מגיע רק ממסך האישור של C6. המחיר נלקח מה-DB בתוך הטרנזקציה, לא מהטופס.
    confirm_paid = request.form.get('confirm') == '1'
    try:
        t = registrations.register(get_current_user(), slot_id, training_date, confirm_paid)
    except registrations.PaymentRequired as p:
        # שום דבר עוד לא נשמר: מציגים מסך אישור עם המחיר
        return render_template('trainee/confirm_pay.html', t=p.training,
                               kind=request.form.get('kind', ''),
                               free_total=config.FREE_SPECIAL_PER_MONTH)
    except registrations.BusinessRuleError as e:
        flash(str(e), 'error')
        return redirect(back)

    name = t['special_type_name'] or 'אימון רגיל'
    paid = f' שולמו ₪{t["amount_paid"]:.0f}.' if t['is_paid'] else ''
    flash(f'ההרשמה נקלטה: {name}, {t["starts_at"].strftime("%d.%m.%Y בשעה %H:%M")}.{paid}', 'success')
    return redirect(back)


@bp.route('/my')
@trainee_required
def my_trainings():
    """האימונים שלי: עתידיים (עם כפתור ביטול) ואימונים שעברו, כולל מבוטלים.

    פתוח גם בלי מנוי בתוקף, כדי שאפשר יהיה לראות היסטוריה ולבטל הרשמה קיימת.
    """
    future, past = registrations.history_for(get_current_user().id)
    return render_template('trainee/my.html', future=future, past=past)


@bp.route('/cancel', methods=['POST'])
@trainee_required
def cancel():
    """ביטול הרשמה. אחרי ביטול לא ניתן להירשם שוב לאותו אימון."""
    try:
        slot_id = int(request.form.get('slot_id', ''))
        training_date = date.fromisoformat(request.form.get('training_date', ''))
        reg = registrations.cancel(get_current_user().id, slot_id, training_date)
    except ValueError:
        flash('ההרשמה לא נמצאה.', 'error')
        return redirect(url_for('trainee.my_trainings'))
    except registrations.BusinessRuleError as e:
        flash(str(e), 'error')
        return redirect(url_for('trainee.my_trainings'))

    msg = 'ההרשמה בוטלה. לא ניתן להירשם שוב לאימון הזה.'
    if reg['is_paid']:
        msg += f' התשלום (₪{reg["amount_paid"]:.0f}) לא מוחזר.'
    flash(msg, 'success')
    return redirect(url_for('trainee.my_trainings'))
