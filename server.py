"""Prototype server: static frontend + JSON API.

  GET  /api/scorecard  -> results/scorecard.json (built by run_backtest.py)
  GET  /api/flashpoint -> results/flashpoint_scorecard.json (built by flashpoint_score.py)
  POST /api/ask        -> {town, question, mode: "cold"|"pulse", poll_yes_pct?}

Pulse mode runs the same method the backtest scored: a raw AI panel for EVERY town on the
question, then shifts the chosen town by (real county poll - vote-weighted AI county average).
That is ~32 small Claude calls per question (cached, so asking again is free).

Run: python3 server.py [port]   (default 8000)
"""
import csv
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from townai import engine, fp_live
from run_backtest import trust_label

ROOT = Path(__file__).parent
SCORECARD = json.loads((ROOT / "results/scorecard.json").read_text())
TOWNS = {t["name"]: t for t in SCORECARD["towns"]}
QUESTIONS = {q["id"]: q for q in SCORECARD["questions"]}
GT = {}
for r in csv.DictReader(open(ROOT / "data/ground_truth.csv")):
    GT.setdefault(r["town"], []).append({"text": QUESTIONS[r["question_id"]]["text"], "yes_pct": float(r["yes_pct"])})

FP_PANELS = fp_live.panels()  # towns with a saved Flashpoint panel
_fp_path = ROOT / "results/flashpoint_scorecard.json"
FP_SCORES = {t["name"]: t for t in json.loads(_fp_path.read_text())["towns"]} if _fp_path.exists() else {}
POOL = ThreadPoolExecutor(16)  # shared across requests so parallel asks can't multiply API load

NOTES = {
    "reliable": "Track record: usually within {e} pts of real residents. OK to cite as an estimate.",
    "use with caution": "Track record: typically {e} pts off. Treat it as directional. Check before you publish.",
    "rough guess": "Track record: typically {e} pts off. Don't publish this number; ask real residents.",
}


def ask(body):
    town = TOWNS.get(body.get("town"))
    question = (body.get("question") or "").strip()
    mode = body.get("mode", "cold")
    engine_name = body.get("engine", "claude")
    if not town or not question:
        return 400, {"error": "Pick a town and enter a question."}
    if len(question) > 500:
        return 400, {"error": "Question too long (500 characters max)."}
    t0 = time.time()
    poll = None
    if mode == "pulse":
        try:
            poll = float(body.get("poll_yes_pct"))
        except (TypeError, ValueError):
            poll = None
        if poll is None or not 0 <= poll <= 100:
            return 400, {"error": "Pulse mode needs the county-wide poll result (% yes, 0-100)."}
    if engine_name == "flashpoint":
        return ask_flashpoint(town, question, mode, poll, t0)
    if mode == "pulse":
        # The backtested method: a raw AI panel for every town, then shift this town by
        # (real county poll - vote-weighted AI county average). Quotes come from a separate panel.
        q = [{"id": "live", "text": question}]
        f_quotes = POOL.submit(engine.ask_town, town, question, None)
        f_raw = {n: POOL.submit(engine.simulate_panel, t, q) for n, t in TOWNS.items()}
        raw = {n: f.result()["preds"]["live"] for n, f in f_raw.items()}
        raw = {n: v for n, v in raw.items() if v is not None}
        if town["name"] not in raw or len(raw) < len(TOWNS) // 2:
            return 502, {"error": "Too many town panels failed; try again."}
        w = {n: TOWNS[n]["votes_cast_2024"] for n in raw}
        county_ai = sum(w[n] * raw[n] for n in raw) / sum(w.values())
        res = f_quotes.result()
        yes = min(100.0, max(0.0, raw[town["name"]] + poll - county_ai))
        err, trust = town["mae_pulse_boost"], town["trust_pulse"]
        extra = {"raw_town_ai": raw[town["name"]], "county_ai": county_ai, "poll_yes_pct": poll,
                 "towns_simulated": len(raw)}
    else:
        res = engine.ask_town(town, question, GT[town["name"]])
        yes = res["yes_pct"]
        err, trust = town["mae_anchored"], town["trust"]
        extra = {}
    return 200, {
        "town": town["name"], "question": question, "mode": mode,
        "yes_pct": round(yes, 1), "low": round(max(0, yes - err), 1), "high": round(min(100, yes + err), 1),
        "typical_error": err, "trust": trust, "trust_note": NOTES[trust].format(e=err),
        "summary": res["summary"], "residents": res["residents"], "model": res["model"],
        "elapsed_s": round(time.time() - t0, 1), **extra,
    }


def ask_flashpoint(town, question, mode, poll, t0):
    """Same question to the town's saved Flashpoint panel ($0.01 via Flashpoint's chat tool).
    Pulse mode asks all Flashpoint towns and shifts by (poll - vote-weighted Flashpoint county average),
    the method flashpoint_score.py backtested."""
    name = town["name"]
    if name not in FP_PANELS:
        return 400, {"error": f"{name} has no Flashpoint panel yet. Flashpoint towns: {', '.join(sorted(FP_PANELS))}."}
    targets = FP_PANELS if mode == "pulse" else {name: FP_PANELS[name]}
    got = fp_live.ask(targets, question)
    if isinstance(got[name], Exception):
        return 502, {"error": f"Flashpoint: {got[name]}"}
    res, extra = got[name], {}
    yes = res["yes_pct"]
    sc = FP_SCORES.get(name, {})
    if mode == "pulse":
        ok = {n: r for n, r in got.items() if not isinstance(r, Exception)}
        w = {n: TOWNS[n]["votes_cast_2024"] for n in ok}
        county_ai = sum(w[n] * ok[n]["yes_pct"] for n in ok) / sum(w.values())
        yes = min(100.0, max(0.0, yes + poll - county_ai))
        err = sc.get("mae_flashpoint_pulse")
        extra = {"raw_town_ai": res["yes_pct"], "county_ai": county_ai, "poll_yes_pct": poll, "towns_simulated": len(ok)}
    else:
        err = sc.get("mae_flashpoint_raw")
    trust = trust_label(err)
    return 200, {
        "town": name, "question": question, "mode": mode, "engine": "flashpoint",
        "yes_pct": round(yes, 1), "low": round(max(0, yes - err), 1), "high": round(min(100, yes + err), 1),
        "typical_error": err, "trust": trust, "trust_note": NOTES[trust].format(e=err),
        "summary": res["summary"], "residents": res["residents"], "counts": res["counts"],
        "model": f"Flashpoint synthetic panel {res['panel_id'][:8]}… (via MCP chat)",
        "elapsed_s": round(time.time() - t0, 1), **extra,
    }


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(ROOT / "web"), **kw)

    def _json(self, code, obj):
        data = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/api/scorecard":
            return self._json(200, SCORECARD)
        if self.path == "/api/fp_towns":
            return self._json(200, {"towns": sorted(FP_PANELS)})
        if self.path == "/api/flashpoint":
            fp = ROOT / "results/flashpoint_scorecard.json"
            return self._json(200, json.loads(fp.read_text())) if fp.exists() else self._json(404, {"error": "no Flashpoint results yet"})
        return super().do_GET()

    def do_POST(self):
        if self.path != "/api/ask":
            return self._json(404, {"error": "not found"})
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            code, out = ask(body)
        except Exception as e:
            code, out = 500, {"error": f"{type(e).__name__}: {e}"}
        self._json(code, out)


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print(f"Town Twins prototype on http://localhost:{port}")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
