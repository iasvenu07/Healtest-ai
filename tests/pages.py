"""Check the static export under the project subpath used by GitHub Pages."""

import os
import tempfile
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
EXPORT = ROOT / "frontend-dashboard" / "out"


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def check():
    assert (EXPORT / "index.html").is_file(), "Build the Pages export first"
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "healtest-ai").symlink_to(EXPORT, target_is_directory=True)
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
                page.set_default_timeout(8000)
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.on(
                    "request",
                    lambda req: errors.append(req.url) if "/api/" in req.url else None,
                )
                page.on(
                    "response",
                    lambda res: errors.append(res.url) if res.status >= 400 else None,
                )
                page.goto(f"http://127.0.0.1:{server.server_port}/healtest-ai/")
                expect(page.get_by_text("Interactive preview")).to_be_visible()
                expect(page.locator("tbody tr")).to_have_count(5)
                if os.getenv("CAPTURE_PREVIEW"):
                    page.screenshot(path=ROOT / "docs" / "dashboard.png")
                page.get_by_title("Pending reviews").click()
                expect(page.locator(".review")).to_have_count(2)
                page.get_by_text("Approve", exact=True).first.click()
                page.get_by_text("Reject", exact=True).first.click()
                expect(page.get_by_text("No pending changes.")).to_be_visible()
                page.get_by_text("Settings", exact=True).first.click()
                page.get_by_text("Reset sample repairs").click()
                expect(page.locator(".review")).to_have_count(2)
                page.get_by_text("Setup guide", exact=True).first.click()
                expect(
                    page.get_by_text("Run the full application", exact=True)
                ).to_be_visible()
                page.get_by_label("Close", exact=True).click()
                page.get_by_text("Overview", exact=True).first.click()
                page.set_viewport_size({"width": 390, "height": 844})
                assert page.evaluate("document.documentElement.scrollWidth") <= 390
                assert not errors, errors
                browser.close()
            server.shutdown()
    print("Pages preview passed at /healtest-ai/ with no API calls.")


if __name__ == "__main__":
    check()
