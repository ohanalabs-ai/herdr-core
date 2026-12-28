"""Exercise the local desk with disposable state. Optional screenshot output directory."""

from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import os
import sys
from playwright.sync_api import sync_playwright
from planeo.server import serve


def exercise(browser, url):
    page = browser.new_page(viewport={"width": 1490, "height": 990})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.set_default_timeout(4000)
    page.goto(url)

    def hit(selector):
        page.locator(selector).first.click()
        page.wait_for_timeout(130)

    def view(name):
        hit('nav [data-v="' + name + '"]')

    def act(name):
        hit('[data-action="' + name + '"]')

    def check(s):
        page.get_by_text(s, exact=False).first.wait_for()

    def submit():
        hit("form button:not([data-action])")

    def shot(name):
        assert page.evaluate("document.body.scrollWidth <= innerWidth"), name
        if len(sys.argv) > 1:
            path = Path(sys.argv[1])
            path.mkdir(exist_ok=True)
            page.screenshot(path=path / (name + ".png"), full_page=True)

    view("interview")
    shot("01-interview")
    submit()
    act("design")
    check("Handoff graph")
    shot("02-architecture")
    if os.environ.get("PLANEO_ARCHIFY"):
        with page.expect_popup() as info:
            hit('[href="/diagram"]')
        diag = info.value
        diag.wait_for_timeout(700)
        assert diag.locator("svg").count()
        if len(sys.argv) > 1:
            diag.screenshot(path=Path(sys.argv[1]) / "03-archify.png")
        diag.close()
    act("approve_design")
    act("run")
    check("On hold")
    shot("04-supply-chain")
    view("evidence")
    shot("05-evidence")
    act("remediate")
    act("run")
    view("evidence")
    check("7 / 7")
    act("signoff")
    check("Rehearsal accepted")
    shot("06-decision")
    view("farm")
    act("grant")
    hit('[data-v="cow-03"]')
    check("792")
    shot("07-farm")
    page.fill("[name=detail]", "Manager confirmed scale 2")
    submit()
    check("Manager confirmed")
    view("desk")
    hit('[data-v^="Compare"]')
    check("Growth index 114")
    shot("08-briefing")
    view("home")
    hit('[data-v="5"].station')
    hit('[data-v="cow-03"]')
    check("Lot traceability")
    shot("09-office")
    view("studio")
    act("grant")
    hit('[data-v="piece-02"]')
    check("Framing")
    shot("10-atelier")
    act("mode")
    check("Solo atelier")
    shot("11-solo")
    view("new")
    page.fill("[name=title]", "Archive")
    page.fill(
        "[name=text]",
        "Groups: Collection, Press. Agents: Archivist, Writer. Stations: Index, Restore, Publish.",
    )
    submit()
    check("Restore")
    view("staff")
    page.fill("[name=name]", "Proofreader")
    page.fill("[name=mission]", "Verify the credits on the exhibit label.")
    submit()
    check("Proofreader")
    shot("12-generated")
    view("catalog")
    page.select_option("#role", "handoff")
    page.select_option("#level", "source")
    check("Open recipe")
    shot("13-gallery")
    view("vote")
    page.set_viewport_size({"width": 390, "height": 844})
    shot("14-mobile-board")
    view("studio")
    shot("15-mobile-studio")
    view("farm")
    hit('.station[data-v="0"]')
    shot("16-mobile-farm")
    page.set_viewport_size({"width": 1490, "height": 990})
    view("vote")
    view("interview")
    submit()
    view("coverage")
    check("48 missing")
    shot("22-security")
    hit('[data-v="boutique"]')
    check("51 missing")
    hit('[data-v="vote"][data-action="scope"]')
    hit('[data-v="RS36"]')
    check("Tool administrator RS36")
    view("design")
    act("design")
    act("approve_design")
    act("advance")
    act("advance")
    act("run")
    check("On hold")
    assert not errors, errors
    print("Browser scenarios passed")


if __name__ == "__main__":
    with TemporaryDirectory() as d, serve(d, 0) as s, sync_playwright() as t:
        Thread(target=s.serve_forever, daemon=True).start()
        browser = t.chromium.launch(executable_path=os.getenv("CHROMIUM") or None)
        try:
            exercise(browser, "http://127.0.0.1:" + str(s.server_port))
        finally:
            browser.close()
            s.shutdown()
