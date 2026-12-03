"""Step 1: create the 18-question backtest survey on Flashpoint (tool_survey, $0.50). Saves survey_id."""
import asyncio, json
from pathlib import Path
from townai.flashpoint import FlashpointMCP, spent_so_far

ROOT = Path(__file__).parent
STATE = ROOT / "results/flashpoint_state.json"

async def main():
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    if state.get("survey_id"):
        print("survey already exists:", state["survey_id"]); return
    qs = json.load(open(ROOT / "data/questions.json"))
    lines = "\n".join(f"Q{i+1}. {q['text']}" for i, q in enumerate(qs))
    brief = ("Create a new survey titled 'Berkshire Town Opinion Backtest'. No intro screen, no demographic questions, "
             "no screeners, no logic. Exactly these 18 questions, in this order, each a single-choice question with the "
             "same 5 options in this order: 'Definitely yes', 'Probably yes', 'Torn', 'Probably no', 'Definitely no'. "
             "Use the question wording exactly as given:\n" + lines +
             "\nDo not publish it or recruit anyone. Just build it and return the survey_id.")
    fp = FlashpointMCP()
    try:
        res = await fp.call("tool_survey", {"brief": brief})
        data = FlashpointMCP.data(res)
        print(json.dumps(data, indent=1)[:2000])
        sid = data.get("survey_id") if isinstance(data, dict) else None
        if sid:
            state["survey_id"] = sid
            state["survey_conversation_id"] = data.get("conversation_id")
            STATE.write_text(json.dumps(state, indent=1))
    finally:
        await fp.aclose()
    print(f"spent so far ${spent_so_far():.2f}")

asyncio.run(main())
