from flask import Flask, render_template
import json
import os
from markupsafe import Markup

app = Flask(__name__)

@app.route('/')
def table():
    DATA_FILE = os.path.join(os.path.dirname(__file__), 'data.json')

    # Load data
    if not os.path.exists(DATA_FILE):
        return "data.json not found. Run scraper first."

    with open(DATA_FILE, "r", encoding="utf-8") as f:
        raw_data = json.load(f)

    processed_rows = []

    for entry in raw_data:
        mac = entry.get("mac", "")
        user = entry.get("username", "")
        ip = entry.get("ip", "")
        rssi = entry.get("rssi", "")
        sector = entry.get("sector", entry.get("device_name", "N/A"))
        sector_ip = entry.get("sector_ip", entry.get("device_ip", "N/A"))
        sm_type = entry.get("sm_type", "")

        # Make clickable links
        ip_link = Markup(f'<a href="http://{ip}" target="_blank">{ip}</a>') if ip else ""
        sector_ip_link = Markup(f'<a href="http://{sector_ip}" target="_blank">{sector_ip}</a>') if sector_ip else ""

        processed_rows.append([
            mac,
            user,
            ip_link,
            rssi,
            sector,
            sector_ip_link,
            sm_type
        ])

    return render_template("table.html", rows=processed_rows)


if __name__ == '__main__':
    app.run(host="0.0.0.0", port=5000, debug=True)