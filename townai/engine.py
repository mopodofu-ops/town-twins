"""The "AI town" engine: simulate a panel of residents of one Berkshire town with Claude.

Two modes
  raw       - the AI only knows public facts about the town (what synthetic-respondent
              vendors sell today).
  anchored  - the AI is also shown how the town's REAL residents answered past questions
              (its track record from the panel) and must build a panel consistent with it.

Each simulated resident answers on a 5-point scale; % yes = share of 4-5 plus half of 3.
"""
import hashlib
import json
import os
from pathlib import Path

import anthropic

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "results" / "cache"
MODEL = os.environ.get("TOWNAI_MODEL", "claude-sonnet-5-5")
PANEL_SIZE = int(os.environ.get("TOWNAI_PANEL", "50"))


def load_env():
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


load_env()
_client = None


def client():
    global _client
    if _client is None:
        _client = anthropic.Anthropic(max_retries=6, timeout=300)
    return _client


SYSTEM = """You run a synthetic survey panel for local journalism in Berkshire County, Massachusetts.
You build a realistic panel of residents of ONE town and answer survey questions as each of them would.

Rules:
- Make the panel look like the town's actual adult, voting population: age, work (or retirement), \
how long they've lived there, second-home owners vs. year-round residents, income, schooling, \
religion, and politics in the proportions you'd really find there.
- Answer each question in each resident's own voice. Do not drift toward statewide opinion or toward \
what a typical American would say. Small hill towns, mill cities, college towns and \
second-home towns each have their own politics.
- Don't try to recall published election returns or polls. Reason from the residents.
- Answer scale: 1 = definitely no, 2 = probably no, 3 = torn, 4 = probably yes, 5 = definitely yes."""


def town_brief(town):
    return (f"Town: {town['name']}, Berkshire County, Massachusetts.\n"
            f"Known facts: about {town['votes_cast_2024']:,} ballots were cast here in the 2024 presidential "
            f"election; {town['harris_share_2024']}% of two-party votes went to Harris, "
            f"{round(100 - town['harris_share_2024'], 1)}% to Trump.\n"
            "Use what you know about this town's character, economy and residents.")


def anchor_block(anchors):
    if not anchors:
        return ""
    lines = "\n".join(f"- \"{a['text']}\" -> {a['yes_pct']:.0f}% of real residents said yes" for a in anchors)
    return ("\n\nTRACK RECORD: these are REAL answers from this town's residents on earlier questions. "
            "Your panel must be consistent with them. Use them to judge where this town sits "
            "on taxes, social issues, government, labor and so on, compared with what you'd otherwise assume:\n"
            + lines)


def _cache_get(key):
    p = CACHE / f"{key}.json"
    return json.loads(p.read_text()) if p.exists() else None


def _cache_put(key, data):
    CACHE.mkdir(parents=True, exist_ok=True)
    (CACHE / f"{key}.json").write_text(json.dumps(data))


def _call(system, user, schema, max_tokens=32000):
    resp = client().messages.create(
        model=MODEL,
        max_tokens=max_tokens,
        system=system,
        messages=[{"role": "user", "content": user}],
        output_config={"effort": "low", "format": {"type": "json_schema", "schema": schema}},
    )
    if resp.stop_reason == "refusal":
        raise RuntimeError(f"model refused: {resp.stop_details}")
    if resp.stop_reason == "max_tokens":
        raise RuntimeError("response truncated (max_tokens)")
    text = next(b.text for b in resp.content if b.type == "text")
    return json.loads(text), {"input_tokens": resp.usage.input_tokens, "output_tokens": resp.usage.output_tokens}


def score(answers):
    """5-point answers -> % yes (4-5 count as yes, 3 counts half)."""
    if not answers:
        return None
    pts = [1.0 if a >= 4 else 0.5 if a == 3 else 0.0 for a in answers]
    return 100 * sum(pts) / len(pts)


def simulate_panel(town, questions, anchors=None, n=PANEL_SIZE, seed=0, use_cache=True):
    """Return {question_id: predicted % yes} for one town. questions: [{id, text}]."""
    qtext = "\n".join(f"Q{i + 1}. {q['text']}" for i, q in enumerate(questions))
    user = (town_brief(town) + anchor_block(anchors) +
            f"\n\nBuild a panel of {n} residents. For each one, write a 10-15 word sketch, then their answers "
            f"to every question below, in order ({len(questions)} answers, each 1-5).\n\n" + qtext)
    key = hashlib.sha256(json.dumps([MODEL, SYSTEM, user, seed]).encode()).hexdigest()[:24]
    if use_cache and (hit := _cache_get(key)):
        return hit
    schema = {
        "type": "object",
        "properties": {"residents": {"type": "array", "items": {
            "type": "object",
            "properties": {"sketch": {"type": "string"},
                           "answers": {"type": "array", "items": {"type": "integer", "enum": [1, 2, 3, 4, 5]}}},
            "required": ["sketch", "answers"], "additionalProperties": False}}},
        "required": ["residents"], "additionalProperties": False,
    }
    data, usage = _call(SYSTEM, user, schema)
    residents = [r for r in data["residents"] if len(r["answers"]) == len(questions)]
    preds = {q["id"]: score([r["answers"][i] for r in residents]) for i, q in enumerate(questions)}
    out = {"preds": preds, "n_valid": len(residents), "n_requested": n, "usage": usage,
           "sample": residents[:5]}
    _cache_put(key, out)
    return out


def ask_town(town, question, anchors, n=PANEL_SIZE, brief=None):
    """Live reporter query: one new question, panel anchored on the town's full track record."""
    user = ((brief or town_brief(town)) + anchor_block(anchors) +
            f"\n\nBuild a panel of {n} residents. For each, write a 10-15 word sketch, their answer (1-5) to the "
            f"question below, and one short quote in their own words explaining it.\n\nQuestion: {question}")
    schema = {
        "type": "object",
        "properties": {"residents": {"type": "array", "items": {
            "type": "object",
            "properties": {"sketch": {"type": "string"},
                           "answer": {"type": "integer", "enum": [1, 2, 3, 4, 5]},
                           "quote": {"type": "string"}},
            "required": ["sketch", "answer", "quote"], "additionalProperties": False}},
            "summary": {"type": "string", "description": "2-3 sentences on what divides residents on this question"}},
        "required": ["residents", "summary"], "additionalProperties": False,
    }
    data, usage = _call(SYSTEM, user, schema)
    res = data["residents"]
    return {"yes_pct": score([r["answer"] for r in res]), "residents": res,
            "summary": data["summary"], "usage": usage, "model": MODEL}
