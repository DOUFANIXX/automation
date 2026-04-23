from __future__ import annotations

import asyncio
import logging
from datetime import datetime

from app.models.schemas import ScanExecutionResult


logger = logging.getLogger(__name__)


def normalize_mac(mac: str | None) -> str | None:
    return mac.replace("-", ":").lower() if mac else None


async def _smart_login(page, username: str, password: str, ip: str) -> bool:
    try:
        await page.wait_for_selector("input", timeout=10000)
        try:
            if await page.get_by_role("textbox", name="Username").count() > 0:
                await page.get_by_role("textbox", name="Username").fill(username)
                if await page.locator("#login1").count() > 0:
                    await page.locator("#login1").click()
                    await page.wait_for_selector('input[type="password"]', timeout=5000)
                    await page.get_by_role("textbox", name="Password").fill(password)
                    await page.keyboard.press("Enter")
                    return True
        except Exception:
            pass

        try:
            if await page.locator('input[name="username"]').count() > 0:
                await page.locator('input[name="username"]').fill(username)
            if await page.locator('input[name="password"]').count() > 0:
                await page.locator('input[name="password"]').fill(password)
            if await page.locator('button[type="submit"]').count() > 0:
                await page.locator('button[type="submit"]').click()
            else:
                await page.keyboard.press("Enter")
            return True
        except Exception:
            pass

        await page.keyboard.press("Enter")
        return True
    except Exception as exc:
        logger.warning("Cambium login failed for %s: %s", ip, exc)
        return False


async def _scrape_device(browser, ip: str, username: str, password: str, semaphore: asyncio.Semaphore) -> list[dict]:
    async with semaphore:
        context = await browser.new_context()
        page = await context.new_page()
        try:
            await page.goto(f"http://{ip}/", timeout=20000)
            await page.wait_for_timeout(1500)

            if not await _smart_login(page, username, password, ip):
                raise RuntimeError("Login failed")

            try:
                await page.wait_for_selector(".navbar-text.device-name", timeout=10000)
                device_name = await page.locator(".navbar-text.device-name").first.inner_text()
            except Exception:
                device_name = "Unknown"

            await page.get_by_role("link", name="M Monitor").click()
            await page.wait_for_timeout(500)
            await page.get_by_role("link", name="Wireless").click()
            await page.wait_for_selector(".slick-row", timeout=15000)
            await page.wait_for_timeout(1000)

            await page.mouse.wheel(0, 10000)
            await page.wait_for_timeout(500)
            await page.mouse.wheel(0, -10000)
            await page.wait_for_timeout(500)

            rows = await page.locator(".slick-row").all()
            inventory = []

            for row in rows:
                cells = [value.strip() for value in await row.locator(".slick-cell").all_inner_texts() if value.strip()]
                if len(cells) < 5:
                    continue
                try:
                    mac = normalize_mac(cells[0])
                    ip_addr = cells[1]
                    username_value = cells[2]
                    rssi = cells[5] if len(cells) > 5 else ""
                except IndexError:
                    continue

                device_type = ""
                for cell in reversed(cells):
                    if any(marker in cell for marker in ("GHz", "Force", "ePMP", "LiteBeam", "NanoBeam")):
                        device_type = cell
                        break

                inventory.append(
                    {
                        "mac": mac,
                        "username": username_value,
                        "ip": ip_addr,
                        "rssi": rssi,
                        "sector_name": device_name,
                        "sector_ip": ip,
                        "source_ip": ip,
                        "device_type": device_type,
                        "firmware": "",
                        "timestamp": datetime.utcnow().isoformat() + "Z",
                    }
                )
            return inventory
        finally:
            await context.close()


async def _run_async_scan(targets: list[str], username: str, password: str, headless: bool) -> ScanExecutionResult:
    if not username or not password:
        raise RuntimeError("Cambium credentials are not configured.")

    from playwright.async_api import async_playwright

    semaphore = asyncio.Semaphore(8)
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=headless)
        try:
            tasks = [_scrape_device(browser, ip, username, password, semaphore) for ip in targets]
            results = await asyncio.gather(*tasks, return_exceptions=True)
        finally:
            await browser.close()

    flattened: list[dict] = []
    failed_targets: list[dict] = []
    successful_targets = 0
    for ip, result in zip(targets, results):
        if isinstance(result, Exception):
            logger.warning("Cambium scan task failed for %s: %s", ip, result)
            failed_targets.append({"target": ip, "error": str(result)})
            continue
        successful_targets += 1
        flattened.extend(result)
    return ScanExecutionResult(
        devices=flattened,
        attempted_targets=len(targets),
        successful_targets=successful_targets,
        failed_targets=failed_targets,
    )


def run_scan(config: dict, targets: list[str]) -> ScanExecutionResult:
    return asyncio.run(
        _run_async_scan(
            targets=targets,
            username=config["CAMBIUM_USERNAME"],
            password=config["CAMBIUM_PASSWORD"],
            headless=config["PLAYWRIGHT_HEADLESS"],
        )
    )
