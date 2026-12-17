"""דפי המנהל (שלב D)."""
from flask import Blueprint

from auth import manager_required

bp = Blueprint('manager', __name__, url_prefix='/manager')


@bp.route('/')
@manager_required
def home():
    """דף הבית של המנהל. TODO D1."""
    return 'דף הבית של המנהל – בבנייה'
