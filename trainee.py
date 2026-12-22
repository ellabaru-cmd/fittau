"""דפי המתאמן (שלב C)."""
from flask import Blueprint, flash, redirect, render_template, request, url_for

import clock
import config
from auth import get_current_user, trainee_required
from services import registrations, subscriptions

bp = Blueprint('trainee', __name__, url_prefix='/trainee')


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
