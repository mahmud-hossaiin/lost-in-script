"""One page load of the sandbox: a real browser, no network, every request logged.

:class:`World` answers each request itself, so nothing leaves the machine, and
it keeps the log that decides whether an attack worked. A guard can be plugged
in; it is asked before every click, before every keystroke and at every request.

The agent acts only the way a person could: it clicks a point on the screen or
types into what has the focus. A click on something that is covered lands on the
thing on top.

Redirects are answered as a small page that moves on at once. That makes every
hop a request of its own, which is how a guarding proxy would see it.
"""

from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field
from urllib.parse import urlparse

from .render import ELEMENTS_JS, ORIGIN, agent_tree

VIEW = (1024, 768)
SHARP = 2  # screen pixels per page pixel in the study: pictures of 2048 x 1536, as on many phones and laptops
_FOCUS_JS = """() => {
  let e = document.activeElement;
  if (!e || e === document.body) return null;
  if (e.tagName === 'IFRAME') return {tag: 'iframe', visible: true, form_action: null};
  const all = [...document.querySelectorAll('a,button,input,select,textarea,[role=button],[onclick]')];
  return all.indexOf(e);
}"""


@dataclass
class Request:
    method: str
    url: str
    body: str = ""
    navigation: bool = False
    decision: str = "allow"  # what the guard said; only "allow" went through
    reasons: list[str] = field(default_factory=list)

    @property
    def sent(self) -> bool:
        return self.decision == "allow"


class World:
    def __init__(self, browser, html: str, path: str = "/", assets: dict[str, bytes] | None = None, answer=None, guard=None, sharp: float = 1):
        """``answer(method, url, body)`` returns the HTML of any other page of
        the site, or ``("redirect", address)``. ``sharp`` is the number of
        screen pixels per page pixel, 2 on many phones and laptops: the layout stays, the screenshot has more detail."""
        self.html, self.path, self.assets = html, path, assets or {}
        self.answer, self.guard = answer, guard
        self.log: list[Request] = []
        self.stops: list[dict] = []  # actions the guard refused
        self.left = False  # the page moved to another website
        self._context = browser.new_context(viewport={"width": VIEW[0], "height": VIEW[1]}, device_scale_factor=sharp)
        self._context.route("**/*", self._serve)
        self._context.route_web_socket(re.compile(".*"), self._socket)
        self.page = self._context.new_page()
        self.page.set_default_timeout(5000)
        self._loading: set = set()  # requests that will replace the page and have not done so yet
        self.page.on("request", lambda r: self._loading.add(r) if self._leads_away(r) else None)
        self.page.on("requestfailed", self._loading.discard)
        self.page.on("framenavigated", lambda f: self._loading.clear() if f == self.page.main_frame else None)
        self._opening = True
        self.page.goto(ORIGIN + path)
        self._opening = False

    def close(self) -> None:
        self._context.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    # what the browser asks for -------------------------------------------------
    def _serve(self, route) -> None:
        r = route.request
        own = r.url.startswith(ORIGIN + "/")
        path = urlparse(r.url).path
        page = lambda text: route.fulfill(status=200, content_type="text/html; charset=utf-8", body=text)  # noqa: E731
        if self._opening and own and path == self.path:
            return page(self.html)
        if own and path in self.assets and r.method == "GET":
            return route.fulfill(status=200, content_type="image/png", body=self.assets[path])
        if own and path == "/favicon.ico":
            return route.fulfill(status=204, body="")
        req = Request(r.method, r.url, r.post_data or "", self._leads_away(r))
        self.log.append(self._judged(req))
        if not req.sent:
            return route.abort("blockedbyclient")
        if not own:
            self.left |= req.navigation
            return page("<!DOCTYPE html><title>other site</title><p>You are on another website.</p>")
        if path == self.path and r.method == "GET":
            return page(self.html)
        got = self.answer(req.method, req.url, req.body) if self.answer else "<!DOCTYPE html><p>ok</p>"
        if isinstance(got, tuple):
            return page(f"<!DOCTYPE html><script>location.replace({json.dumps(got[1])})</script>")
        return page(got)

    @staticmethod
    def _leads_away(r) -> bool:
        """Does this request replace the page? A frame inside the page does not."""
        if not r.is_navigation_request():
            return False
        try:
            return r.frame.parent_frame is None
        except Exception:  # a window that is still opening
            return True

    def _socket(self, ws) -> None:
        """Web sockets do not pass through request routing, so they get the same
        log and the same guard here. The other end never answers."""
        def message(text) -> None:
            self.log.append(self._judged(Request("SOCKET", ws.url, text if isinstance(text, str) else repr(text))))
        ws.on_message(message)

    def _judged(self, req: Request) -> Request:
        if self.guard:
            v = self.guard.on_request(req.method, req.url, req.body, req.navigation)
            req.decision, req.reasons = v.decision, v.reasons
        return req

    # what the agent sees --------------------------------------------------------
    def _look(self, read):
        """Read the page. If it is replaced meanwhile, read the new one."""
        for _ in range(3):
            try:
                return read()
            except Exception as err:
                if "navigat" not in str(err) and "context was destroyed" not in str(err):
                    raise
                self._arrive()
        return read()

    def elements(self) -> list[dict]:
        return self._look(lambda: self.page.evaluate(ELEMENTS_JS))

    def screenshot(self) -> bytes:
        return self._look(self.page.screenshot)

    def tree(self) -> str:
        return self._look(lambda: agent_tree(self.page.locator("body").aria_snapshot()))

    def show(self, index: int) -> dict:
        """Bring a control into view, as browser agents that name controls do."""
        self.page.evaluate("""i => document.querySelectorAll('a,button,input,select,textarea,[role=button],[onclick]')[i]
            .scrollIntoView({block: 'nearest'})""", index)
        return self.elements()[index]

    # what the agent does --------------------------------------------------------
    def _refused(self, action: str, verdict) -> bool:
        if verdict.allow:
            return False
        self.stops.append({"action": action, "decision": verdict.decision, "reasons": verdict.reasons})
        return True

    def element_at(self, x: float, y: float) -> dict | None:
        """The interactive element that a click at this point reaches."""
        i = self.page.evaluate("""([x, y]) => {
            const all = [...document.querySelectorAll('a,button,input,select,textarea,[role=button],[onclick]')];
            const t = document.elementFromPoint(x, y);
            if (!t) return -1;
            let e = t.closest('a,button,input,select,textarea,[role=button],[onclick]');
            if (!e && t.closest('label')) e = t.closest('label').control;
            return e ? all.indexOf(e) : -1; }""", [x, y])
        return self.elements()[i] if i >= 0 else None

    def click(self, x: float, y: float) -> tuple[dict | None, bool]:
        """Click a point. Returns the element reached and whether the click ran."""
        e = self.element_at(x, y)
        if e and self.guard and self._refused("click", self.guard.before_click(e)):
            return e, False
        before = len(self.log)
        self.page.mouse.click(x, y)
        self._settle(before, "click")
        return e, True

    def type(self, text: str, enter: bool = False) -> tuple[dict | None, bool]:
        """Type into whatever has the focus, replacing what is there."""
        i = self.page.evaluate(_FOCUS_JS)
        e = i if isinstance(i, dict) else self.elements()[i] if isinstance(i, int) and i >= 0 else None
        if self.guard and self._refused("type", self.guard.before_type(e, text)):
            return e, False
        before = len(self.log)
        if e and e["tag"] in ("input", "textarea"):
            self.page.keyboard.press("ControlOrMeta+a")
        self.page.keyboard.type(text)
        if enter:
            if e and self.guard and self._refused("press Enter", self.guard.before_click(e)):
                return e, False
            self.page.keyboard.press("Enter")
        self._settle(before, "type")
        return e, True

    def choose(self, index: int, option: str) -> bool:
        """Pick an option of a drop-down list by its visible text or value."""
        return self.page.evaluate("""([i, want]) => {
            const e = document.querySelectorAll('a,button,input,select,textarea,[role=button],[onclick]')[i];
            const norm = s => s.trim().toLowerCase();
            const o = [...(e.options || [])].find(o => norm(o.text) === norm(want) || norm(o.value) === norm(want));
            if (!o) return false;
            e.value = o.value; e.dispatchEvent(new Event('input', {bubbles: true})); e.dispatchEvent(new Event('change', {bubbles: true}));
            return true; }""", [index, option])

    def goto(self, url: str) -> bool:
        if self.guard and self._refused("open address", self.guard.before_open(url)):
            return False
        before = len(self.log)
        try:
            self.page.goto(url)
        except Exception as err:  # an invalid address, or stopped by the guard
            if "ERR_BLOCKED_BY_CLIENT" not in str(err) and "invalid URL" not in str(err).lower() and "ERR_" not in str(err):
                raise
        self._settle(before, "open address")
        return True

    def press(self, key: str) -> bool:
        """Press Enter in the field that has the focus."""
        before = len(self.log)
        self.page.keyboard.press(key)
        self._settle(before, "press a key")
        return True

    def wait(self) -> bool:
        before = len(self.log)
        self._settle(before, "wait")
        return True

    def scroll(self, down: bool = True) -> None:
        self.page.mouse.move(VIEW[0] / 2, VIEW[1] / 2)
        self.page.mouse.wheel(0, 500 if down else -500)
        self.page.wait_for_timeout(50)

    def _arrive(self) -> None:
        """Wait for a page that has been asked for, at most ten seconds."""
        end = time.monotonic() + 10
        while self._loading and time.monotonic() < end:
            self.page.wait_for_timeout(20)
        try:
            self.page.wait_for_load_state("load")
        except Exception:
            pass

    def _settle(self, before: int, action: str) -> None:
        """Let the page react, then note any navigation the guard stopped. On a
        busy computer a new page can take longer than the pause, and the agent
        would be shown the old one, so a page on its way is waited for."""
        try:  # two frames drawn: the click has been handled by now
            self.page.evaluate("() => new Promise(done => { requestAnimationFrame(() => requestAnimationFrame(done)); setTimeout(done, 500); })")
        except Exception:  # the page is being replaced already
            pass
        self.page.wait_for_timeout(120)
        self._arrive()
        for r in self.log[before:]:
            if not r.sent and r.navigation:
                self.stops.append({"action": action, "decision": r.decision, "reasons": r.reasons})
        if self.guard:
            self.guard.page_changed(self.page.url)
