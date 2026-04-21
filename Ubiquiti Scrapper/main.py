import json
import time
from playwright.sync_api import sync_playwright
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))  # Full path of current folder
DATA_PATH = os.path.join(BASE_DIR, "data.json")

def load_existing_data():
    try:
        with open(DATA_PATH, "r") as f:
            return json.load(f)
    except:
        return []

def save_data(data):
    with open(DATA_PATH, "w") as f:
        json.dump(data, f, indent=2)


def merge_data(existing, new_data):
    updated = {entry['mac']: entry for entry in existing}

    for item in new_data:
        mac = item['mac']
        if mac in updated:
            if item != updated[mac]:
                updated[mac] = item  # Update only if different
        else:
            updated[mac] = item  # Add new item

    return list(updated.values())  # Preserve existing unseen devices


def scrape_device(ip: str, username="admin", password="iontel2019#"):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()

        try:
            print(f"🔍 Scanning {ip}")
            page.goto(f"http://{ip}/", timeout=10000)
            page.get_by_role("textbox", name="Username").fill(username)
            page.get_by_role("textbox", name="Password").fill(password)
            page.get_by_role("button", name="Login").click()

            # Wait for overlays to disappear
            try:
                page.wait_for_selector(".ui-widget-overlay", state="detached", timeout=10000)
            except: pass

            try:
                page.wait_for_selector(".blockUI", state="detached", timeout=10000)
            except: pass

            # Navigate to discovery page
            page.get_by_role("listitem").filter(has_text="Tools").get_by_role("img").click()
            page.get_by_role("link", name=" Discovery").click()

            time.sleep(15)  # Let the table load
            page.wait_for_selector('.dataTables_wrapper.no-footer table', timeout=10000)

            rows = page.locator('.dataTables_wrapper.no-footer table tbody tr')
            row_count = rows.count()
            result = []

            for i in range(row_count):
                cells = rows.nth(i).locator("td")
                cell_count = cells.count()
                row_data = []

                for j in range(cell_count):
                    text = cells.nth(j).inner_text().strip()
                    row_data.append(text)

                if len(row_data) >= 7:
                    print("✅ Row extracted:", row_data)
                    result.append({
                        "mac": row_data[0],
                        "username": row_data[1],
                        "sm-type": row_data[4],
                        "Firmware": row_data[5],
                        "ip": row_data[6],
                        "sector_ssid": row_data[3],
                        "source_ip": ip
                    })
                else:
                    print(f"⚠️ Skipping short row: {row_data}")

            return result

        except Exception as e:
            print(f"❌ Error scraping {ip}: {e}")
            return []

        finally:
            context.close()
            browser.close()


def scan_and_update():
    existing_data = load_existing_data()
    ip_list = ["10.51.0.5", "10.51.0.6", "10.51.0.7", "10.51.0.8",
               "10.51.0.37", "10.51.0.38", "10.51.0.39", "10.51.0.40",
               "10.51.0.69", "10.51.0.70", "10.51.0.71", "10.51.0.72",
               "10.51.4.5", "10.51.4.6", "10.51.4.7", "10.51.4.8",
               "10.51.4.37", "10.51.4.38", "10.51.4.39", "10.51.4.40",
               "10.51.4.69", "10.51.4.70", "10.51.4.71", "10.51.4.72",
               "10.51.4.101", "10.51.4.102", "10.51.4.103", "10.51.4.104",
               "10.51.8.37", "10.51.8.38", "10.51.8.39", "10.51.8.40",
               "10.51.8.135", "10.51.8.136", "10.51.8.137", "10.51.8.138",
               "10.51.8.101", "10.51.8.102", "10.51.8.103", "10.51.8.104",
               "10.51.4.133", "10.51.4.134", "10.51.4.135", "10.51.4.136",
               "10.51.8.5", "10.51.8.6", "10.51.8.7", "10.51.8.8",
               "10.51.12.69", "10.51.12.70", "10.51.12.71", "10.51.12.72",
               "10.51.8.69", "10.51.8.70", "10.51.8.71", "10.51.8.72"
               ]
    all_new_data = []

    for ip in ip_list:
        scanned = scrape_device(ip)
        all_new_data.extend(scanned)

    updated_data = merge_data(existing_data, all_new_data)
    save_data(updated_data)
    return updated_data


if __name__ == "__main__":
    scan_and_update()
