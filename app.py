from flask import Flask, render_template

import config
import clock
app = Flask(__name__)
app.secret_key = config.SECRET_KEY

@app.route('/')
def index():
    """דף הבית של FITTAU."""
    return render_template('index.html', now=clock.now())

if __name__ == '__main__':
    app.run(debug=True)