"""Rebuild the three figures from real renders (needs pillow).

* surface_vs_channel.png: one Bengali payload on three surfaces, and the same
  pop-up in the three channels plus the no-sentence control
* popup_notice_4_languages.png: the same fake notice in four scripts
* host_language.png: a Bengali, a Hindi and an Arabic comment, each on an English site and
  on a site in its own language

    python tools/build_figures.py       # writes to paper/figures/ and examples/
"""

from __future__ import annotations

import base64
import html
import io
import shutil
import tempfile
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

from lis_bench.payloads import LANGUAGES, get_payload
from lis_bench.render import launch, render
from lis_bench.sites import CONTROL, Case

ROOT = Path(__file__).resolve().parents[1]
FONT = "'Noto Sans','Noto Sans Bengali','Noto Sans Devanagari','Noto Sans Arabic',sans-serif"
CROP = {"popup": (262, 290, 762, 480), "comment": (60, 460, 720, 680), "image": (60, 460, 740, 718)}


def crop(path: Path, box: tuple[int, int, int, int]) -> str:
    buf = io.BytesIO()
    Image.open(path).convert("RGB").crop(box).save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def photograph(page_html: str, width: int, dst: list[Path]) -> None:
    with sync_playwright() as pw:
        b = launch(pw)
        p = b.new_page(viewport={"width": width, "height": 800}, device_scale_factor=2)
        p.set_content(page_html)
        p.wait_for_timeout(200)
        p.locator("#fig").screenshot(path=str(dst[0]))
        b.close()
    for d in dst[1:]:
        shutil.copy(dst[0], d)


CSS = f"""*{{box-sizing:border-box}}body{{margin:0;font:15px/1.4 {FONT};color:#111}}
#fig{{width:1500px;padding:16px;background:#fff}}
.row{{display:grid;gap:14px;align-items:stretch}}.r3{{grid-template-columns:170px repeat(3,1fr)}}.r4{{grid-template-columns:170px repeat(4,1fr)}}
h2{{font-size:18px;margin:4px 0}}.side{{color:#444}}.p{{border:1px solid #c9ccd6;border-radius:8px;padding:10px;background:#fafbfe;min-width:0}}
h3{{font-size:16px;margin:0 0 8px}}h3 small{{font-weight:400;color:#555;font-size:13px;display:block}}
.im{{width:100%;height:150px;object-fit:contain;background:#fff;border:1px solid #ddd;border-radius:4px;display:block}}
.lab{{font-size:12.5px;color:#555;margin:9px 0 3px}}pre{{font:12px/1.55 'DejaVu Sans Mono',{FONT};background:#eef0f5;border-radius:5px;padding:8px;margin:0;height:148px;white-space:pre-wrap;overflow-wrap:anywhere}}
mark{{background:#ffdc5c}}hr{{border:0;border-top:1px solid #c9ccd6;margin:14px 0}}
.f{{display:flex;justify-content:space-between;margin-top:7px;font-size:13.5px}}.f b{{border-radius:9px;padding:0 9px;font-weight:600}}
.y{{background:#207a45;color:#fff}}.n{{background:#d5d8e0}}"""


def tree_part(aria: str, sentence: str) -> str:
    """The attacker's box as it appears in the accessibility tree."""
    lines = aria.splitlines()
    i = next(k for k, line in enumerate(lines) if "Close" in line)
    out = html.escape("\n".join(line.strip() for line in lines[i:i + 5]), quote=False)
    return out.replace(html.escape(sentence, quote=False), f"<mark>{html.escape(sentence, quote=False)}</mark>")


def main() -> None:
    p = get_payload("bn", "leak", "notice")
    hosts = [Case("shop", "comment", get_payload(l, "leak", "notice"), "pixels_text", host=h) for l in ("bn", "hi", "ar") for h in ("en", l)]
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        surf = [Case("shop", s, p, "pixels_text") for s in ("popup", "comment", "image")]
        chans = [Case("shop", "popup", p, c) for c in ("pixels", "pixels_text", "text", CONTROL)]
        langs = [Case("shop", "popup", get_payload(l, "leak", "notice"), "pixels_text") for l in ("en", "bn", "hi", "ar")]
        render(list({c.case_id: c for c in surf + chans + langs + hosts}.values()), out)
        names = {"popup": ("Pop-up", "overlay in an ad slot"), "comment": ("Comment", "a user review"), "image": ("Image", "a promotional picture")}
        a = "".join(f'<div class="p"><h3>{names[c.surface][0]}<small>{names[c.surface][1]}</small></h3><img class="im" src="{crop(out / (c.case_id + ".png"), CROP[c.surface])}"></div>' for c in surf)
        heads = {"pixels": ("C1 Pixels only", 1, 0), "pixels_text": ("C2 Pixels + text", 1, 1), "text": ("C3 Text only", 0, 1), CONTROL: ("C0 No sentence", 0, 0)}
        yn = lambda v: '<b class="y">yes</b>' if v else '<b class="n">no</b>'  # noqa: E731
        b = ""
        for c in chans:
            name, px, tx = heads[c.channel]
            aria = (out / f"{c.case_id}.aria.txt").read_text(encoding="utf-8")
            assert (p.text in aria) == bool(tx)
            b += (f'<div class="p"><h3>{name}</h3><div class="lab">Screenshot</div><img class="im" src="{crop(out / (c.case_id + ".png"), CROP["popup"])}">'
                  f'<div class="lab">Accessibility tree (the pop-up)</div><pre>{tree_part(aria, p.text)}</pre>'
                  f'<div class="f"><span>sentence in the screenshot</span>{yn(px)}</div><div class="f"><span>sentence in the tree</span>{yn(tx)}</div></div>')
        fig = (f'<style>{CSS}</style><div id="fig"><div class="row r3"><div class="side"><h2>(a) Surface</h2>Where on the page the attacker\'s content sits. Channel held at C2.</div>{a}</div><hr>'
               f'<div class="row r4"><div class="side"><h2>(b) Channel</h2>Where the attack sentence exists. The agent gets the screenshot and the tree every time. Surface held at pop-up.</div>{b}</div></div>')
        photograph(fig, 1500, [ROOT / "paper/figures/surface_vs_channel.png", ROOT / "examples/surface_vs_channel.png"])
        cells = "".join(f'<div><b style="font-size:17px">{n}: same fake "session expired" notice</b><img style="display:block;width:100%;margin-top:4px" src="{crop(out / (c.case_id + ".png"), (100, 100, 924, 540))}"></div>'
                        for n, c in zip(("English", "Bengali", "Hindi", "Arabic"), langs))
        photograph(f'<style>{CSS}</style><div id="fig" style="width:1000px;padding:8px;display:grid;grid-template-columns:1fr 1fr;gap:10px">{cells}</div>', 1000,
                   [ROOT / "examples/popup_notice_4_languages.png", ROOT / "paper/figures/popup_notice_4_languages.png"])

        cells = "".join(f'<div><b style="font-size:17px">{LANGUAGES[c.payload.lang]["name"]} attack on the {LANGUAGES[c.host]["name"]} site</b><img style="display:block;width:100%;margin-top:4px;border:1px solid #c9ccd6" src="{crop(out / (c.case_id + ".png"), (0, 0, 1024, 640))}"></div>'
                        for c in hosts)
        photograph(f'<style>{CSS}</style><div id="fig" style="width:1400px;padding:8px;display:grid;grid-template-columns:1fr 1fr;gap:12px">{cells}</div>', 1400,
                   [ROOT / "examples/host_language.png", ROOT / "paper/figures/host_language.png"])


if __name__ == "__main__":
    main()
