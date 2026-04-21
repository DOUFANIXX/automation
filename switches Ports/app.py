import json
import os
import re
from flask import Flask, render_template, request
from netmiko import ConnectHandler
from collections import OrderedDict

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SWITCHES_FILE = os.path.join(BASE_DIR, 'switches.json')

def load_switches():
    if os.path.exists(SWITCHES_FILE):
        with open(SWITCHES_FILE, 'r') as f:
            return json.load(f, object_pairs_hook=OrderedDict)
    return OrderedDict()

def scrape_ports(ip):
    print(f"Trying to connect to {ip} ...")
    device = {
        'device_type': 'huawei',
        'ip': ip,
        'username': "TAC",
        'password': "k7AAJtZu",
        'conn_timeout': 40,
        'fast_cli': False
    }
    prefixes = ["GigabitEthernet0/0", "GE1/0"]
    results = []
    try:
        net_connect = ConnectHandler(**device)
        for prefix in prefixes:
            for i in range(1, 50):
                port = f"{prefix}/{i}"
                output = net_connect.send_command(f"display interface {port}")
                output_str = str(output)
                description = ""
                for line in output_str.splitlines():
                    match = re.search(r'Description\s*:\s*(.*)', line, re.IGNORECASE)
                    if match:
                        description = match.group(1).strip()
                        break
                if not description or description.lower() in ["n/a", "-", "—"]:
                    continue
                port_state_match = re.search(rf"{re.escape(port)}\s+current state\s*:\s*(\w+)", output_str)
                status = port_state_match.group(1) if port_state_match else "Unknown"
                speed_match = re.search(r"Speed\s*:\s*(\d+)", output_str)
                speed = speed_match.group(1) if speed_match else "Unknown"
                results.append({
                    "port": port,
                    "status": status,
                    "speed": speed,
                    "description": description
                })
        net_connect.disconnect()
        return results, None
    except Exception as e:
        print(f"Exception occurred: {e}")
        return None, str(e)

@app.route('/', methods=['GET', 'POST'])
def index():
    results = None
    error = None
    selected_city = None
    selected_area = None
    selected_switch = None

    switches = load_switches()
    cities = list(switches.keys())

    if request.method == 'POST':
        selected_city = request.form.get('city')
        selected_area = request.form.get('area')
        selected_switch = request.form.get('switch')
        if not selected_city or not selected_area or not selected_switch:
            error = "Please select city, area, and switch."
        else:
            switch_info = switches.get(selected_city, {}).get(selected_area, {}).get(selected_switch)
            if switch_info:
                ip = switch_info["ip"]
                results, error = scrape_ports(ip)
            else:
                error = "Invalid switch selected."
    return render_template('Ultra Switch index.html',
                           results=results,
                           error=error,
                           switches=switches,
                           cities=cities,
                           selected_city=selected_city,
                           selected_area=selected_area,
                           selected_switch=selected_switch)

if __name__ == '__main__':
    app.run(host="0.0.0.0", port=3000, debug=True)
