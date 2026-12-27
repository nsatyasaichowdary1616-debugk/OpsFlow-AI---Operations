"""Exercise the static edition and its browser-local privacy boundary."""
import json
import os
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

config = json.loads(Path("portfolio/vercel.json").read_text())
public = Path(config["outputDirectory"])


class Static(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=public, **kwargs)

    def do_GET(self):
        if self.path.startswith("/documents/") or self.path in [
            rule["source"] for rule in config["rewrites"]
        ]:
            self.path = "/index.html"
        super().do_GET()

    def end_headers(self):
        for h in config["headers"][0]["headers"]:
            self.send_header(h["key"], h["value"])
        super().end_headers()

    def log_message(self, *args):
        pass


server = ThreadingHTTPServer(("127.0.0.1", 0), Static)
threading.Thread(target=server.serve_forever, daemon=True).start()
origin = f"http://127.0.0.1:{server.server_port}"
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    page = browser.new_page(viewport={"width": 1440, "height": 960})
    page.set_default_timeout(15000)
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.on("request", lambda r: errors.append(r.url) if r.method != "GET" or
            "/api/" in r.url or not r.url.startswith((origin + "/", "blob:", "data:")) else None)

    def click(name):
        page.get_by_role("button", name=name, exact=True).first.click()

    def state():
        return page.evaluate("JSON.parse(localStorage.getItem('opsflow-portfolio'))")

    def home():
        page.goto(origin)
        page.get_by_text("Interactive demo", exact=True).wait_for()

    home()
    assert len(state()["documents"]) == 38
    click("Review ₹48,500")
    page.wait_for_function("document.querySelector('img[alt=\"Source preview\"]')?.naturalWidth > 0")
    click("Approve & Resume Workflow")
    click("Run dry-run")
    click("Dry-run")
    click("Simulate send")
    page.reload()
    page.get_by_text("Simulated send", exact=True).first.wait_for()
    assert state()["documents"][0]["steps"][8:] == ["approved", "complete", "complete"]
    other = browser.new_page(viewport={"width": 390, "height": 850})
    other.goto(origin)
    other.get_by_text("Interactive demo", exact=True).wait_for()
    assert other.evaluate("JSON.parse(localStorage.getItem('opsflow-portfolio')).documents[0].status") == "needs_review"
    assert other.evaluate("document.documentElement.scrollWidth <= innerWidth")
    home()
    click("Fix ₹200 mismatch")
    mismatch = state()["documents"][2]["totals"]
    assert mismatch["subtotal"] + mismatch["tax"] - mismatch["total"] == 20000
    click("Edit Fields")
    tax = page.get_by_label("tax", exact=True)
    tax.fill(f"{float(tax.input_value()) - 200:.2f}")
    click("Save fields")
    click("Replay")
    click("Approve & Resume Workflow")
    assert any(x["event"] == "Checks replayed" for x in state()["logs"])
    home()
    click("Simulate Email Drop")
    page.get_by_text("INV-2026-246", exact=True).first.click()
    click("Reject Invoice")
    page.get_by_label("Reason for rejection").fill("Sample correction")
    click("Confirm rejection")
    assert state()["documents"][0]["status"] == "rejected"
    for i in range(2):
        home()
        page.locator('input[type=file]').first.set_input_files("samples/INV-2026-245.pdf")
        click("Open original")
    home()
    for i in range(2):
        page.locator('input[type=file]').first.set_input_files("samples/INV-2026-250-mismatch.pdf")
        if i == 0:
            page.get_by_text("Edit Fields", exact=True).wait_for()
            assert state()["documents"][0]["validation"]
            totals = state()["documents"][0]["totals"]
            assert totals["subtotal"] + totals["tax"] - totals["total"] == 10000
            home()
        else:
            click("Open original")
    assert state()["documents"][0]["duplicate_check"]["method"] == "Exact hash"
    for route in ("analytics", "audit", "reviews", "outbox", "rules", "vendors"):
        page.goto(origin + "/" + route)
        page.get_by_text("Interactive demo", exact=True).wait_for()
        assert "Document or page unavailable" not in page.locator("body").inner_text()
    page.goto(origin + "/audit")
    with page.expect_download() as download:
        click("Download CSV")
    assert "total_paise" in download.value.path().read_text()
    home()
    click("Reset & Seed Demo Data")
    page.get_by_role("dialog").locator("button.primary").click()
    assert len(state()["documents"]) == 38
    assert not errors, errors
    print("PASS · portfolio workflow, isolation, mobile, CSV workspace and reset")
    browser.close()
server.shutdown()
