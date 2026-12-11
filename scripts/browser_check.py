"""Run the core journey against an isolated, disposable database."""
import argparse
import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright


def check(root, capture):
    with tempfile.TemporaryDirectory() as directory:
        env = {**os.environ, "DOORLIST_DB": str(Path(directory) / "browser.sqlite")}
        subprocess.run([sys.executable, "-m", "backend.manage", "demo"], cwd=root, env=env, check=True)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        url = f"http://127.0.0.1:{port}"
        server = subprocess.Popen([sys.executable, "-m", "uvicorn", "backend.main:app",
                                   "--port", str(port), "--log-level", "warning"], cwd=root, env=env)
        try:
            for _ in range(100):
                try:
                    urlopen(url, timeout=1).close()
                    break
                except OSError:
                    time.sleep(.1)
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH") or None)
                page = browser.new_page(viewport={"width":1440, "height":1000})
                page.goto(url)
                page.get_by_role("button", name="Create account").click()
                page.get_by_label("Email").fill("browser@example.org")
                page.get_by_label("Password").fill("browser-check-password")
                page.get_by_role("button", name="Register").click()
                expect(page.get_by_role("heading", name="Upcoming events")).to_be_visible()
                expect(page.get_by_role("button", name="Book tickets").first).to_be_visible()
                if capture:
                    page.screenshot(path=str(root/"docs/events.png"))
                page.get_by_role("button", name="Book tickets").first.click()
                page.get_by_label("Tickets", exact=True).fill("2")
                page.get_by_role("button", name="Confirm booking").click()
                page.get_by_role("button", name="My bookings", exact=True).click()
                expect(page.get_by_text("Confirmed", exact=True)).to_be_visible()
                if capture:
                    page.screenshot(path=str(root/"docs/bookings.png"))
                page.get_by_role("button", name="Cancel booking").click()
                page.get_by_role("button", name="Confirm cancellation").click()
                expect(page.get_by_text("Cancelled", exact=True)).to_be_visible()
                # The operator promotes an existing account through the local CLI.
                subprocess.run([sys.executable, "-m", "backend.manage", "promote",
                                "browser@example.org"], cwd=root, env=env, check=True)
                page.get_by_role("button", name="Sign out").click()
                page.get_by_label("Email").fill("browser@example.org")
                page.get_by_label("Password").fill("browser-check-password")
                page.get_by_role("button", name="Sign in", exact=True).click()
                page.get_by_role("button", name="Add event").click()
                modal = page.get_by_role("dialog")
                for label, value in {
                    "Event code":"CHECK-01", "Name":"Late Set", "Venue":"Studio",
                    "Category":"Concert", "Starts at (local time)":"2099-01-01T19:30",
                    "Ticket price (₹)":"12.50", "Available seats":"0"
                }.items():
                    modal.get_by_label(label, exact=True).fill(value)
                modal.get_by_role("button", name="Save").click()
                expect(modal).to_have_count(0)
                expect(page.get_by_role("status")).to_have_text("Event added.")
                page.get_by_label("Event name").fill("Late Set")
                page.get_by_role("button", name="Search", exact=True).click()
                expect(page.get_by_role("article")).to_have_count(1)
                card = page.get_by_role("article").filter(has_text="Late Set")
                expect(card.get_by_role("button", name="Book tickets")).to_be_disabled()
                page.get_by_role("button", name="My bookings", exact=True).click()
                page.get_by_role("button", name="Discover", exact=True).click()
                expect(page.get_by_label("Event name")).to_have_value("Late Set")
                expect(page.get_by_role("article")).to_have_count(1)
                card.get_by_role("button", name="Add seats").click()
                modal.get_by_label("Seats to add").fill("3")
                modal.get_by_role("button", name="Save").click()
                expect(card.get_by_role("button", name="Book tickets")).to_be_enabled()
                card.get_by_role("button", name="Edit", exact=True).click()
                modal.get_by_label("Venue", exact=True).fill("City Studio")
                modal.get_by_role("button", name="Save").click()
                expect(card.get_by_text("City Studio", exact=True)).to_be_visible()
                page.set_viewport_size({"width":390, "height":844})
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                card.get_by_role("button", name="Delete", exact=True).click()
                modal.get_by_role("button", name="Confirm deletion").click()
                expect(page.get_by_text("No upcoming events match your search.")).to_be_visible()
                browser.close()
        finally:
            server.terminate()
            server.wait()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--capture", action="store_true")
    check(Path(__file__).resolve().parents[1], parser.parse_args().capture)
    print("PASS: register, discover, book two tickets, inspect and cancel; sign in as admin, add, filter, restock, edit and delete at mobile width")
