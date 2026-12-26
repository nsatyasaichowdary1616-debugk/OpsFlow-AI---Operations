from playwright.sync_api import sync_playwright
import os

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"), args=["--no-sandbox"])
    page = b.new_page(viewport={"width": 1366, "height": 900})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.set_default_timeout(12000)
    page.goto(os.getenv("BASE_URL", "http://127.0.0.1:8091"))

    def click(n):
        page.get_by_role("button", name=n, exact=True).first.click()

    def settle():
        page.locator(".busy").wait_for(state="hidden")

    page.locator(".steps button").last.wait_for()
    page.get_by_text("DEMO / SIMULATED MODE", exact=True).wait_for()
    page.wait_for_timeout(1800)
    page.screenshot(path="overview.png")
    click("Open workbench")
    page.get_by_text("Extracted fields").wait_for()
    page.wait_for_function(
        """() => document.querySelector('img[alt="Source preview"]')?.naturalWidth > 0"""
    )
    page.wait_for_timeout(1500)
    page.screenshot(path="/tmp/desk.png")
    click("Overview")
    click("Simulate Email Drop")
    settle()
    page.locator("tbody tr").first.click()
    click("Edit Fields")
    page.locator("[aria-label=subtotal]").fill("0.10")
    page.locator("[aria-label=tax]").fill("0.20")
    assert (
        "₹0.30" in page.inner_text(".field:last-of-type")
        if page.locator(".field:last-of-type").count()
        else "₹0.30" in page.inner_text("body")
    )
    click("Save fields")
    settle()
    click("Replay")
    settle()
    click("Approve & Resume Workflow")
    settle()
    assert page.locator(".steps button.done").count() == 11
    click("Run dry-run")
    settle()
    click("Dry-run")
    click("Simulate send")
    settle()
    assert "Simulated send" in page.inner_text("body")
    click("Overview")
    page.locator("input[type=file]").first.set_input_files("samples/INV-2026-245.pdf")
    page.get_by_text("Sample fixture · invoice").wait_for()
    click("Reject Invoice")
    page.get_by_placeholder("Reason for rejection").fill("Reference mismatch")
    click("Confirm rejection")
    settle()
    assert "Reference mismatch" in page.locator("textarea").input_value()
    click("Overview")
    page.locator("input[type=file]").first.set_input_files("samples/INV-2026-245.pdf")
    click("Open original")
    page.locator(".rejected").wait_for()
    page.get_by_role("complementary").get_by_role(
        "button", name="Reset & Seed Demo Data"
    ).click()
    page.locator(".dialog button.primary").click()
    settle()
    for n in ("Analytics", "Execution logs", "Rules", "Vendors", "Outbox", "Overview"):
        click(n)
    click("Execution logs")
    page.get_by_label("Log filter").select_option("issues")
    page.get_by_label("Search logs").fill("INV-2026-243")
    page.locator(".runs summary").first.click()
    assert "correlation_id" in page.inner_text(".runs details[open]")
    click("Filter trace")
    click("Replay current revision")
    settle()
    page.get_by_text("Checks replayed", exact=True).first.wait_for()
    click("Analytics")
    page.get_by_label("Intake source").select_option("Email")
    assert page.locator(".chart").count() == 4
    click("Overview")
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.evaluate("document.body.scrollWidth") <= 390
    assert page.locator(".simulation").is_visible()
    page.wait_for_timeout(1600)
    page.screenshot(path="/tmp/mobile.png")
    assert not errors, errors
    print("Passed browser workflow")
