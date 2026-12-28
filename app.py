from flask import Flask, render_template

import auth
import config
import db
import manager
import manager_reports
import trainee
from services import home

app = Flask(__name__)
app.secret_key = config.SECRET_KEY
app.teardown_appcontext(db.close_db)

# כל ה-Blueprints רשומים כאן מראש, כדי שאף אחת לא תצטרך לערוך את הקובץ הזה
app.register_blueprint(auth.bp)
app.register_blueprint(trainee.bp)
app.register_blueprint(manager.bp)
app.register_blueprint(manager_reports.bp)


@app.context_processor
def inject_current_user():
    """current_user זמין בכל התבניות. None כשאין משתמש מחובר."""
    return {'current_user': auth.get_current_user()}


@app.route('/')
def index():
    """דף הבית של FITTAU."""
    return render_template('index.html', **home.page_data())


if __name__ == '__main__':
    app.run(debug=True)
