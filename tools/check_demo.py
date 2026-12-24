"""Use the demo page the way a visitor does, in a real Chrome, and compare its numbers with mechfreq's.

    python tools/check_demo.py [--gif docs/img/demo.gif --png docs/img/demo.png]

Builds the site, serves it on this computer and drives a headless Chrome. Needs Chrome or Chromium
(set CHROME to its path if it is not found), `pip install websocket-client`, and Pillow for --gif.
The page fetches Python from cdn.jsdelivr.net, so it also needs the internet.
"""

from __future__ import annotations

import argparse
import base64
import contextlib
import functools
import http.server
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import websocket

REPO = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(REPO), str(REPO / "demo")]

import app
import build

CHROMES = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome",
           "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
           r"C:\Program Files\Google\Chrome\Application\chrome.exe")
ALLOWED = ("https://cdn.jsdelivr.net/pyodide/", "data:", "blob:")

OWN = REPO / "tests/data/a5_outer_race.csv"
OWN_SPEC = """\
shafts = ["shaft"]

[reference]
shaft = "shaft"
rpm = 1797

[bearing.brg]
shaft = "shaft"
geometry = { n = 9, d = 7.94, D = 39.04, contact_deg = 0 }
"""


class Page:
    """One tab of a headless Chrome, over the DevTools protocol."""

    def __init__(self, url: str, profile: str, *flags: str):
        chrome = os.environ.get("CHROME") or next(filter(None, map(shutil.which, CHROMES)), None)
        if chrome is None:
            sys.exit("Chrome not found; set CHROME to its path")
        self.process = subprocess.Popen(
            [chrome, "--headless=new", "--remote-debugging-port=0", "--remote-allow-origins=*", "--no-first-run",
             f"--user-data-dir={profile}", "--hide-scrollbars", *flags, "about:blank"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        port_file = Path(profile) / "DevToolsActivePort"
        port, path = wait(lambda: port_file.exists() and port_file.read_text().split(), "Chrome to start")
        browser = websocket.create_connection(f"ws://127.0.0.1:{port}{path}", timeout=20)

        def first_tab():
            browser.send(json.dumps({"id": 1, "method": "Target.getTargets"}))
            return next((t for t in json.loads(browser.recv())["result"]["targetInfos"] if t["type"] == "page"), None)

        target = wait(first_tab, "a tab")
        browser.close()
        self.ws = websocket.create_connection(f"ws://127.0.0.1:{port}/devtools/page/{target['targetId']}", timeout=20)
        self.last_id = 0
        self.requests: list[tuple[str, str]] = []
        self.problems: list[str] = []
        for domain in ("Page", "Runtime", "DOM"):
            self.call(f"{domain}.enable")
        self.call("Target.setAutoAttach", autoAttach=True, waitForDebuggerOnStart=True, flatten=True)
        self.call("Network.enable")
        self.open(url)

    def send(self, method: str, session: str | None = None, **params) -> int:
        self.last_id += 1
        self.ws.send(json.dumps({"id": self.last_id, "method": method, "params": params}
                                | ({"sessionId": session} if session else {})))
        return self.last_id

    def call(self, method: str, **params) -> dict:
        sent = self.send(method, **params)
        while True:
            message = json.loads(self.ws.recv())
            if message.get("id") == sent:
                if "error" in message:
                    raise RuntimeError(f"{method}: {message['error']}")
                return message["result"]
            self._event(message)

    def _event(self, message: dict) -> None:
        method, params = message.get("method"), message.get("params", {})
        if method == "Target.attachedToTarget":  # the worker: watch its requests from its first one on
            for m in ("Network.enable", "Runtime.enable", "Runtime.runIfWaitingForDebugger"):
                self.send(m, params["sessionId"])
        elif method == "Network.requestWillBeSent":
            self.requests.append((params["request"]["method"], params["request"]["url"]))
        elif method == "Runtime.exceptionThrown":
            self.problems.append(params["exceptionDetails"].get("exception", {}).get("description", str(params)))
        elif method == "Runtime.consoleAPICalled" and params["type"] == "error":
            self.problems.append(str([a.get("value") for a in params["args"]]))

    def js(self, code: str):
        out = self.call("Runtime.evaluate", expression=f"(async () => {{ {code} }})()", awaitPromise=True, returnByValue=True)
        if "exceptionDetails" in out:
            raise RuntimeError(out["exceptionDetails"]["exception"]["description"])
        return out["result"].get("value")

    def open(self, url: str) -> None:
        self.call("Page.navigate", url=url)
        wait(lambda: self.js("return document.body?.dataset.ready !== undefined"), "the page")

    def size(self, width: int, height: int, dark: bool = False, scale: float = 1) -> None:
        self.call("Emulation.setDeviceMetricsOverride", width=width, height=height, deviceScaleFactor=scale, mobile=width < 600)
        self.call("Emulation.setEmulatedMedia", features=[{"name": "prefers-color-scheme", "value": "dark" if dark else "light"}])

    def choose_file(self, path: Path) -> None:
        root = self.call("DOM.getDocument")["root"]["nodeId"]
        node = self.call("DOM.querySelector", nodeId=root, selector="#file")["nodeId"]
        self.call("DOM.setFileInputFiles", nodeId=node, files=[str(path)])
        wait(lambda: self.js(f"return document.querySelector('#own-sub').textContent === {json.dumps(path.name)}"), "the file")

    def fill(self, **values) -> None:
        for name, value in values.items():
            self.js(f"const e = document.getElementById({json.dumps(name)}); e.value = {json.dumps(str(value))};"
                    "e.dispatchEvent(new Event('input', {bubbles: true}));")

    def click(self, selector: str) -> None:
        self.js(f"document.querySelector({json.dumps(selector)}).click()")

    def analyse(self) -> str:
        """Press the button, wait, and return the message under it (empty when it worked)."""
        self.click("#run")
        wait(lambda: self.js("return !document.querySelector('#run').disabled"), "the analysis", 60)
        return self.js("return document.querySelector('#status').textContent")

    def tables(self) -> dict:
        return self.js("""
            const rows = (id) => [...document.querySelectorAll(`#${id} tbody tr`)].map((r) => [...r.cells].map((c) => c.textContent));
            return { peaks: rows("peaks"), all: rows("all"), command: document.querySelector("#command").textContent };""")

    def picture(self) -> bytes:
        return base64.b64decode(self.call("Page.captureScreenshot", format="png")["data"])

    def close(self) -> None:
        with contextlib.suppress(Exception):
            self.call("Browser.close")
        self.ws.close()
        self.process.wait(timeout=20)


def wait(ready, what: str, seconds: float = 30):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        with contextlib.suppress(OSError):
            if value := ready():
                return value
        time.sleep(0.05)
    raise TimeoutError(f"waited {seconds:g} s for {what}")


def expected(result: dict) -> list[list[str]]:
    """The first five columns of the table the page should show for a result of app.run()."""
    return [[p["labels"][0], f"{p['line_hz']:.2f}", f"{p['hz']:.2f}", float(f"{p['amplitude']:.3g}"), f"{p['snr_db']:.1f}"]
            for p in result["peaks"]]


def table_of(tables: dict) -> list[list[str]]:
    return [[*row[:3], float(row[3]), row[4]] for row in tables["peaks"]]


def check(ok: bool, what: str) -> None:
    print(("ok      " if ok else "FAILED  ") + what)
    if not ok:
        check.failed += 1


check.failed = 0


def run_checks(page: Page, site: Path, url: str) -> None:
    ready = json.loads((site / "samples.json").read_text(encoding="utf-8"))["samples"]
    page.size(1280, 1000)
    for s in ready:
        page.click(f"[data-sample={s['name']}]")
        prepared = page.tables()
        check(table_of(prepared) == expected(s["result"]) and len(prepared["all"]) == len(s["result"]["lines"]),
              f"example {s['name']}: the page shows the numbers of the package")
        message = page.analyse()
        check(message == "" and page.tables()["peaks"] == prepared["peaks"],
              f"example {s['name']}: Python in the browser gives the same table {message}")

    page.choose_file(OWN)
    check(page.js("return ['n', 'd', 'D', 'rpm', 'lo', 'hi'].every((id) => document.getElementById(id).value === '')"),
          "own file: nothing of the example is left in the form")
    check("press Analyse" in page.js("return document.querySelector('#reading').textContent"), "own file: the page says what to do next")
    page.fill(n="09", d=7.94, D=39.04, rpm=1797)
    message = page.analyse()
    result = app.run(OWN_SPEC, OWN, ["--envelope"])
    shown = page.tables()
    check(message == "" and table_of(shown) == expected(result) and result["peaks"][0]["labels"][0] == "brg 1xBPFO",
          f"own file: {len(result['peaks'])} peaks as in the package {message}")
    check(shown["command"] == f"mechfreq annotate machine.toml {OWN.name} --envelope", f"own file: {shown['command']}")

    with tempfile.TemporaryDirectory() as tmp:
        table = Path(tmp) / "Messung 1.txt"
        rows = OWN.read_text().split()[1:]
        table.write_text("Zeit;a\n" + "\n".join(r.replace(",", ";").replace(".", ",") for r in rows))
        page.choose_file(table)
        message = page.analyse()
        check(message == "" and page.tables()["peaks"] == shown["peaks"], f"decimal commas and semicolons: same result {message}")

        bad = Path(tmp) / "notes.csv"
        bad.write_text("hello\nworld\n")
        page.choose_file(bad)
        message = page.analyse()
        check("notes.csv" in message and "Traceback" not in message, f"a file without numbers: {message}")

    page.choose_file(REPO / "examples/hust_healthy.mat")
    message = page.analyse()
    check("--fs" in message and "Sample rate" in message, f".mat without a sample rate: {message}")
    page.click("[data-mode=toml]")
    page.fill(toml=OWN_SPEC.replace("contact_deg", "contact"), fs=51200, rpm=1495.8)
    message = page.analyse()
    check(message.startswith("machine.toml: bearing.brg"), f"typo in the machine file: {message}")

    for width, dark in ((1280, False), (768, True), (375, False)):
        page.size(width, 800, dark)
        for lang in ("en", "zh"):
            page.open(f"{url}?lang={lang}")
            page.click("[data-sample=conveyor]")
            overflow = page.js("return document.documentElement.scrollWidth - document.documentElement.clientWidth")
            untranslated = page.js("return [...document.querySelectorAll('[data-t]')].filter((e) => !e.textContent.trim()).map((e) => e.dataset.t)")
            check(overflow == 0 and not untranslated, f"{width} px, {lang}: fits the screen, no text missing {untranslated or ''}")

    strange = [r for r in page.requests if r[0] != "GET" or not r[1].startswith((url, *ALLOWED))]
    check(not strange and any("pyodide" in u for _, u in page.requests),
          f"{len(page.requests)} requests, all to read the site and Python; nothing is sent {strange or ''}")
    check(not page.problems, f"no errors in the console {page.problems or ''}")


def record(page: Page, url: str, lang: str, gif: Path | None, png: Path | None) -> None:
    """A short film of the page: the three examples, a zoom, then a file of one's own."""
    from PIL import Image

    page.size(1100, 690, scale=2)
    page.open(f"{url}?lang={lang}")
    page.js("""
        document.querySelector('header').style.paddingTop = '10px';
        document.querySelector('h1').style.margin = '10px 0 4px';
        document.querySelector('.lead').style.display = 'none';
        document.querySelector('.recordings').style.marginTop = '14px';""")
    if png:
        png.write_bytes(page.picture())
    if not gif:
        return
    page.size(1100, 690)
    page.js("""
        const dot = document.createElement('div');
        dot.id = 'hand';
        dot.style = 'position:fixed;left:560px;top:420px;width:22px;height:22px;margin:-11px;border-radius:50%;'
          + 'background:rgba(25,25,25,.35);border:2px solid #fff;z-index:9;pointer-events:none';
        document.body.append(dot);""")
    frames: list[tuple[Image.Image, int]] = []
    hand = [560.0, 420.0]

    def shot(ms: int) -> None:
        frames.append((Image.open(io.BytesIO(page.picture())).convert("RGB"), ms))

    def go(x: float, y: float, steps: int = 6, drag: bool = False) -> None:
        x0, y0 = hand
        for k in range(1, steps + 1):
            hand[:] = [x0 + (x - x0) * k / steps, y0 + (y - y0) * k / steps]
            page.js(f"const h = document.getElementById('hand'); h.style.left = '{hand[0]}px'; h.style.top = '{hand[1]}px'")
            if drag:
                page.call("Input.dispatchMouseEvent", type="mouseMoved", x=hand[0], y=hand[1], button="left", buttons=1)
            shot(60)

    def to(selector: str) -> None:
        go(*page.js(f"const r = document.querySelector({json.dumps(selector)}).getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]"))

    shot(2600)
    to("[data-sample=healthy]")
    page.click("[data-sample=healthy]")
    shot(2800)
    to("[data-sample=conveyor]")
    page.click("[data-sample=conveyor]")
    shot(1600)
    left, top, width = page.js("const r = document.querySelector('#plot svg').getBoundingClientRect(); return [r.x, r.y, r.width]")
    go(left + 0.07 * width, top + 150)
    page.call("Input.dispatchMouseEvent", type="mousePressed", x=hand[0], y=hand[1], button="left", buttons=1, clickCount=1)
    go(left + 0.42 * width, top + 150, steps=8, drag=True)
    page.call("Input.dispatchMouseEvent", type="mouseReleased", x=hand[0], y=hand[1], button="left", clickCount=1)
    shot(1900)
    to("#drop")
    page.choose_file(OWN)
    shot(900)
    for name, value in (("n", 9), ("d", 7.94), ("D", 39.04), ("rpm", 1797)):
        page.fill(**{name: value})
        shot(260)
    page.analyse()
    page.js("scrollTo(0, 0)")
    shot(3400)

    small = [im.resize((880, round(im.height * 880 / im.width)), Image.Resampling.LANCZOS) for im, _ in frames]
    accents = ("#f47230", "#257de0", "#1b64be", "#ffffff", "#f5f6f7")
    strip = Image.new("RGB", (880, small[0].height * 4 + 100 * len(accents)))
    for k, i in enumerate((0, len(small) // 3, len(small) // 2, -1)):
        strip.paste(small[i], (0, k * small[0].height))
    for k, colour in enumerate(accents):  # the orange dots are too small to get into the palette by themselves
        strip.paste(colour, (0, small[0].height * 4 + 100 * k, 880, small[0].height * 4 + 100 * (k + 1)))
    palette = strip.quantize(96, method=Image.Quantize.MEDIANCUT)
    paletted = [im.quantize(palette=palette, dither=Image.Dither.NONE) for im in small]
    paletted[0].save(gif, save_all=True, append_images=paletted[1:], duration=[ms for _, ms in frames], loop=0, optimize=True)
    print(f"wrote {gif}, {gif.stat().st_size / 1e6:.2f} MB, {sum(ms for _, ms in frames) / 1000:.1f} s")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--gif", type=Path, help="also record a short film of the page")
    parser.add_argument("--png", type=Path, help="also save a picture of the page")
    parser.add_argument("--lang", choices=("en", "zh"), default="en", help="language of the film and picture")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        site = Path(tmp) / "site"
        build.build(site)

        class Quiet(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *_):
                pass

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=site))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{server.server_port}/"
        page = Page(f"{url}?lang=en", str(Path(tmp) / "profile"))
        try:
            run_checks(page, site, url)
            if args.gif or args.png:
                record(page, url, args.lang, args.gif, args.png)
        finally:
            page.close()
            server.shutdown()
    print("all checks passed" if not check.failed else f"{check.failed} checks FAILED")
    return 1 if check.failed else 0


if __name__ == "__main__":
    sys.exit(main())
