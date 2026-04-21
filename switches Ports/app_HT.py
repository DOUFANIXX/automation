import json
import os
import re
from flask import Flask, render_template, request
from netmiko import ConnectHandler
from collections import OrderedDict

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SWITCHES_FILE = os.path.join(BASE_DIR, 'HT Switch.json')

# -------------------------------
# Load switches (flatten) for dropdown
# -------------------------------
def load_switches():
    if not os.path.exists(SWITCHES_FILE):
        return OrderedDict()

    with open(SWITCHES_FILE, "r") as f:
        data = json.load(f, object_pairs_hook=OrderedDict)

    flat = OrderedDict()

    # Keep only switch name for dropdown text
    for site, devices in data.items():
        for sw_name, info in devices.items():
            flat[sw_name] = info["ip"]

    return flat

# -------------------------------
# Scrape ports
# -------------------------------
def scrape_ports(ip):
    print(f"Connecting to {ip}...")
    device = {
        'device_type': 'huawei',
        'ip': ip,
        'username': "core",
        'password': "core@2023",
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

                # Description
                description = ""
                for line in output_str.splitlines():
                    m = re.search(r"Description\s*:\s*(.*)", line, re.IGNORECASE)
                    if m:
                        description = m.group(1).strip()
                        break

                if not description or description.lower() in ["n/a", "-", "—"]:
                    continue

                # Status
                state_match = re.search(rf"{re.escape(port)}\s+current state\s*:\s*(\w+)", output_str)
                status = state_match.group(1) if state_match else "Unknown"

                # Speed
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
        return None, str(e)

# -------------------------------
# Flask route
# -------------------------------
@app.route('/', methods=['GET', 'POST'])
def index():
    switches = load_switches()
    selected_switch = None
    results = None
    error = None

    if request.method == 'POST':
        selected_switch = request.form.get("switch")

        if selected_switch in switches:
            ip = switches[selected_switch]
            results, error = scrape_ports(ip)
        else:
            error = "Invalid switch selected."

    return render_template("HT switch index.html",
                           switches=switches,
                           selected_switch=selected_switch,
                           results=results,
                           error=error)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=3050, debug=True)
