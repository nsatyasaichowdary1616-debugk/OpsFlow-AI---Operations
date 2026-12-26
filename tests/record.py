"""Called only by smoke.py with a temporary, synthetic data directory."""

import os, subprocess, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    size = {"width": 1440, "height": 960}
    preflight = os.getenv("PREFLIGHT") == "1"
    page = (
        b.new_page(viewport=size)
        if preflight
        else b.new_page(viewport=size, record_video_dir=folder, record_video_size=size)
    )
    page.set_default_timeout(60000)
    page.goto(os.environ["BASE_URL"])

    def hold(t):
        page.wait_for_timeout(200 if preflight else t * 1000)

    def click(label):
        target = page.get_by_role("button", name=label, exact=True).first
        target.hover()
        hold(0.32)
        target.click()
        page.locator(".busy").wait_for(state="hidden")

    def upload():
        page.locator("input[type=file]").first.set_input_files(
            "samples/eval/services.pdf"
        )
        page.get_by_text("Extracted fields").wait_for()
        page.wait_for_function(
            "() => document.querySelector('img[alt=\"Source preview\"]')?.naturalWidth>0"
        )

    page.locator(".steps button").last.wait_for()
    hold(4)
    page.screenshot(path="overview.png")
    click("Open workbench")
    hold(4)
    click("Overview")
    click("Upload Invoice")
    hold(2)
    page.locator(".dialog input[type=file]").set_input_files(
        "samples/eval/services.pdf"
    )
    page.get_by_text("Text parser · invoice").wait_for()
    hold(6)
    page.screenshot(path="docs/extracted.png")
    click("Overview")
    upload()
    page.get_by_text("Open original").wait_for()
    hold(5)
    click("Open original")
    hold(3)
    click("Approve & Resume Workflow")
    assert page.locator(".steps button.done").count() == 11
    hold(4)
    page.get_by_role(
        "button", name="Run dry-run", exact=True
    ).scroll_into_view_if_needed()
    hold(3)
    click("Run dry-run")
    hold(2)
    click("Dry-run")
    hold(1)
    click("Simulate send")
    page.get_by_text("Simulated send", exact=True).first.wait_for()
    hold(4)
    click("Execution logs")
    page.get_by_label("Log filter").select_option("issues")
    page.get_by_label("Search logs").fill("INV-2026-243")
    page.locator(".runs summary").first.click()
    hold(5)
    click("Inspect run")
    hold(3)
    click("Edit Fields")
    tax = page.locator("[aria-label=tax]")
    tax.fill("4950.00")
    hold(3)
    click("Save fields")
    page.get_by_text("Validation passed", exact=False).first.wait_for()
    hold(2)
    click("Replay")
    hold(3)
    click("Execution logs")
    page.get_by_label("Search logs").fill("INV-2026-243")
    page.locator(".runs summary").first.click()
    click("Filter trace")
    hold(4)
    click("Analytics")
    page.get_by_text("System health", exact=True).wait_for()
    hold(5)
    page.screenshot(path="docs/analytics.png")
    if preflight:
        raise SystemExit(0)
    video = page.video
    page.context.close()
    b.close()
    src = video.path()
    seconds = float(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "csv=p=0",
                src,
            ]
        )
    )
    subprocess.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-i",
            src,
            "-an",
            "-vf",
            f"setpts={85 / seconds}*PTS,fps=24",
            "-c:v",
            "libx264",
            "-threads",
            "2",
            "-preset",
            "veryfast",
            "-crf",
            "19",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            "docs/walkthrough.mp4",
        ],
        check=True,
    )
