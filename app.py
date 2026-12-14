from flask import Flask, render_template

import config
import db

app = Flask(__name__)
app.secret_key = config.SECRET_KEY
app.teardown_appcontext(db.close_db)

@app.route('/')
def index():
    """דף הבית של FITTAU."""
    return render_template('index.html')


if __name__ == '__main__':
    app.run(debug=True)

