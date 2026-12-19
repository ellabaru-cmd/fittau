"""דפי הדוחות של המנהל (שלב E). Blueprint נפרד מ-manager.py, כדי שלא נערוך את אותו קובץ."""
from datetime import datetime, time

from flask import Blueprint, abort, render_template, request

import clock
from auth import manager_required
from services.reports import REPORTS

bp = Blueprint('reports', __name__, url_prefix='/manager/reports')

DAY_NAMES = ['ראשון', 'שני', 'שלישי', 'רביעי', 'חמישי', 'שישי', 'שבת']
KIND_NAMES = {'regular': 'רגיל', 'special': 'מיוחד'}


def _as_of():
    """Return the report moment: now, or the end of the date chosen in the form."""
    now = clock.now()
    chosen = request.args.get('as_of', '')
    try:
        day = datetime.strptime(chosen, '%Y-%m-%d').date()
    except ValueError:
        return now
    if day >= now.date():
        return now
    return datetime.combine(day, time(23, 59, 59))


def format_value(value, fmt):
    """Turn a raw database value into readable Hebrew text for the report table."""
    if value is None:
        return '0' if fmt in ('int', 'number', 'decimal', 'money') else '–'
    if fmt == 'day':
        return DAY_NAMES[value - 1]
    if fmt == 'time':
        minutes = int(value.total_seconds()) // 60
        return f'{minutes // 60:02d}:{minutes % 60:02d}'
    if fmt == 'kind':
        return KIND_NAMES.get(value, value)
    if fmt == 'date':
        return value.strftime('%d.%m.%Y')
    if fmt == 'month':
        year, month = value.split('-')
        return f'{month}/{year}'
    if fmt == 'int':
        return f'{int(value):,}'
    if fmt == 'money':
        return f'₪{float(value):,.0f}'
    if fmt == 'decimal':
        return f'{float(value):,.1f}'
    if fmt == 'number':
        number = float(value)
        return f'{number:,.0f}' if number == int(number) else f'{number:,.1f}'
    return str(value)


@bp.route('/')
@manager_required
def index():
    """רשימת כל הדוחות, עם הסבר קצר על כל אחד."""
    return render_template('manager/reports.html', reports=REPORTS)


@bp.route('/<key>')
@manager_required
def show(key):
    """דוח אחד כטבלה, נכון לתאריך שנבחר."""
    report = REPORTS.get(key)
    if report is None:
        abort(404)
    as_of = _as_of()
    raw_rows = report['function'](as_of)
    rows = [[format_value(row[field], fmt) for field, label, fmt in report['columns']]
            for row in raw_rows]
    headers = [label for field, label, fmt in report['columns']]
    return render_template('manager/report.html', key=key, report=report,
                           headers=headers, rows=rows, as_of=as_of)
