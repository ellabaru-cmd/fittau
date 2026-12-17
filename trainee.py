"""דפי המתאמן (שלב C)."""
from flask import Blueprint

from auth import trainee_required

bp = Blueprint('trainee', __name__, url_prefix='/trainee')


@bp.route('/')
@trainee_required
def home():
    """דף הבית של המתאמן. TODO C1."""
    return 'דף הבית של המתאמן – בבנייה'
