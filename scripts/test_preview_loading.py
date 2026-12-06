"""Browser regression test for the template editor on a subdirectory deployment."""
import functools
import http.server
import re
import threading
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


class StudioHandler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        if not self.path.startswith("/studio/"):
            self.send_error(404)
            return
        self.path = self.path[len("/studio"):]
        super().do_GET()

    def log_message(self, *args):
        pass


def check_preview(browser, base):
    page = browser.new_page()
    first_template_request = []
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))

    def intercept(route):
        if not route.request.url.startswith(base):
            route.abort()
        elif (urlsplit(route.request.url).path.endswith("/themes/doodle-cream/template.html")
              and not first_template_request):
            first_template_request.append(route)
        else:
            route.continue_()

    page.route("**/*", intercept)
    page.goto(base, wait_until="domcontentloaded")
    page.locator('[name="generation-mode"][value="director"]').check()
    feedback = page.locator(".preview-feedback")
    chapter = page.locator('[data-preview-page="chapter"]')
    retry = feedback.get_by_role("button", name="重新加载")
    expect(feedback).to_contain_text("正在加载")
    expect(chapter).to_be_disabled()
    expect(retry).to_be_visible(timeout=15000)

    first_template_request[0].fulfill(status=404, body="Not found")
    expect(feedback).to_contain_text("加载失败")
    expect(chapter).to_be_disabled()
    retry.click()
    expect(feedback).to_be_hidden()

    for kind in ("chapter", "transition", "comparison", "dialogue", "thinking-choice", "image", "steps"):
        button = page.locator(f'[data-preview-page="{kind}"]')
        button.click()
        expect(button).to_have_attribute("aria-pressed", "true")
        status = page.locator("#page-jump-status").inner_text()
        number = re.search(r"第 (\d+) 页", status)
        assert number, status
        slides = page.frame_locator("#preview-iframe").locator(".slide")
        expect(slides.nth(int(number.group(1)) - 1)).to_have_class(re.compile(r"\bactive\b"))
    assert not errors, errors
    page.close()


def main():
    root = Path(__file__).resolve().parents[1]
    handler = functools.partial(StudioHandler, directory=str(root))
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as playwright:
                chrome = Path("C:/Program Files/Google/Chrome/Application/chrome.exe")
                browser = playwright.chromium.launch(**({"executable_path": str(chrome)} if chrome.exists() else {}))
                check_preview(browser, f"http://127.0.0.1:{server.server_port}/studio/")
                browser.close()
        finally:
            server.shutdown()
    print("Template preview loading, error recovery and page navigation passed.")


if __name__ == "__main__":
    main()
