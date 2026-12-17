"""דפי הדוחות של המנהל (שלב E). Blueprint נפרד מ-manager.py, כדי שלא נערוך את אותו קובץ."""
from flask import Blueprint

from auth import manager_required

bp = Blueprint('reports', __name__, url_prefix='/manager/reports')


@bp.route('/')
@manager_required
def index():
    """רשימת הדוחות. TODO E3."""
    return 'דוחות – בבנייה'
