from __future__ import annotations

import time
from datetime import datetime

from app.models.schemas import ScanExecutionResult


def _scrape_device(page, ip: str, username: str, password: str) -> list[dict]:
    page.goto(f"http://{ip}/", timeout=10000)
    page.get_by_role("textbox", name="Username").fill(username)
    page.get_by_role("textbox", name="Password").fill(password)
    page.get_by_role("button", name="Login").click()

    for selector in (".ui-widget-overlay", ".blockUI"):
        try:
            page.wait_for_selector(selector, state="detached", timeout=10000)
        except Exception:
            pass

    page.get_by_role("listitem").filter(has_text="Tools").get_by_role("img").click()
    page.get_by_role("link", name="Discovery").click()
    time.sleep(5)
    page.wait_for_selector(".dataTables_wrapper.no-footer table", timeout=10000)

    rows = page.locator(".dataTables_wrapper.no-footer table tbody tr")
    row_count = rows.count()
    results = []

    for row_index in range(row_count):
        cells = rows.nth(row_index).locator("td")
        values = []
        for cell_index in range(cells.count()):
            values.append(cells.nth(cell_index).inner_text().strip())
        if len(values) < 7:
            continue
        results.append(
            {
                "mac": values[0],
                "username": values[1],
                "device_type": values[4],
                "firmware": values[5],
                "ip": values[6],
                "rssi": "",
                "sector_name": values[3],
                "sector_ip": ip,
                "source_ip": ip,
                "timestamp": datetime.utcnow().isoformat() + "Z",
            }
        )
    return results


def run_scan(config: dict, targets: list[str]) -> ScanExecutionResult:
    if not config["UBIQUITI_USERNAME"] or not config["UBIQUITI_PASSWORD"]:
        raise RuntimeError("Ubiquiti credentials are not configured.")

    from playwright.sync_api import sync_playwright

    all_results = []
    failed_targets: list[dict] = []
    successful_targets = 0
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=config["PLAYWRIGHT_HEADLESS"])
        try:
            context = browser.new_context()
            page = context.new_page()
            for ip in targets:
                try:
                    all_results.extend(
                        _scrape_device(
                            page=page,
                            ip=ip,
                            username=config["UBIQUITI_USERNAME"],
                            password=config["UBIQUITI_PASSWORD"],
                        )
                    )
                    successful_targets += 1
                except Exception as exc:
                    failed_targets.append({"target": ip, "error": str(exc)})
                    continue
                finally:
                    page.goto("about:blank")
        finally:
            browser.close()
    return ScanExecutionResult(
        devices=all_results,
        attempted_targets=len(targets),
        successful_targets=successful_targets,
        failed_targets=failed_targets,
    )
