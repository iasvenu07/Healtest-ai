import os, secrets
from playwright.sync_api import sync_playwright, expect

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.getenv("CHROMIUM", "/usr/bin/chromium"))
    p = b.new_page()
    p.set_default_timeout(50000)
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    base = os.getenv("DASHBOARD_URL", "http://127.0.0.1:3000")
    p.goto(base)

    def click(s):
        p.get_by_text(s, exact=True).first.click()

    click("Create an account")
    email = secrets.token_hex(12) + "@example.invalid"
    password = secrets.token_hex(24)

    def fill():
        p.locator("input[name=email]").fill(email)
        p.locator("input[name=password]").fill(password)

    fill()
    click("Create account")
    p.locator(".overlay").wait_for(state="hidden")
    click("New test suite")
    p.locator("select[name=story]").select_option(index=2)
    click("Generate and run")
    p.get_by_text("Stage 4", exact=False).wait_for()
    click("Run again")
    click("Review healing queue")
    click("Approve")
    p.get_by_text("No pending changes.").wait_for()
    second = p.context.new_page()
    second.goto(base)
    expect(second.locator("tbody tr")).to_have_count(2, timeout=15000)
    second.get_by_text("Test runs", exact=True).first.click()
    expect(second.locator("tbody tr")).to_have_count(2, timeout=15000)
    click("Settings")
    click("Sign out")
    expect(second.locator("input[name=email]")).to_be_visible(timeout=15000)
    second.close()
    p.locator("input[name=email]").wait_for()
    fill()
    click("Sign in")
    p.locator(".overlay").wait_for(state="hidden")
    click("Test runs")
    assert p.locator("tbody tr").count() == 2
    click("Reports")
    with p.expect_download() as x:
        p.locator("tbody a").first.click()
    from openpyxl import load_workbook

    with open(x.value.path(), "rb") as f:
        book = load_workbook(f)
        assert book["Summary"]["E2"].value == 1
    click("Test suites")
    assert p.locator("tbody tr").count() == 1
    p.get_by_placeholder("Search suites").fill("unmatched")
    assert p.locator("tbody tr").count() == 0
    click("Overview")
    p.locator(".range select").select_option("30")
    p.set_viewport_size({"width": 390, "height": 844})
    assert p.evaluate("document.documentElement.scrollWidth") <= 390
    p.context.clear_cookies()
    click("User authentication")
    expect(p.get_by_text("Sign in to HealTest AI", exact=True)).to_be_visible()
    expect(p.locator("input[name=email]")).to_be_focused()
    assert not errors, errors
    print(
        "Browser account, checkout, healing, search, mobile overview and Excel download passed"
    )
    b.close()
