"""Check the static export under the project subpath used by GitHub Pages."""

import os
import tempfile
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from openpyxl import load_workbook
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
EXPORT = ROOT / "frontend-dashboard" / "out"


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def check():
    assert (EXPORT / "index.html").is_file(), "Build the Pages export first"
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "Healtest-ai").symlink_to(EXPORT, target_is_directory=True)
        with ThreadingHTTPServer(
            ("127.0.0.1", 0), partial(Handler, directory=tmp)
        ) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            with sync_playwright() as pw:
                browser = pw.chromium.launch(
                    executable_path=os.getenv("CHROMIUM", "/usr/bin/chromium")
                )
                page = browser.new_page(
                    viewport={"width": 1440, "height": 980},
                    locale="de-DE",
                    timezone_id="Asia/Kolkata",
                )
                page.set_default_timeout(25000 if os.getenv("PAGES_URL") else 8000)
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.on(
                    "request",
                    lambda req: (
                        errors.append(req.url)
                        if "/api/" in req.url
                        or urlsplit(req.url).hostname != urlsplit(page_url).hostname
                        else None
                    ),
                )
                page.on(
                    "response",
                    lambda res: errors.append(res.url) if res.status >= 400 else None,
                )
                page_url = os.getenv(
                    "PAGES_URL", f"http://127.0.0.1:{server.server_port}/Healtest-ai/"
                )
                page.goto(page_url, timeout=30000)
                expect(page.get_by_text("Interactive preview")).to_be_visible()
                expect(page.locator("tbody tr")).to_have_count(5)
                if os.getenv("CAPTURE_PREVIEW"):
                    page.screenshot(path=ROOT / "docs" / "dashboard.png")
                page.get_by_text("Quick guide", exact=True).first.click()
                page.get_by_text("Open healing queue", exact=True).click()
                expect(page.locator(".review")).to_have_count(2)
                page.get_by_text("Overview", exact=True).first.click()
                page.get_by_title("Pending reviews").click()
                expect(page.locator(".review")).to_have_count(2)
                page.get_by_text("Approve", exact=True).first.click()
                page.get_by_text("Reject", exact=True).first.click()
                expect(page.get_by_text("No pending changes.")).to_be_visible()
                page.get_by_text("Settings", exact=True).first.click()
                page.get_by_text("Reset sample repairs").click()
                expect(page.locator(".review")).to_have_count(2)
                page.get_by_text("Overview", exact=True).first.click()
                for width in [320, 360, 375, 390, 480, 768, 842, 900, 1024, 1280, 842]:
                    page.set_viewport_size({"width": width, "height": 732})
                    assert (
                        page.evaluate("document.documentElement.scrollWidth") <= width
                    ), width
                page.locator(".range select").select_option("30")
                page.get_by_text("Checkout flow", exact=True).click()
                dialog = page.get_by_role("dialog")
                expect(dialog.locator("li")).to_have_count(5)
                for key in ("Tab", "Tab", "Shift+Tab", "Shift+Tab"):
                    page.keyboard.press(key)
                    assert dialog.evaluate("el => el.contains(document.activeElement)")
                expect(dialog).to_contain_text("Verify the order confirmation")
                expect(dialog).not_to_contain_text("Setup guide")
                if os.getenv("CAPTURE_PREVIEW"):
                    page.screenshot(path="/tmp/checkout-modal.png")
                with page.expect_download() as download:
                    dialog.get_by_text("Download Excel").click()
                with open(download.value.path(), "rb") as file:
                    book = load_workbook(file)
                    assert book["Summary"]["B2"].value == 1284
                    assert (
                        book["Step details"]["B6"].value
                        == "Verify the order confirmation"
                    )
                page.keyboard.press("Escape")
                expect(dialog).not_to_be_visible()
                page.get_by_text("Cart management", exact=True).click()
                expect(dialog).to_contain_text("Assertion failed")
                page.get_by_label("Close", exact=True).click()
                page.get_by_text("User authentication", exact=True).click()
                expect(dialog).to_contain_text("#login-btn")
                dialog.get_by_text("Review repair").click()
                expect(page.locator(".review")).to_have_count(2)
                page.get_by_text("View reports", exact=True).click()
                expect(page.locator("tbody tr")).to_have_count(8)
                page.get_by_placeholder("Search suites").fill("unmatched")
                page.get_by_text("Clear search").click()
                for row in page.locator("tbody tr").all():
                    with page.expect_download() as download:
                        row.locator("a").click()
                    with open(download.value.path(), "rb") as file:
                        report = load_workbook(file)
                        assert (
                            report["Summary"]["B3"].value
                            == row.locator("button").inner_text()
                        )
                        assert (
                            report["Summary"]["B4"].value
                            == row.locator(".pill").inner_text()
                        )
                        assert report["Summary"]["B5"].value == sum(
                            x.value for x in report["Step details"]["F"][1:]
                        )
                page.set_viewport_size({"width": 390, "height": 844})
                page.get_by_text("Checkout flow", exact=True).click()
                expect(dialog).to_be_visible()
                assert dialog.evaluate("el=>el.scrollWidth<=el.clientWidth")
                page.get_by_label("Close", exact=True).click()
                assert page.evaluate("document.documentElement.scrollWidth") <= 390
                assert len(page.context.pages) == 1 and page.url == page_url
                assert not errors, errors
                browser.close()
            server.shutdown()
    print("Pages preview passed at /Healtest-ai/ with no API calls.")


if __name__ == "__main__":
    check()
