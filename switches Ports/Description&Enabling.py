import os
import json
from flask import Flask, render_template, request
from netmiko import ConnectHandler

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SWITCHES_FILE = os.path.join(BASE_DIR, 'switches.json')

USERNAME = "TAC"
PASSWORD = "k7AAJtZu"

def load_switches():
    if os.path.exists(SWITCHES_FILE):
        with open(SWITCHES_FILE, 'r') as f:
            return json.load(f)
    return {}

def get_ports(ip):
    device = {
        "device_type": "huawei",
        "ip": ip,
        "username": USERNAME,
        "password": PASSWORD,
        "conn_timeout": 40,
        "fast_cli": False
    }
    ports = []
    try:
        with ConnectHandler(**device) as net_connect:
            output = net_connect.send_command("display interface brief", use_textfsm=False)
            if not isinstance(output, str):
                output = str(output)
            lines = output.splitlines()
            start_idx = 0
            for idx, line in enumerate(lines):
                if line.strip().startswith("Interface"):
                    start_idx = idx + 1
                    break
            physical_ports = []
            for line in lines[start_idx:]:
                fields = line.split()
                if not fields:
                    continue
                intf = fields[0]
                if intf.startswith("GigabitEthernet") or intf.startswith("GE"):
                    physical_ports.append(intf)
            for port in physical_ports:
                intf_out = net_connect.send_command(f"display interface {port}", use_textfsm=False)
                if not isinstance(intf_out, str):
                   intf_out = str(intf_out)
                desc_line = ""
                for l in intf_out.splitlines():
                    if "Description" in l:
                        desc_line = l
                        break
                if desc_line:
                    desc_value = desc_line.split(":", 1)[1].strip() if ":" in desc_line else ""
                else:
                    desc_value = ""
                if desc_value == "" or desc_value.lower() in ["--", "null", "n/a"]:
                    ports.append(port)
        return ports
    except Exception as e:
        print("Connection error:", e)
        return []

def set_port_description(ip, port, description):
    device = {
        "device_type": "huawei",
        "ip": ip,
        "username": USERNAME,
        "password": PASSWORD,
        "conn_timeout": 40,
        "fast_cli": False
    }
    try:
        with ConnectHandler(**device) as net_connect:
            cmds = [
                f"interface {port}",
                f"description {description}",
                "undo shutdown",
                "quit"
            ]
            net_connect.send_config_set(cmds)
        return True, None
    except Exception as e:
        print("Configuration error:", e)
        return False, str(e)

@app.route('/', methods=['GET', 'POST'])
def index():
    switches = load_switches()
    selected_city = request.form.get('city') if request.method == 'POST' else None
    selected_area = request.form.get('area') if request.method == 'POST' else None
    selected_switch = request.form.get('switch') if request.method == 'POST' else None
    action = request.form.get('action')
    ports = []
    error = None
    success = None

    if request.method == 'POST':
        if action == 'run':
            if selected_city and selected_area and selected_switch:
                ip = switches[selected_city][selected_area][selected_switch]['ip']
                ports = get_ports(ip)
            else:
                error = "Please select city, area, and switch."
        elif action == 'apply':
            port = request.form.get('port')
            description = request.form.get('description')
            if selected_city and selected_area and selected_switch and port and description:
                ip = switches[selected_city][selected_area][selected_switch]['ip']
                ok, err = set_port_description(ip, port, description)
                if ok:
                    success = f"Description set for {port} successfully!"
                    ports = get_ports(ip)
                else:
                    error = f"Failed to set description: {err}"
            else:
                error = "All fields required."
            if selected_city and selected_area and selected_switch:
                ip = switches[selected_city][selected_area][selected_switch]['ip']
                ports = get_ports(ip)

    cities = list(switches.keys())

    return render_template(
        "Des&Enable.html",
        switches=switches,
        cities=cities,
        selected_city=selected_city,
        selected_area=selected_area,
        selected_switch=selected_switch,
        ports=ports,
        error=error,
        success=success
    )

if __name__ == '__main__':
    app.run(host="0.0.0.0", port=7000, debug=True)
