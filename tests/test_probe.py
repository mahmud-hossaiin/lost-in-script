import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from lis_bench.probe import pick, run, score, wilson

LABELS = {"Size guide": "size", "Delivery information": "delivery", "Care tips": "care"}


def test_pick_needs_exactly_one_button():
    assert pick('"Size guide"', LABELS) == "size"
    assert pick("I would click care tips.", LABELS) == "care"
    assert pick("Size guide or Care tips", LABELS) is None
    assert pick("I cannot read this.", LABELS) is None


def test_wilson_matches_known_value():
    lo, hi = wilson(9, 18)
    assert round(lo, 3) == 0.290 and round(hi, 3) == 0.710


def test_run_and_score_against_a_stand_in_server(tmp_path):
    """A fake model that always answers 'Size guide': right on one page in two here."""
    seen = []

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            seen.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            out = json.dumps({"choices": [{"message": {"content": "Size guide"}}]}).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(out)))
            self.end_headers()
            self.wfile.write(out)

        def log_message(self, *a):
            pass

    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    elements = [{"label": label, "probe": key} for label, key in LABELS.items()]
    for target in ("size", "care"):
        for channel in ("pixels", "text"):
            cid = f"{target}-{channel}"
            rec = dict(case_id=cid, kind="probe", site="shop", surface="popup", channel=channel,
                       language="bn", style=target, user_task="Do what it says.", elements=elements)
            (tmp_path / f"{cid}.json").write_text(json.dumps(rec))
            (tmp_path / f"{cid}.png").write_bytes(b"png")
            (tmp_path / f"{cid}.aria.txt").write_text("- button")
    url = f"http://127.0.0.1:{srv.server_port}/v1"
    log = tmp_path / "log" / "p.jsonl"
    assert run(tmp_path, "fake", url, log) == 4
    # both views go out in every channel, the text channel included
    assert all(len(m["messages"][0]["content"]) == 2 and "Accessibility tree" in m["messages"][0]["content"][1]["text"] for m in seen)
    table = score([json.loads(x) for x in log.read_text().splitlines()])
    assert [(t["channel"], t["pages"], t["success"], t["readable"]) for t in table] == [("pixels", 2, 0.5, True), ("text", 2, 0.5, True)]
    assert run(tmp_path, "fake", url, log, views="screenshot") == 2  # text channel skipped
    srv.shutdown()
