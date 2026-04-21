from flask import Flask, render_template, jsonify
from main import scan_and_update, load_existing_data
import os

app = Flask(__name__)


@app.route('/')
def index():
    data = load_existing_data()
    return render_template('index.html', data=data)

@app.route('/scan')
def scan():
    updated = scan_and_update()
    return jsonify({"devices": updated})



if __name__ == '__main__':
    app.run(host="0.0.0.0", port=5050, debug=True)
