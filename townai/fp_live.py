"""Live "Ask a town" on Flashpoint: put one new question to a town's saved Flashpoint panel.

Uses Flashpoint's `chat` tool ($0.01 per question, ~30 s), which can ask an existing synthetic
panel a single question. The 8 towns' panels were built by flashpoint_backtest.py; their library
ids are read from results/flashpoint_runs/. Answers are cached per (panel, question), so asking
the same question again is free.
"""
import asyncio
import hashlib
import json
import re
from pathlib import Path

from .flashpoint import FlashpointMCP

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "results/flashpoint_runs"
CACHE = ROOT / "results/fp_live_cache"
OPTS = ["Definitely yes", "Probably yes", "Torn", "Probably no", "Definitely no"]
ANSWER_NUM = {o: 5 - i for i, o in enumerate(OPTS)}  # Definitely yes -> 5 ... Definitely no -> 1


def panels():
    """town name -> Flashpoint library panel_id, for every town with a completed Flashpoint run."""
    out = {}
    for p in sorted(RUNS.glob("*.json")):
        d = json.loads(p.read_text())
        if (d.get("run_result") or {}).get("status") == "completed":
            out[d["run_result"]["result"]["artifact"]["storage"]["panel_name"].removeprefix("AI ")] = \
                d["create_result"]["result"]["panel_id"]
    return out


def yes_pct(counts):
    n = sum(counts)
    return 100 * (counts[0] + counts[1] + 0.5 * counts[2]) / n if n else None


def _parse(reply):
    """Pull the JSON block we asked for; fall back to the markdown share table."""
    for m in reversed(list(re.finditer(r"\{.*\}", reply, re.S))):
        try:
            d = json.loads(m.group(0))
            if isinstance(d.get("counts"), list) and len(d["counts"]) == 5:
                return d
        except json.JSONDecodeError:
            pass
    # Flashpoint's chat answers in a fixed format: bold headline, a paragraph, a share table,
    # then "- "quote" — persona" lines under **Why**.
    shares = [re.search(rf"\|\s*{o}\s*\|\s*(\d+(?:\.\d+)?)\s*%", reply) for o in OPTS]
    if all(shares):
        counts = [round(float(s.group(1)) / 2) for s in shares]  # shares are % of 50 personas
        paras = [p.strip() for p in reply.split("\n\n") if p.strip()]
        summary = " ".join(p.strip("* ") for p in paras[:2] if not p.startswith("|"))
        quotes = []
        for m in re.finditer(r'^\s*[-•]\s*\*?["“](.+?)["”]\*?\s*[—–-]+\s*(.+)$', reply, re.M):
            who = m.group(2).strip()
            ans = next((o for o in OPTS if o.lower() in who.lower()), None)
            if ans:  # drop the "· **Definitely yes**" tag from the persona description
                who = re.sub(rf"[\s·,;(–—-]*\**\s*{ans}\s*\**\)?\s*$", "", who, flags=re.I).strip()
            quotes.append({"answer": ans, "quote": m.group(1).strip(), "who": who})
        return {"counts": counts, "quotes": quotes[:4], "summary": summary}
    raise RuntimeError("could not read Flashpoint's answer: " + reply[:300])


async def _ask_one(town, panel_id, question):
    key = hashlib.sha256(json.dumps([panel_id, question]).encode()).hexdigest()[:24]
    cached = CACHE / f"{key}.json"
    if cached.exists():
        return _build(town, panel_id, json.loads(cached.read_text())["reply"])
    msg = (f"Ask my existing synthetic panel {panel_id} (\"AI {town}\", 50 personas) this single question; every "
           f"persona answers it: \"{question}\" Options: {' / '.join(OPTS)}.\n"
           "Include 3-4 verbatim quotes from personas who answered differently, and after each persona's "
           "description say which option they chose.")
    fp = FlashpointMCP()
    try:
        res = await fp.call("chat", {"message": msg}, max_usd=0.02)
    finally:
        await fp.aclose()
    reply = FlashpointMCP.data(res).get("reply", "")
    CACHE.mkdir(parents=True, exist_ok=True)  # save the paid reply first, so a parser fix never means paying again
    cached.write_text(json.dumps({"town": town, "panel_id": panel_id, "question": question, "reply": reply}, indent=1))
    return _build(town, panel_id, reply)


def _build(town, panel_id, reply):
    d = _parse(reply)
    out = {"town": town, "panel_id": panel_id, "counts": d["counts"], "yes_pct": yes_pct(d["counts"]),
           "summary": d.get("summary", ""),
           "residents": [{"sketch": q.get("who", ""), "answer": ANSWER_NUM.get(q.get("answer")),
                          "quote": q.get("quote", "")} for q in d.get("quotes", [])],
           "reply": reply}
    return out


def ask(towns_and_panels, question):
    """Ask several towns' Flashpoint panels the same question in parallel. Returns {town: result or Exception}."""
    async def run():
        names = list(towns_and_panels)
        res = await asyncio.gather(*(_ask_one(n, towns_and_panels[n], question) for n in names), return_exceptions=True)
        return dict(zip(names, res))
    return asyncio.run(run())
