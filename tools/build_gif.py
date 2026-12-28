"""Record examples/demo.gif from docs/demo/ (needs pillow).

    python tools/build_gif.py
"""

from __future__ import annotations

import functools
import io
import os
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def main() -> None:
    server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=ROOT / "docs"))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    frames, times = [], []
    with sync_playwright() as pw:
        exe = os.environ.get("LIS_CHROMIUM")
        b = pw.chromium.launch(executable_path=exe or None, args=["--no-proxy-server"])
        p = b.new_page(viewport={"width": 1240, "height": 848}, color_scheme="dark")
        p.goto(f"http://127.0.0.1:{server.server_port}/demo/")
        p.wait_for_selector("#say h2")

        def shot(ms: int) -> None:
            p.wait_for_timeout(250)
            im = Image.open(io.BytesIO(p.screenshot())).convert("RGB").resize((880, 602), Image.LANCZOS)
            frames.append(im)
            times.append(ms)

        def step(name: str) -> None:
            p.locator("#flow button", has_text=name).first.click()
            p.wait_for_timeout(500)

        def scroll(selector: str, stops: int, last: int) -> None:
            y = p.evaluate("s => document.querySelector(s).getBoundingClientRect().top + scrollY - 130", selector)
            start = p.evaluate("scrollY")
            for i in range(1, stops + 1):
                p.evaluate("y => scrollTo(0, y)", start + (y - start) * i / stops)
                shot(last if i == stops else 90)

        p.select_option("#lang", "bn")
        shot(1800)
        step("Four mock sites"); scroll("#say .cards", 5, 2200)
        step("Surface vs channel"); scroll("#say .chgrid", 5, 2600)
        step("Screenshot"); scroll("#say .out", 4, 1200)
        for lang in ("hi", "ar", "bn-Latn", "en", "bn"):
            p.select_option("#lang", lang)
            p.wait_for_timeout(300)
            shot(1000)
        step("Defense checks"); scroll("#say .out", 3, 3500)
        b.close()
    server.shutdown()
    pal = [f.quantize(128, dither=Image.Dither.NONE) for f in frames]
    out = ROOT / "examples" / "demo.gif"
    pal[0].save(out, save_all=True, append_images=pal[1:], duration=times, loop=0, optimize=True)
    print(f"{len(frames)} frames, {sum(times) / 1000:.0f} s, {out.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
