from flask import Flask, render_template, request
import json
import os
from collections import OrderedDict

app = Flask(__name__)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SWITCHES_FILE = os.path.join(BASE_DIR, 'switches.json')

def load_switches():
    if not os.path.exists(SWITCHES_FILE):
        return OrderedDict()
    with open(SWITCHES_FILE, 'r') as f:
        return json.load(f, object_pairs_hook=OrderedDict)

def save_switches(data):
    with open(SWITCHES_FILE, 'w') as f:
        json.dump(data, f, indent=4)

@app.route('/', methods=['GET', 'POST'])
def manage_switches():
    switches = load_switches()
    message = None
    cities = list(switches.keys())

    if request.method == 'POST':
        form_type = request.form.get('form')

        if form_type == 'add_switch':
            city = (request.form.get('city') or '').strip()
            area = (request.form.get('area') or '').strip()
            name = (request.form.get('name') or '').strip()
            ip = (request.form.get('ip') or '').strip()

            if not city or not area or not name or not ip:
                message = "Please fill all fields to add a switch."
            else:
                if city not in switches:
                    switches[city] = OrderedDict()
                if area not in switches[city]:
                    switches[city][area] = OrderedDict()
                switches[city][area][name] = {"ip": ip}
                save_switches(switches)
                message = f"Switch '{name}' added to area '{area}' in city '{city}'."

        elif form_type == 'add_area':
            city = (request.form.get('city_new_area') or '').strip()
            new_area = (request.form.get('new_area') or '').strip()
            if not city or not new_area:
                message = "Please enter both city and area name."
            else:
                if city not in switches:
                    switches[city] = OrderedDict()
                if new_area in switches[city]:
                    message = f"Area '{new_area}' already exists in '{city}'."
                else:
                    switches[city][new_area] = OrderedDict()
                    save_switches(switches)
                    message = f"Area '{new_area}' added to city '{city}'."

    return render_template("add_switch.html",
                           cities=cities,
                           switches=switches,
                           message=message)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=3001, debug=True)
