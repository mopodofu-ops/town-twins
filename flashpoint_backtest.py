"""Step 2: run a Flashpoint synthetic panel for each town through the backtest survey.

Each town: panel(action="create_and_run") - $0.60 - then poll panel(action="status").
Raw job results are saved to results/flashpoint_runs/<town>.json; state (job ids, panel ids)
in results/flashpoint_state.json, so the script can be re-run to resume without paying twice.

Usage: python3 flashpoint_backtest.py --towns "Otis,Lenox" [--n 50]
"""
import argparse
import asyncio
import json
import time
from pathlib import Path

from townai.flashpoint import FlashpointMCP, spent_so_far

ROOT = Path(__file__).parent
STATE = ROOT / "results/flashpoint_state.json"
RUNS = ROOT / "results/flashpoint_runs"


def town_context(t):
    return (f"{t['name']} is a town in Berkshire County, Massachusetts. About {t['votes_cast_2024']:,} ballots were cast "
            f"there in the 2024 presidential election; {t['harris_share_2024']}% of two-party votes went to Harris and "
            f"{round(100 - t['harris_share_2024'], 1)}% to Trump. Personas must be adult residents who vote in {t['name']}, "
            "matching the town's real mix of ages, jobs, retirees, year-round vs. second-home residents, income, "
            "education and politics. Answer each question as that resident would, not as statewide or national opinion would.")


async def run_town(fp, state, t, n):
    name = t["name"]
    st = state.setdefault("towns", {}).setdefault(name, {})
    out = RUNS / f"{name.replace(' ', '_')}.json"
    if out.exists():
        print(f"[{name}] already done"); return
    if not st.get("job_id"):
        res = await fp.call("panel", {
            "action": "create_and_run", "name": f"AI {name}", "num_respondents": n,
            "research_objective": f"Simulate adult voting residents of {name}, Berkshire County, Massachusetts, "
                                  "answering a local opinion survey; used to measure accuracy against real town results.",
            "context": town_context(t), "survey_id": state["survey_id"]}, max_usd=0.60)
        data = FlashpointMCP.data(res)
        print(f"[{name}] started:", json.dumps(data)[:400])
        st["start"] = data
        STATE.write_text(json.dumps(state, indent=1))
        # create_and_run may finish synchronously and return both results
        rr = (data.get("run_result") or {}) if isinstance(data, dict) else {}
        if rr.get("status") in ("completed", "failed"):
            RUNS.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps(data, indent=1))
            print(f"[{name}] run {rr['status']}: {(rr.get('result') or {}).get('responses_submitted')} responses", flush=True)
            return
        st["job_id"] = data.get("job_id") if isinstance(data, dict) else None
        if not st["job_id"]:
            print(f"[{name}] no job_id or run_result in response; stopping"); return
    t0 = time.time()
    while True:
        await asyncio.sleep(60)
        res = await fp.call("panel", {"action": "status", "job_id": st["job_id"]}, max_usd=0.02)
        data = FlashpointMCP.data(res)
        status = data.get("status") if isinstance(data, dict) else None
        print(f"[{name}] {status} {data.get('stage', '')} {data.get('progress', '')} ({time.time() - t0:.0f}s)", flush=True)
        if status in ("completed", "failed", "interrupted"):
            RUNS.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps(data, indent=1))
            return


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--towns", required=True)
    ap.add_argument("--n", type=int, default=50)
    args = ap.parse_args()
    state = json.loads(STATE.read_text())
    towns = {t["name"]: t for t in json.load(open(ROOT / "data/towns.json"))}
    async def one(name):
        fp = FlashpointMCP()  # own MCP session per town; a shared session breaks under concurrency
        try:
            await run_town(fp, state, towns[name], args.n)
        except Exception as e:
            print(f"[{name}] FAILED: {e}", flush=True)
        finally:
            await fp.aclose()
    try:
        await asyncio.gather(*(one(n.strip()) for n in args.towns.split(",")))
    finally:
        STATE.write_text(json.dumps(state, indent=1))
    print(f"spent so far ${spent_so_far():.2f}")


if __name__ == "__main__":
    asyncio.run(main())
