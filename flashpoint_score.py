"""Step 3: pull per-question answer counts for every finished Flashpoint town panel (one tool_survey
call, $0.50) and score them against real residents, side by side with the Claude stand-in.

  python3 flashpoint_score.py --fetch   # paid: one tool_survey call for all towns not yet fetched
  python3 flashpoint_score.py           # free: score what's in results/flashpoint_freqs.json

Writes results/flashpoint_scorecard.json.
"""
import argparse
import asyncio
import csv
import json
import random
import re
import statistics as st
from pathlib import Path

from townai.flashpoint import FlashpointMCP, spent_so_far

ROOT = Path(__file__).parent
RUNS = ROOT / "results/flashpoint_runs"
FREQS = ROOT / "results/flashpoint_freqs.json"
OPTS = ["Definitely yes", "Probably yes", "Torn", "Probably no", "Definitely no"]
POLL_N = 300


def runs():
    out = {}
    for p in sorted(RUNS.glob("*.json")):
        d = json.loads(p.read_text())
        rr = (d.get("run_result") or {}).get("result") or {}
        if (d.get("run_result") or {}).get("status") == "completed":
            out[rr["artifact"]["storage"]["panel_name"].removeprefix("AI ")] = {
                "panel_id": rr["panel_id"], "run_id": rr["analytics_scope"]["run_id"], "n": rr.get("responses_submitted")}
    return out


def extract_json(text):
    m = re.search(r"\{.*\}", text, re.S)
    return json.loads(m.group(0)) if m else None


async def fetch():
    have = json.loads(FREQS.read_text()) if FREQS.exists() else {}
    todo = {t: r for t, r in runs().items() if t not in have}
    if not todo:
        print("nothing to fetch"); return
    survey_id = json.loads((ROOT / "results/flashpoint_state.json").read_text())["survey_id"]
    scopes = "\n".join(f"- {t}: panel_id={r['panel_id']} run_id={r['run_id']}" for t, r in todo.items())
    brief = (f"Read-only analysis of survey {survey_id}. Do not edit, publish, recruit or email anything. "
             f"For EACH of these synthetic panel runs, scope the frequencies to that panel_id and run_id and get the "
             f"answer counts for every question Q1-Q18:\n{scopes}\n"
             "Reply with ONLY one JSON object and no prose, shaped exactly like "
             '{"<town>": {"Q1": [definitely_yes, probably_yes, torn, probably_no, definitely_no], ..., "Q18": [...]}, ...} '
             "with integer counts in that option order, one key per town listed above.")
    fp = FlashpointMCP()
    try:
        res = await fp.call("tool_survey", {"brief": brief, "survey_id": survey_id}, max_usd=0.50)
    finally:
        await fp.aclose()
    data = FlashpointMCP.data(res)
    text = data.get("final_text", "") if isinstance(data, dict) else str(data)
    (ROOT / "results/flashpoint_freqs_raw.txt").write_text(text)
    got = extract_json(text) or {}
    for town, qs in got.items():
        if town in todo and all(f"Q{i}" in qs for i in range(1, 19)):
            have[town] = qs
    FREQS.write_text(json.dumps(have, indent=1))
    print(f"fetched {len([t for t in got if t in todo])}/{len(todo)} towns; spent so far ${spent_so_far():.2f}")


def pct_yes(c):
    n = sum(c)
    return 100 * (c[0] + c[1] + 0.5 * c[2]) / n if n else None


def score():
    freqs = json.loads(FREQS.read_text())
    questions = json.load(open(ROOT / "data/questions.json"))
    towns = {t["name"]: t for t in json.load(open(ROOT / "data/towns.json"))}
    gt, w = {}, {}
    for r in csv.DictReader(open(ROOT / "data/ground_truth.csv")):
        gt[(r["town"], r["question_id"])] = float(r["yes_pct"]); w[(r["town"], r["question_id"])] = int(r["n"])
    claude = {(d["town"], d["question_id"]): d["raw"] for d in json.load(open(ROOT / "results/scorecard.json"))["detail"]}
    fp = {(t, q["id"]): pct_yes(freqs[t][f"Q{i + 1}"]) for t in freqs for i, q in enumerate(questions)}
    names = sorted(freqs, key=lambda t: -towns[t]["votes_cast_2024"])
    all_towns = list(towns)

    def boosted(src, t, q):
        """Same as run_backtest: raw + (simulated 300-person county poll from OTHER towns - AI county estimate).
        Here the AI county estimate uses the 8 scored towns (excluding t), for both sources alike."""
        others_ai = [o for o in names if o != t]
        ai_c = sum(w[(o, q)] * src[(o, q)] for o in others_ai) / sum(w[(o, q)] for o in others_ai)
        others = [o for o in all_towns if o != t]
        rng = random.Random(f"{t}|{q}")
        hits = sum(rng.random() * 100 < gt[(o, q)] for o in rng.choices(others, weights=[w[(o, q)] for o in others], k=POLL_N))
        return min(100, max(0, src[(t, q)] + 100 * hits / POLL_N - ai_c))

    rows, detail = [], []
    for t in names:
        d = [{"town": t, "question_id": q["id"], "label": q["label"], "real": gt[(t, q["id"])],
              "flashpoint_raw": fp[(t, q["id"])], "claude_raw": claude[(t, q["id"])],
              "flashpoint_pulse": boosted(fp, t, q["id"]), "claude_pulse": boosted(claude, t, q["id"])} for q in questions]
        detail += d
        mae = lambda k: round(st.mean(abs(x[k] - x["real"]) for x in d), 1)
        rows.append({"name": t, "votes_cast_2024": towns[t]["votes_cast_2024"],
                     **{f"mae_{k}": mae(k) for k in ("flashpoint_raw", "claude_raw", "flashpoint_pulse", "claude_pulse")}})
    overall = {k: round(st.mean(abs(x[k] - x["real"]) for x in detail), 1)
               for k in ("flashpoint_raw", "claude_raw", "flashpoint_pulse", "claude_pulse")}
    qlevel = []
    for q in questions:
        ds = [x for x in detail if x["question_id"] == q["id"]]
        qlevel.append({"label": q["label"], "real": st.mean(x["real"] for x in ds),
                       "flashpoint_raw": st.mean(x["flashpoint_raw"] for x in ds), "claude_raw": st.mean(x["claude_raw"] for x in ds)})
    out = {"towns": rows, "overall": overall, "detail": detail, "questions": qlevel,
           "panel_size": 50, "flashpoint_model": "gpt-5.4-mini (per Flashpoint run metadata)",
           "spent_usd": round(spent_so_far(), 2)}
    (ROOT / "results/flashpoint_scorecard.json").write_text(json.dumps(out, indent=1))
    print("overall mean miss (pts):", overall)
    for r in rows:
        print(f"  {r['name']:17s} FP raw {r['mae_flashpoint_raw']:5}  Claude raw {r['mae_claude_raw']:5}  "
              f"FP+poll {r['mae_flashpoint_pulse']:5}  Claude+poll {r['mae_claude_pulse']:5}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--fetch", action="store_true")
    a = ap.parse_args()
    if a.fetch:
        asyncio.run(fetch())
    score()
