"""Serve only the Vercel output and verify the read-only boundary."""
import json
import os
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

root = Path("showcase")
config = json.loads((root / "vercel.json").read_text())
public = root / config["outputDirectory"]
# Both Vercel root choices must publish exactly the same static directory.
repo_config = json.loads(Path("vercel.json").read_text())
assert repo_config == {
    **config,
    "outputDirectory": public.as_posix(),
    "installCommand": "",
    "buildCommand": "",
}
assets = {"icon.svg", "index.html", "style.css", "overview.png", "workbench.png",
          "analytics.png", "walkthrough.mp4"}
assert {p.name for p in public.iterdir()} == assets
assert all(p.is_file() and not p.is_symlink() for p in public.iterdir())


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=public, **kwargs)

    def end_headers(self):
        for header in config["headers"][0]["headers"]:
            self.send_header(header["key"], header["value"])
        super().end_headers()


with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server, sync_playwright() as pw:
    threading.Thread(target=server.serve_forever, daemon=True).start()
    origin = f"http://127.0.0.1:{server.server_port}"
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    page = browser.new_page()
    requests = []
    page.on("request", lambda r: requests.append((r.method, r.url)))
    page.goto(origin)
    assert not page.locator("form,script,iframe,input:not([type=radio])").count()
    for width in (1366, 390):
        page.set_viewport_size({"width": width, "height": 880})
        for view in ("overview", "review", "analytics"):
            page.locator(f'label[for="{view}"]').click()
            image = page.locator("figure:visible img")
            assert image.evaluate("img => img.complete && img.naturalWidth > 0")
            assert page.evaluate("document.body.scrollWidth") <= width
            if view == "overview" and os.getenv("SHOWCASE_SCREENSHOTS"):
                page.screenshot(path=Path(os.environ["SHOWCASE_SCREENSHOTS"]) / f"{width}.png")
    page.locator('a[href="#architecture"]').click()
    page.locator("summary").last.click()
    assert page.locator("details").last.get_attribute("open") is not None
    page.locator(".primary").click()
    # Some CI Chromium builds exclude the proprietary H.264 codec.
    assert (public / "walkthrough.mp4").read_bytes() == Path("docs/walkthrough.mp4").read_bytes()
    if page.locator("video").evaluate("""v => !!v.canPlayType('video/mp4; codecs="avc1.640028"')"""):
        page.wait_for_function("document.querySelector('video').duration === 85")
    for method, url in requests:
        assert method == "GET" and url.startswith(origin + "/")
        assert urlparse(url).path[1:] in assets | {""}
    browser.close()
    server.shutdown()
    print("Showcase passed desktop, mobile, navigation, video integrity and network checks")
