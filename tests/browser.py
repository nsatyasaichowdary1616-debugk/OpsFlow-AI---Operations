from playwright.sync_api import sync_playwright
import os, tempfile
from pathlib import Path

with sync_playwright() as pw:
    name = os.getenv("TEST_BROWSER", "chromium")
    b = getattr(pw, name).launch(
        **({"executable_path": os.getenv("CHROMIUM")} if name == "chromium" else {})
    )
    page = b.new_page(viewport={"width": 1366, "height": 900})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.set_default_timeout(35000)
    page.goto(os.getenv("BASE_URL", "http://127.0.0.1:8091"))

    def click(n):
        page.get_by_role("button", name=n, exact=True).first.click()

    def settle():
        page.locator(".busy").wait_for(state="hidden")

    page.locator(".steps button").last.wait_for()
    banner = os.getenv("VITE_SHOW_DEMO_BANNER") == "true"
    status = page.locator("header .simulation" if banner else "footer.demo-status")
    status.wait_for()
    assert status.inner_text() == "DEMO / SIMULATED MODE"
    assert page.locator("header .simulation").count() == int(banner)
    page.locator("input[type=file]").first.set_input_files(
        {"name": "invalid.txt", "mimeType": "text/plain", "buffer": b"test"}
    )
    page.locator('.toast.error[role="alert"]').wait_for()
    page.locator(".toast").wait_for(state="hidden")
    page.wait_for_timeout(1800)
    page.screenshot(path=Path(tempfile.gettempdir()) / "ops-overview.png")
    click("Open workbench")
    page.get_by_text("Extracted fields").wait_for()
    page.wait_for_function(
        """() => document.querySelector('img[alt="Source preview"]')?.naturalWidth > 0"""
    )
    page.wait_for_timeout(1500)
    page.screenshot(path=Path(tempfile.gettempdir()) / "desk.png")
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
    page.locator('.toast.success[role="status"]').wait_for()
    click("Approve & Resume Workflow")
    settle()
    page.locator('.toast.success[role="status"]').wait_for()
    assert page.locator(".steps button.done").count() == 11
    click("Run dry-run")
    settle()
    page.locator('.toast.success[role="status"]').wait_for()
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
    page.locator('.toast.success[role="status"]').wait_for()
    assert "Reference mismatch" in page.locator("textarea").input_value()
    click("Overview")
    page.locator("input[type=file]").first.set_input_files("samples/INV-2026-245.pdf")
    click("Open original")
    page.locator(".rejected").wait_for()
    page.get_by_role("complementary").get_by_role(
        "button", name="Reset & Seed Demo Data"
    ).click()
    page.get_by_role("dialog").get_by_role("button", name="Cancel").click()
    assert page.locator(".rejected").is_visible()
    click("Reset & Seed Demo Data")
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
    click("Search documents")
    page.keyboard.press("Escape")
    page.get_by_role("dialog").wait_for(state="hidden")
    click("Search documents")
    page.get_by_label("Search invoice or vendor").fill("INV-2026-243")
    page.keyboard.press("Enter")
    page.get_by_text("Extracted fields").wait_for()
    for width, height in [(1366, 900), (820, 1060), (390, 844)]:
        page.set_viewport_size({"width": width, "height": height})
        for path in [
            "/reviews",
            "/outbox",
            "/analytics",
            "/audit",
            "/documents",
            "/vendors",
            "/rules",
            "/",
        ]:
            page.goto(os.getenv("BASE_URL", "http://127.0.0.1:8091") + path)
            status.wait_for()
            assert page.evaluate("document.body.scrollWidth") <= width, (width, path)
        click("Open workbench")
        page.get_by_text("Extracted fields").wait_for()
        assert page.evaluate("document.body.scrollWidth") <= width, (width, "workbench")
        if width <= 1060:
            click("Open navigation")
        click("Overview")
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.evaluate("document.body.scrollWidth") <= 390
    assert status.is_visible()
    page.wait_for_timeout(1600)
    page.screenshot(path=Path(tempfile.gettempdir()) / "mobile.png")
    page.route(
        "**/api/v1/state", lambda r: r.fulfill(status=503, json={"detail": "offline"})
    )
    page.reload()
    page.get_by_text("Unable to refresh", exact=False).wait_for()
    page.unroute("**/api/v1/state")
    click("Retry")
    status.wait_for()

    def empty(route):
        data = route.fetch().json()
        route.fulfill(json={**data, "documents": [], "logs": [], "vendors": {}})

    page.route("**/api/v1/state", empty)
    page.reload()
    page.get_by_text("No records yet", exact=False).wait_for()
    assert not errors, errors
    offline = b.new_page(offline=True)
    requests = []
    offline.on("request", lambda r: requests.append(r.url))

    offline.set_content(Path("OFFLINE_DEMO.html").read_text(encoding="utf8"))
    assert offline.locator("section").count() == 4 and not requests
    print("Passed browser workflow")
