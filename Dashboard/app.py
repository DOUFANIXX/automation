from flask import Flask, render_template, redirect

app = Flask(__name__)

# Replace with your actual server IP
SERVER_IP = "192.168.30.100"

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/cambium')
def cambium():
    return redirect(f"http://{SERVER_IP}:5000/")

@app.route('/ubiquiti')
def ubiquiti():
    return redirect(f"http://{SERVER_IP}:5050/")

@app.route('/Ultra switch')
def Ultra_switch():
    return redirect(f"http://{SERVER_IP}:3000/")

@app.route('/Des&Enable')
def Des_Enable():
    return redirect(f"http://{SERVER_IP}:7000/")

@app.route('/HT switch')
def HT_switch():
    return redirect(f"http://{SERVER_IP}:3050/")


if __name__ == '__main__':
    app.run(host="0.0.0.0", port=8000, debug=True)
