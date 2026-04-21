import json
import os
import re
import asyncio
import logging
from datetime import datetime
from playwright.async_api import async_playwright

# ---------------- CONFIG ----------------
MAC_REGEX = re.compile(r"(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "data.json")
SCREENSHOT_DIR = os.path.join(BASE_DIR, "errors")
os.makedirs(SCREENSHOT_DIR, exist_ok=True)

USERNAME = "admin"
PASSWORD = "ION20$3Connec!"

MAX_CONCURRENT = 8
RETRIES = 2

# ---------------- LOGGING ----------------
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

# ---------------- HELPERS ----------------
def normalize_mac(mac):
    return mac.replace("-", ":").lower() if mac else None

# ---------------- SMART LOGIN ----------------
async def smart_login(page, ip):
    try:
        await page.wait_for_selector("input", timeout=10000)
        # 2-step login
        try:
            if await page.get_by_role("textbox", name="Username").count() > 0:
                await page.get_by_role("textbox", name="Username").fill(USERNAME)
                if await page.locator("#login1").count() > 0:
                    await page.locator("#login1").click()
                    await page.wait_for_selector('input[type="password"]', timeout=5000)
                    await page.get_by_role("textbox", name="Password").fill(PASSWORD)
                    await page.keyboard.press("Enter")
                    return True
        except:
            pass
        # standard login
        try:
            if await page.locator('input[name="username"]').count() > 0:
                await page.locator('input[name="username"]').fill(USERNAME)
            if await page.locator('input[name="password"]').count() > 0:
                await page.locator('input[name="password"]').fill(PASSWORD)
            if await page.locator('button[type="submit"]').count() > 0:
                await page.locator('button[type="submit"]').click()
            else:
                await page.keyboard.press("Enter")
            return True
        except:
            pass
        # fallback
        await page.keyboard.press("Enter")
        return True
    except Exception as e:
        logging.warning(f"[{ip}] Login failed: {e}")
        return False

# ---------------- SCRAPE DEVICE ----------------
async def scrape_device(browser, ip, semaphore):
    async with semaphore:
        context = await browser.new_context()
        page = await context.new_page()

        try:
            logging.info(f"[{ip}] Connecting...")
            await page.goto(f"http://{ip}/", timeout=20000)
            await page.wait_for_timeout(2000)

            # LOGIN
            if not await smart_login(page, ip):
                raise Exception("Login failed")

            # DEVICE NAME
            try:
                await page.wait_for_selector(".navbar-text.device-name", timeout=10000)
                device_name = await page.locator(".navbar-text.device-name").first.inner_text()
            except:
                device_name = "Unknown"

            # NAVIGATE TO WIRELESS
            try:
                await page.get_by_role("link", name="M Monitor").click()
                await page.wait_for_timeout(500)
                await page.get_by_role("link", name="Wireless").click()
                await page.wait_for_selector(".slick-row", timeout=15000)
                await page.wait_for_timeout(2000)
            except Exception as e:
                logging.warning(f"[{ip}] Navigation failed: {e}")
                await page.screenshot(path=os.path.join(SCREENSHOT_DIR, f"{ip}_nav.png"))
                return []

            # FORCE FULL RENDER (SlickGrid virtual rows)
            await page.mouse.wheel(0, 10000)
            await page.wait_for_timeout(1000)
            await page.mouse.wheel(0, -10000)
            await page.wait_for_timeout(1000)

            # SCRAPE ROWS
            rows = await page.locator(".slick-row").all()
            device_data = []

            for row in rows:
                cells = [c.strip() for c in await row.locator(".slick-cell").all_inner_texts() if c.strip()]

                if len(cells) < 5:
                    continue

                try:
                     mac = normalize_mac(cells[0])
                     username = cells[2]
                     ip_addr = cells[1]
                     rssi = cells[5] if len(cells) > 5 else None
                     sm_type = None
                     for cell in reversed(cells):
                         if cell and ("GHz" in cell or "Force" in cell or "ePMP" in cell or "LiteBeam" in cell or "NanoBeam" in cell):
                           sm_type = cell
                           break
                except IndexError:
                  continue

                device_data.append({
                  "mac": mac,
                  "username": username,
                  "ip": ip_addr,
                  "rssi": rssi,
                  "sector": device_name,
                  "sector_ip": ip,
                  "sm_type": sm_type,
                  "timestamp": datetime.utcnow().isoformat()
})
               
            logging.info(f"[{ip}] ✅ {len(device_data)} devices")
            return device_data

        except Exception as e:
            logging.warning(f"[{ip}] ❌ Failed: {e}")
            try:
                await page.screenshot(path=os.path.join(SCREENSHOT_DIR, f"{ip}.png"))
            except:
                pass
            return []

        finally:
            await context.close()

# ---------------- RETRY ----------------
async def scrape_with_retry(browser, ip, semaphore):
    for attempt in range(1, RETRIES + 1):
        result = await scrape_device(browser, ip, semaphore)
        if result:
            return result
        logging.info(f"[{ip}] Retry {attempt}/{RETRIES}")
    return []

# ---------------- MAIN ----------------
async def run_all():
    ip_list = [
        # your full list of IPs
        "10.51.0.1", "10.51.0.2", "10.51.0.3", "10.51.0.4",
        "10.51.0.33", "10.51.0.34", "10.51.0.35", "10.51.0.36",
        "10.51.0.65", "10.51.0.66", "10.51.0.67", "10.51.0.68",
        "10.51.4.1", "10.51.4.2", "10.51.4.3", "10.51.4.4",
        "10.51.4.33", "10.51.4.34", "10.51.4.35", "10.51.4.36",
        "10.51.4.65", "10.51.4.66", "10.51.4.67", "10.51.4.68",
        "10.51.4.97", "10.51.4.98", "10.51.4.99", "10.51.4.100",
        "10.51.8.33", "10.51.8.34", "10.51.8.35", "10.51.8.36",
        "10.51.8.129", "10.51.8.130", "10.51.8.131", "10.51.8.132", 
        "10.51.8.97", "10.51.8.98", "10.51.8.99", "10.51.8.100",
        "10.51.4.129", "10.51.4.130", "10.51.4.131", "10.51.4.132",
        "10.51.8.1", "10.51.8.2", "10.51.8.3", "10.51.8.4",
        "10.51.12.65", "10.51.12.66", "10.51.12.67", "10.51.12.68",
        "10.51.8.65", "10.51.8.66", "10.51.8.67", "10.51.8.68",
        "10.51.0.97", "10.51.0.98", "10.51.0.99", "10.51.0.100"
    ]
    ip_list = list(set(ip_list))
    semaphore = asyncio.Semaphore(MAX_CONCURRENT)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        tasks = [scrape_with_retry(browser, ip, semaphore) for ip in ip_list]
        results = await asyncio.gather(*tasks)
        await browser.close()

    all_data = [entry for result in results if result for entry in result]

    # LOAD OLD DATA
    old_data = []
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                old_data = json.load(f)
        except:
            logging.warning("Failed to read old data")

    # MERGE UNIQUE BY MAC
    mac_to_data = {}
    for entry in old_data + all_data:
        mac = entry.get("mac")
        if not mac:
            continue
        if mac not in mac_to_data or entry["timestamp"] > mac_to_data[mac].get("timestamp", ""):
            mac_to_data[mac] = entry

    merged = list(mac_to_data.values())
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(merged, f, indent=2)

    logging.info(f"✅ DONE: {len(merged)} unique devices saved")

# ---------------- RUN ----------------
if __name__ == "__main__":
    if not PASSWORD:
        raise ValueError("Set DEVICE_PASS")
    asyncio.run(run_all())