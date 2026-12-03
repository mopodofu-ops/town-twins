"""Backtest every town's AI against what its real residents said, and build the public scorecard.

Methods (all scored ONLY on questions the method did not see - 3-fold cross-validation by question):
  raw         AI town with public facts only (today's synthetic respondents)
  bias_fix    raw answers + that town's average miss on the training questions (cheap statistical fix)
  anchored    AI town shown the real answers to the training questions (in-context calibration)
  pulse_boost raw AI, shifted so the county total matches a quick 300-person county-wide Pulse poll
              on the SAME question (simulated from other towns' real results; AI splits it by town)

Trust labels: `trust` uses `anchored` (cold question, no poll yet; chosen before results were seen);
`trust_pulse` uses `pulse_boost` (question has a quick county-wide poll).

Usage: python3 run_backtest.py [--towns "North Adams,Otis"] [--workers 8]
"""
import argparse
import csv
import json
import random
import statistics as st
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from townai import engine

ROOT = Path(__file__).parent
K_FOLDS = 3
POLL_N = 300  # size of the simulated county-wide Berkshire Pulse poll


def trust_label(mae):
    if mae is None:
        return "untested"
    if mae <= 5:
        return "reliable"
    if mae <= 8:
        return "use with caution"
    return "rough guess"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--towns", default="")
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()

    towns = json.load(open(ROOT / "data/towns.json"))
    if args.towns:
        keep = {t.strip() for t in args.towns.split(",")}
        towns = [t for t in towns if t["name"] in keep]
    questions = json.load(open(ROOT / "data/questions.json"))
    gt = {(r["town"], r["question_id"]): float(r["yes_pct"]) for r in csv.DictReader(open(ROOT / "data/ground_truth.csv"))}
    folds = [[q for i, q in enumerate(questions) if i % K_FOLDS == k] for k in range(K_FOLDS)]

    jobs = {}
    with ThreadPoolExecutor(args.workers) as ex:
        for t in towns:
            jobs[ex.submit(engine.simulate_panel, t, questions)] = (t["name"], "raw", None)
            for k, test in enumerate(folds):
                train = [q for q in questions if q not in test]
                anchors = [{"text": q["text"], "yes_pct": gt[(t["name"], q["id"])]} for q in train]
                jobs[ex.submit(engine.simulate_panel, t, test, anchors)] = (t["name"], "anchored", k)
        results, done, t0 = {}, 0, time.time()
        for fut in as_completed(jobs):
            name, method, k = jobs[fut]
            done += 1
            try:
                results[(name, method, k)] = fut.result()
            except Exception as e:  # keep going; a failed call leaves that town/fold unscored
                print(f"  FAILED {name} {method} fold={k}: {e}")
            if done % 8 == 0 or done == len(jobs):
                print(f"  {done}/{len(jobs)} panels done ({time.time() - t0:.0f}s)", flush=True)

    usage = {"input_tokens": 0, "output_tokens": 0}
    for r in results.values():
        for k in usage:
            usage[k] += r["usage"][k]

    # Pulse-boosted: a quick county-wide reader poll (POLL_N people) fixes the question's overall
    # level; the AI only splits it across towns. Simulated by drawing POLL_N random voters from the
    # OTHER towns' real results (the target town's own answer is never used).
    weights = {(r["town"], r["question_id"]): int(r["n"]) for r in csv.DictReader(open(ROOT / "data/ground_truth.csv"))}
    all_towns = [t["name"] for t in json.load(open(ROOT / "data/towns.json"))]
    pulse = {}
    for t in towns:
        for q in questions:
            others = [o for o in all_towns if o != t["name"] and (o, "raw", None) in results
                      and results[(o, "raw", None)]["preds"].get(q["id"]) is not None]
            me = results.get((t["name"], "raw", None))
            if not others or not me or me["preds"].get(q["id"]) is None:
                continue
            w = [weights[(o, q["id"])] for o in others]
            rng = random.Random(f"{t['name']}|{q['id']}")
            hits = 0
            for o in rng.choices(others, weights=w, k=POLL_N):
                hits += rng.random() * 100 < gt[(o, q["id"])]
            poll = 100 * hits / POLL_N
            ai_county = sum(wi * results[(o, "raw", None)]["preds"][q["id"]] for o, wi in zip(others, w)) / sum(w)
            pulse[(t["name"], q["id"])] = min(100, max(0, me["preds"][q["id"]] + poll - ai_county))

    town_rows, detail = [], []
    for t in towns:
        name = t["name"]
        raw = results.get((name, "raw", None))
        per_q = []
        for k, test in enumerate(folds):
            anc = results.get((name, "anchored", k))
            train = [q for q in questions if q not in test]
            bias = None
            if raw:
                misses = [gt[(name, q["id"])] - raw["preds"][q["id"]] for q in train if raw["preds"].get(q["id"]) is not None]
                bias = st.mean(misses) if misses else None
            for q in test:
                truth = gt[(name, q["id"])]
                r = raw["preds"].get(q["id"]) if raw else None
                row = {"town": name, "question_id": q["id"], "label": q["label"], "fold": k, "real": truth,
                       "raw": r, "bias_fix": (min(100, max(0, r + bias)) if r is not None and bias is not None else None),
                       "anchored": anc["preds"].get(q["id"]) if anc else None,
                       "pulse_boost": pulse.get((name, q["id"]))}
                per_q.append(row)
        detail += per_q

        def mae(m):
            errs = [abs(x[m] - x["real"]) for x in per_q if x[m] is not None]
            return round(st.mean(errs), 1) if len(errs) == len(questions) else None

        def signed(m):
            errs = [x[m] - x["real"] for x in per_q if x[m] is not None]
            return round(st.mean(errs), 1) if errs else None

        a = mae("anchored")
        pb = mae("pulse_boost")
        town_rows.append({**t, "mae_raw": mae("raw"), "mae_bias_fix": mae("bias_fix"), "mae_anchored": a,
                          "mae_pulse_boost": pb, "trust_pulse": trust_label(pb),
                          "bias_raw": signed("raw"), "bias_anchored": signed("anchored"),
                          "worst_anchored": max((abs(x["anchored"] - x["real"]) for x in per_q if x["anchored"] is not None), default=None),
                          "trust": trust_label(a), "n_questions": len(questions)})

    def overall(m):
        errs = [abs(x[m] - x["real"]) for x in detail if x[m] is not None]
        return round(st.mean(errs), 1) if errs else None

    out = {
        "generated": time.strftime("%Y-%m-%d %H:%M"),
        "model": engine.MODEL, "panel_size": engine.PANEL_SIZE, "k_folds": K_FOLDS, "poll_n": POLL_N,
        "overall": {m: overall(m) for m in ("raw", "bias_fix", "anchored", "pulse_boost")},
        "usage": usage,
        "towns": town_rows, "detail": detail, "questions": questions,
    }
    (ROOT / "results").mkdir(exist_ok=True)
    json.dump(out, open(ROOT / "results/scorecard.json", "w"), indent=1)
    print(f"\nOverall mean error (pts, out-of-sample): {out['overall']}")
    print(f"Tokens: {usage}")
    for r in sorted(town_rows, key=lambda r: r["mae_anchored"] or 99):
        print(f"  {r['name']:18s} votes={r['votes_cast_2024']:6,d}  raw={r['mae_raw']}  bias_fix={r['mae_bias_fix']}  anchored={r['mae_anchored']}  pulse={r['mae_pulse_boost']}  -> {r['trust']} / {r['trust_pulse']}")


if __name__ == "__main__":
    main()
