import os
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import urlopen
from uuid import uuid4

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
BASE = "http://127.0.0.1:8765"
PASSWORD = "browser-test-123"


def start_server():
    process = subprocess.Popen([os.getenv("BACKEND_PYTHON", sys.executable), "-m", "uvicorn", "app.main:app",
                                "--host", "127.0.0.1", "--port", "8765"],
                               cwd=ROOT / "backend", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(100):
        try:
            with urlopen(BASE + "/login.html", timeout=1) as response:
                if response.status == 200:
                    return process
        except OSError:
            time.sleep(0.1)
        if process.poll() is not None:
            break
    process.terminate()
    raise RuntimeError("Backend did not start.")


def stop_server(process):
    process.terminate()
    process.wait(timeout=15)


def register(page, name):
    page.goto(BASE + "/register.html")
    page.locator("#name").fill(name)
    page.locator("#email").fill(uuid4().hex + "@example.com")
    page.locator("#password").fill(PASSWORD)
    page.locator("#confirm-password").fill(PASSWORD)
    page.get_by_role("button", name="Create account").click()
    page.get_by_role("button", name="I saved it").click()
    expect(page.locator(".nav-right [data-user-name]")).to_have_text(name)
    expect(page.locator('#group-state [data-state="empty"]')).to_be_visible()


def main():
    from urllib.parse import urlsplit
    database = urlsplit(os.environ.get("DATABASE_URL", "")).path
    if not database.endswith("_test"):
        raise RuntimeError("Set DATABASE_URL to a disposable PostgreSQL database ending in _test and run Alembic first.")
    server = start_server()
    try:
        with sync_playwright() as p:
            launch = {}
            if os.getenv("CHROMIUM_PATH"):
                launch["executable_path"] = os.environ["CHROMIUM_PATH"]
                launch["args"] = ["--no-sandbox"]
            browser = p.chromium.launch(**launch)
            a = browser.new_page(viewport={"width": 1280, "height": 900})
            b = browser.new_page(viewport={"width": 390, "height": 844})
            errors = []
            for page in (a, b):
                page.on("pageerror", lambda error: errors.append(str(error)))
            register(a, "Alice")
            register(b, "Bob")
            a.get_by_role("button", name="Create group").click()
            a.locator("#group-name").fill("Apartment 24")
            a.locator("#create-form").get_by_role("button", name="Create group").click()
            expect(a.locator("#group-title")).to_have_text("Apartment 24")
            group_url = a.url
            code = a.locator("#group-code").inner_text()
            b.goto(group_url)
            expect(b.locator("#group-error")).to_be_visible()
            b.goto(BASE + "/index.html")
            b.get_by_role("button", name="Join group").click()
            b.locator("#invite-code").fill("0000000000000000")
            b.locator("#join-form").get_by_role("button", name="Join group").click()
            expect(b.locator("#join-error")).to_contain_text("not found")
            b.locator("#invite-code").fill(code)
            b.locator("#join-form").get_by_role("button", name="Join group").click()
            expect(b.locator("#group-title")).to_have_text("Apartment 24")
            expect(b.locator("#member-count")).to_have_text("2 members")
            a.reload()
            expect(a.locator("#member-count")).to_have_text("2 members")
            a.get_by_role("button", name="Add expense").click()
            a.locator("#expense-description").fill("Groceries")
            a.locator("#expense-amount").fill("101")
            a.locator("#expense-amount").press("ArrowUp")
            expect(a.locator("#expense-amount")).to_have_value("102")
            a.locator("#expense-amount").fill("101")
            a.get_by_role("button", name="Save expense").click()
            expect(a.locator("#group-total")).to_have_text("101 ₸")
            expect(a.locator("#your-balance")).to_have_text("+50.5 ₸")
            expect(a.locator(".expense-row")).to_have_count(1)
            b.reload()
            expect(b.locator("#your-balance")).to_have_text("−50.5 ₸")
            expect(b.get_by_role("button", name="Edit Groceries")).to_have_count(0)
            b.get_by_role("tab", name="Balances").click()
            expect(b.locator("#balance-list .balance-row")).to_have_count(2)
            b.get_by_role("tab", name="Members").click()
            expect(b.locator(".member-row").filter(has_text="Bob")).to_contain_text("You")
            assert b.evaluate("document.documentElement.scrollWidth <= innerWidth")
            a.get_by_role("button", name="Edit Groceries").click()
            a.locator("#expense-amount").fill("200")
            a.get_by_role("button", name="Save expense").click()
            expect(a.locator("#group-total")).to_have_text("200 ₸")
            stop_server(server)
            server = start_server()
            a.reload()
            expect(a.locator("#group-total")).to_have_text("200 ₸")
            expect(a.locator(".expense-row")).to_contain_text("Groceries")
            if os.getenv("SCREENSHOT_DIR"):
                a.screenshot(path=str(Path(os.environ["SCREENSHOT_DIR"]) / "group-desktop.png"))
                b.screenshot(path=str(Path(os.environ["SCREENSHOT_DIR"]) / "group-mobile.png"))
            a.get_by_role("button", name="Delete Groceries").click()
            a.get_by_role("button", name="Delete expense", exact=True).click()
            expect(a.locator("#group-total")).to_have_text("0 ₸")
            expect(a.locator('#expense-state [data-state="empty"]')).to_be_visible()
            a.get_by_role("link", name="Log out").click()
            expect(a.locator("#auth-title")).to_have_text("Welcome back")
            a.goto(group_url)
            expect(a.locator("#auth-title")).to_have_text("Welcome back")
            assert not errors, errors
            browser.close()
            print("PASS: live browser registration, group create/join, rejected join, access control, expense CRUD, balances, 1-KZT step, mobile, reload, server restart, logout.")
    finally:
        if server.poll() is None:
            stop_server(server)


if __name__ == "__main__":
    main()
