"""דפי המנהל (שלב D)."""
import re
from datetime import datetime, time, timedelta

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

import clock
from auth import get_current_user, manager_required
from db import db_cursor
from services import plans as plans_service
from services import schedule as schedule_service
from services import trainees as trainees_service
from services.schedule import SpecialType
from services.subscriptions import plans as all_plans
from services.trainers import Trainer

bp = Blueprint('manager', __name__, url_prefix='/manager')


# ---------------------------------------------------------------------
# D1: דף הבית של המנהל
# ---------------------------------------------------------------------
def _dashboard_counts():
    """המונים של דף הבית של המנהל, נכון להיום."""
    today = clock.today()
    with db_cursor() as cur:
        # מתאמנים שנרשמו ועוד מחכים לאישור של מנהל
        cur.execute('SELECT COUNT(*) AS n FROM trainee WHERE is_approved = 0')
        pending_count = cur.fetchone()['n']
        # אימונים שמתקיימים היום
        cur.execute('SELECT COUNT(*) AS n FROM training WHERE training_date = %s', (today,))
        trainings_today = cur.fetchone()['n']

        # מאמנים פעילים: לא הוסרו, או שתאריך ההסרה שלהם עוד לא הגיע
        cur.execute('SELECT COUNT(*) AS n FROM trainer '
                    'WHERE removal_date IS NULL OR removal_date > %s', (today,))
        active_trainers = cur.fetchone()['n']

    return {
        'pending': pending_count,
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


# ---------------------------------------------------------------------
# D3: ניהול מאמנים
# ---------------------------------------------------------------------
TRAINER_FIELDS = ('id_number', 'full_name', 'phone', 'birth_date')


def _trainer_errors(form, is_new):
    """בודקת את טופס המאמן ומחזירה רשימת הודעות שגיאה. רשימה ריקה = הכל תקין."""
    if any(not form.get(field) for field in TRAINER_FIELDS):
        return ['יש למלא את כל השדות.']

    errors = []
    if not re.fullmatch(r'\d{9}', form['id_number']):
        errors.append('תעודת זהות צריכה לכלול 9 ספרות.')
    if not re.fullmatch(r'0\d{8,9}', form['phone'].replace('-', '')):
        errors.append('מספר הטלפון אינו תקין.')
    # תאריך מ-input מסוג date מגיע כמחרוזת YYYY-MM-DD, ולכן אפשר להשוות כמחרוזות
    if form['birth_date'] >= clock.today().isoformat():
        errors.append('תאריך הלידה אינו תקין.')
    if not errors and is_new and Trainer.find_by_id(form['id_number']):
        errors.append('כבר קיים מאמן עם תעודת הזהות הזו.')
    return errors


@bp.route('/trainers')
@manager_required
def trainers():
    """רשימת המאמנים, עם חיפוש (?q=) וסינון: פעילים (ברירת מחדל), הוסרו או כולם."""
    status = request.args.get('status', 'active')
    if status not in ('active', 'removed', 'all'):
        status = 'active'
    q = request.args.get('q', '').strip()
    return render_template('manager/trainers.html',
                           trainers=Trainer.all(status, q), status=status, q=q)


@bp.route('/trainers/new', methods=['GET', 'POST'])
@bp.route('/trainers/<trainer_id>/edit', methods=['GET', 'POST'])
@manager_required
def trainer_form(trainer_id=None):
    """טופס אחד להוספה ולעריכה: ריק כשאין trainer_id, ומלא כשיש."""
    trainer = None
    if trainer_id:
        trainer = Trainer.find_by_id(trainer_id)
        if trainer is None:
            abort(404)

    if request.method == 'GET':
        if trainer:
            form = {'id_number': trainer.id, 'full_name': trainer.full_name,
                    'phone': trainer.phone, 'birth_date': trainer.birth_date.isoformat()}
        else:
            form = {}
        return render_template('manager/trainer_form.html', form=form, trainer=trainer)

    form = {k: v.strip() for k, v in request.form.items()}
    if trainer:
        form['id_number'] = trainer.id  # בעריכה תעודת הזהות לא משתנה
    errors = _trainer_errors(form, is_new=trainer is None)
    if errors:
        for message in errors:
            flash(message, 'error')
        return render_template('manager/trainer_form.html', form=form, trainer=trainer)

    if trainer:
        trainer.update(form)
        flash(f'הפרטים של {form["full_name"]} עודכנו.', 'success')
    else:
        Trainer.create(form)
        flash(f'נוסף מאמן חדש: {form["full_name"]}.', 'success')
    return redirect(url_for('manager.trainers'))


@bp.route('/trainers/<trainer_id>/remove', methods=['POST'])
@manager_required
def remove_trainer(trainer_id):
    """הסרת מאמן מהיום. אימונים עתידיים שכבר שובצו לו מתקיימים כמתוכנן."""
    trainer = Trainer.find_by_id(trainer_id)
    if trainer is None:
        abort(404)
    future = trainer.remove()
    message = f'ההסרה בוצעה: {trainer.full_name} כבר לא ברשימת המאמנים הפעילים.'
    if future:
        message += (f' מספר האימונים העתידיים שכבר שובצו: {len(future)}. הם יתקיימו כמתוכנן, '
                    'ואפשר להחליף בהם מאמן בלוח האימונים.')
    flash(message, 'success')
    return redirect(url_for('manager.trainers'))


# ---------------------------------------------------------------------
# D4: הסמכות של מאמנים
# ---------------------------------------------------------------------
@bp.route('/trainers/<trainer_id>/certifications', methods=['GET', 'POST'])
@manager_required
def trainer_certs(trainer_id):
    """תיבת סימון לכל סוג אימון מיוחד. שמירה מוסיפה ומסירה הסמכות."""
    trainer = Trainer.find_by_id(trainer_id)
    if trainer is None:
        abort(404)

    if request.method == 'POST':
        # getlist מחזירה את כל התיבות שסומנו, כי לכולן אותו name
        errors = trainer.update_certifications(request.form.getlist('types'))
        for message in errors:
            flash(message, 'error')
        if not errors:
            flash(f'ההסמכות של {trainer.full_name} עודכנו.', 'success')
        return redirect(url_for('manager.trainer_certs', trainer_id=trainer.id))

    return render_template('manager/trainer_certs.html', trainer=trainer,
                           types=Trainer.all_special_types(),
                           certified=trainer.certifications())


# ---------------------------------------------------------------------
# D5: סוגי אימונים מיוחדים
# ---------------------------------------------------------------------
@bp.route('/types', methods=['GET', 'POST'])
@bp.route('/types/<type_name>/edit', methods=['GET', 'POST'])
@manager_required
def types(type_name=None):
    """טופס אחד בראש הדף (הוספה, או עריכה כשיש type_name), ומתחתיו טבלת הסוגים עם חיפוש."""
    q = request.args.get('q', '').strip()
    editing = None
    if type_name:
        editing = SpecialType.find(type_name)
        if editing is None:
            abort(404)

    if request.method == 'GET':
        if editing:
            form = {'type_name': editing.name, 'difficulty': editing.difficulty,
                    'max_participants': editing.max_participants,
                    'registration_price': editing.price}
        else:
            form = {}
        return render_template('manager/types.html', types=SpecialType.all(q), q=q,
                               form=form, editing=editing)

    errors, values = SpecialType.validate(request.form, is_new=editing is None)
    if errors:
        for message in errors:
            flash(message, 'error')
        return render_template('manager/types.html', types=SpecialType.all(q), q=q,
                               form=request.form, editing=editing)

    if editing:
        editing.update(values)
        flash(f'הסוג "{editing.name}" עודכן.', 'success')
    else:
        SpecialType.create(values)
        flash(f'נוסף סוג אימון חדש: "{values["type_name"]}".', 'success')
    return redirect(url_for('manager.types'))


# ---------------------------------------------------------------------
# D2: אישור מתאמנים
# ---------------------------------------------------------------------
@bp.route('/pending')
@manager_required
def pending():
    """רשימת המתאמנים שמחכים לאישור."""
    return render_template('manager/pending.html', trainees=trainees_service.pending())


@bp.route('/pending/<trainee_id>/approve', methods=['POST'])
@manager_required
def approve_trainee(trainee_id):
    """אישור מתאמן. מעכשיו הוא יכול להתחבר."""
    name = trainees_service.approve(trainee_id)
    if name:
        flash(f'האישור של {name} בוצע. מעכשיו אפשר להתחבר עם החשבון.', 'success')
    else:
        flash('המתאמן לא נמצא ברשימת הממתינים. ייתכן שכבר אושר.', 'error')
    return redirect(url_for('manager.pending'))


# ---------------------------------------------------------------------
# D6: לוח שבועי ושיבוץ אימונים
# ---------------------------------------------------------------------
def _parse_date(text, default=None):
    """תאריך מהכתובת בפורמט YYYY-MM-DD, או default אם הוא חסר או לא תקין."""
    try:
        return datetime.strptime(text or '', '%Y-%m-%d').date()
    except ValueError:
        return default


@bp.route('/schedule')
@manager_required
def schedule():
    """הלוח של שבוע אחד (?week=), או תוצאות חיפוש של אימונים קרובים (?q=).

    בראש הדף טופס להוספת אימון, עם המועדים הפנויים מהשבוע המוצג והלאה.
    """
    q = request.args.get('q', '').strip()
    start = schedule_service.week_start(_parse_date(request.args.get('week'), clock.today()))
    days = schedule_service.search_upcoming(q) if q else schedule_service.week_view(start)
    return render_template('manager/schedule.html', q=q, days=days, start=start,
                           free_days=schedule_service.free_slots(max(start, clock.today())),
                           prev_week=start - timedelta(days=7),
                           next_week=start + timedelta(days=7),
                           this_week=schedule_service.week_start(clock.today()))


@bp.route('/schedule/add')
@manager_required
def add_training():
    """הטופס שבראש הלוח: המועד שנבחר מגיע כ-"מזהה מועד|תאריך", וממשיכים לדף השיבוץ."""
    slot_id, _, day = request.args.get('slot', '').partition('|')
    if not slot_id or not _parse_date(day):
        flash('יש לבחור מועד לאימון.', 'error')
        return redirect(url_for('manager.schedule'))
    return redirect(url_for('manager.new_training', slot_id=slot_id, date=day))


@bp.route('/schedule/new', methods=['GET', 'POST'])
@manager_required
def new_training():
    """שיבוץ אימון במועד ריק. באימון מיוחד בוחרים קודם סוג, ואז מאמן מוסמך לו."""
    source = request.form if request.method == 'POST' else request.args
    slot = schedule_service.find_slot(source.get('slot_id', ''))
    training_date = _parse_date(source.get('date'))
    if slot is None or training_date is None:
        abort(404)
    type_name = source.get('type_name') or None
    back = url_for('manager.schedule', week=schedule_service.week_start(training_date).isoformat())

    if request.method == 'POST':
        try:
            schedule_service.create_training(slot['slot_id'], training_date,
                                             request.form.get('trainer_id', ''), type_name,
                                             get_current_user().id)
        except schedule_service.ScheduleError as e:
            flash(str(e), 'error')
        else:
            flash('האימון שובץ, והוא מופיע עכשיו בלוח של המתאמנים.', 'success')
            return redirect(back)

    is_special = slot['training_kind'] == 'special'
    return render_template(
        'manager/training_new.html', slot=slot, training_date=training_date,
        starts_at=datetime.combine(training_date, time()) + slot['start_time'],
        day_name=schedule_service.DAY_NAMES[slot['day_of_week'] - 1],
        is_special=is_special, type_name=type_name, back=back,
        types=schedule_service.types_with_trainers(training_date) if is_special else [],
        trainers=(schedule_service.eligible_trainers(training_date, type_name)
                  if not is_special or type_name else []))


# ---------------------------------------------------------------------
# D7: החלפת מאמן או סוג
# ---------------------------------------------------------------------
@bp.route('/schedule/<int:slot_id>/<training_date>/edit', methods=['GET', 'POST'])
@manager_required
def edit_training(slot_id, training_date):
    """החלפת מאמן, ובאימון מיוחד בלי רשומים גם החלפת סוג."""
    day = _parse_date(training_date)
    training = schedule_service.get_training(slot_id, day) if day else None
    if training is None:
        abort(404)
    back = url_for('manager.schedule', week=schedule_service.week_start(day).isoformat())
    if training['is_past']:
        flash('אי אפשר לשנות אימון שכבר התחיל או עבר.', 'error')
        return redirect(back)

    source = request.form if request.method == 'POST' else request.args
    type_name = source.get('type_name') or training['special_type_name']

    if request.method == 'POST':
        trainer_id = request.form.get('trainer_id', '')
        try:
            if type_name != training['special_type_name']:
                schedule_service.change_special_type(slot_id, day, type_name, trainer_id,
                                                     get_current_user().id)
            else:
                schedule_service.change_trainer(slot_id, day, trainer_id, get_current_user().id)
        except schedule_service.ScheduleError as e:
            flash(str(e), 'error')
        else:
            flash('האימון עודכן. ההרשמות אליו נשארו כמו שהיו.', 'success')
            return redirect(back)

    can_change_type = training['training_kind'] == 'special' and training['registered'] == 0
    return render_template(
        'manager/training_edit.html', training=training, back=back, type_name=type_name,
        day_name=schedule_service.DAY_NAMES[training['day_of_week'] - 1],
        can_change_type=can_change_type,
        types=schedule_service.types_with_trainers(day) if can_change_type else [],
        trainers=schedule_service.eligible_trainers(day, type_name))


# ---------------------------------------------------------------------
# D8: מחירי מנויים
# ---------------------------------------------------------------------
@bp.route('/plans', methods=['GET', 'POST'])
@manager_required
def plans():
    """טבלת תוכניות המנוי, עם שדה מחיר ושמירה לכל תוכנית."""
    if request.method == 'POST':
        plan_name = request.form.get('plan_name', '')
        price, error = plans_service.parse_price(request.form.get('price'))
        if error:
            flash(f'{plan_name}: {error}', 'error')
        elif not plans_service.update_price(plan_name, price):
            flash('התוכנית לא נמצאה.', 'error')
        else:
            flash(f'המחיר של "{plan_name}" עודכן ל-{price} ₪. '
                  'הוא יחול מהרכישה הבאה, ורכישות קודמות לא משתנות.', 'success')
            return redirect(url_for('manager.plans'))
    return render_template('manager/plans.html', plans=all_plans())


# ---------------------------------------------------------------------
# D9: צפייה במתאמנים
# ---------------------------------------------------------------------
@bp.route('/trainees')
@manager_required
def trainees():
    """טבלת מתאמנים עם חיפוש לפי שם, ת"ז, דוא"ל או טלפון (?q=)."""
    q = request.args.get('q', '').strip()
    return render_template('manager/trainees.html', q=q, trainees=trainees_service.search(q))


@bp.route('/trainees/<trainee_id>')
@manager_required
def trainee_detail(trainee_id):
    """דף מתאמן: פרטים, מנויים, הרשמות וביטולים."""
    trainee = trainees_service.find(trainee_id)
    if trainee is None:
        abort(404)
    regs = trainees_service.registrations(trainee_id)
    return render_template(
        'manager/trainee.html', trainee=trainee,
        purchases=trainees_service.purchases(trainee_id),
        active=[r for r in regs if r['status'] == 'active'],
        cancelled=[r for r in regs if r['status'] == 'cancelled'])
