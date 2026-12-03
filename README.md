# AI Towns: Berkshire County

This project calibrates Flashpoint.AI's synthetic respondents ("AI towns") for each of Berkshire County's 32 towns against what real residents actually said. The results feed a public town-by-town scorecard with trust labels. For the pitch, see [PITCH.md](PITCH.md).

The engine originally used Claude directly as a stand-in for Flashpoint. Those runs are kept as the **Claude stand-in baseline**. The project now connects to Flashpoint's own MCP server: 8 towns have been scored on Flashpoint's synthetic panels (see [Flashpoint results](#flashpoint-results-8-towns)), and the live "Ask a town" tool asks those same 8 panels new questions through Flashpoint (see [Live "Ask a town" on Flashpoint](#live-ask-a-town-on-flashpoint)).

## Status

**Built:**
- Backtest of all 32 towns on the Claude stand-in baseline (18 ballot questions, 4 methods, trust labels).
- Flashpoint MCP client (wallet sign-in, x402 USDC payment, spend guards) and an 8-town Flashpoint backtest, raw and pulse-boosted.
- **Live "Ask a town" on Flashpoint for 8 towns** (Pittsfield, North Adams, Williamstown, Lenox, Lee, Becket, Otis, Mount Washington): each question goes to that town's saved Flashpoint panel, about 30 seconds and $0.01 per town. The other 24 towns answer from the Claude baseline, and the UI can switch any Flashpoint town to the Claude baseline.
- Web demo (scorecard + ask a town) and a results spreadsheet (`Town_Twins_Results.xlsx`).

**Not yet:**
- **Berkshire Pulse does not exist.** It is our proposed Eagle reader panel; the Eagle has not agreed to it. Every "poll" in the backtest is simulated from real ballot results, and in the live tool the reporter types the poll number in.
- **Only 8 of 32 towns are on Flashpoint.** Panels for the other 24 would cost about 24 × $0.60 + $0.50 for the results pull ≈ $15 more, beyond the current $8 budget cap (`FLASHPOINT_BUDGET_USD`).
- Real Pulse results don't yet set the pulse-boost level in `run_backtest.py` (see [Plugging in real Berkshire Pulse results](#plugging-in-real-berkshire-pulse-results)).

## Layout

```
data/
  build_data.py      rebuild towns.json, questions.json, ground_truth.csv from data/raw/
  raw/               town-level MA election results (electionstats.state.ma.us):
                     bq_<id>.csv for 18 statewide ballot questions 2016-2024, pres2024.csv
  towns.json         32 towns + public facts (2024 ballots cast, Harris two-party share)
  questions.json     18 questions as survey wording: {id, year, text, label, source}
  ground_truth.csv   576 rows: town, question_id, yes_pct, n, source
townai/engine.py     Claude simulates an N-resident panel per town (5-point answers -> % yes);
                     simulate_panel() for the backtest, ask_town() for live reporter questions
run_backtest.py      3-fold cross-validated backtest of 4 methods; writes results/scorecard.json
results/
  scorecard.json     overall + per-town errors, trust labels, per-question detail
  cache/             cached panel responses (re-runs with unchanged prompts are free)
townai/flashpoint.py Flashpoint MCP client: wallet JWT auth, x402 USDC payment per tool call, spend guards
townai/fp_live.py    live "Ask a town" on Flashpoint: asks a town's saved panel one question via the MCP `chat` tool,
                     parses answer counts + quotes, caches each reply per (panel, question)
flashpoint_setup.py  creates the 18-question backtest survey on Flashpoint (tool_survey)
flashpoint_backtest.py runs a Flashpoint synthetic panel per town through that survey
flashpoint_score.py  pulls per-question answer counts (--fetch, paid) and scores Flashpoint vs the Claude stand-in
results/
  flashpoint_state.json     survey id, per-town panel/job ids (lets runs resume)
  flashpoint_runs/          raw Flashpoint results, one file per town
  flashpoint_freqs.json     answer counts per town x question (5-point scale), from Flashpoint's survey agent
  flashpoint_scorecard.json Flashpoint vs Claude stand-in, raw and pulse-boosted, per town and per question
  flashpoint_spend.jsonl    one line per USDC payment
  fp_live_cache/            saved Flashpoint `chat` replies for live questions (repeats are free)
server.py            local web server for the demo
web/index.html       scorecard + "ask a town" UI (Flashpoint panel / Claude baseline toggle)
make_spreadsheet.py  builds Town_Twins_Results.xlsx from scorecard.json + flashpoint_scorecard.json
deck/                build_deck.py (presentation PDF), build_notes.py (PPTX + speaker-notes PDF), speaker_notes.json
```

## Setup

```bash
pip install anthropic
```

Credentials: put `ANTHROPIC_API_KEY=...` in a `.env` file in the project root. The file is gitignored, and `townai/engine.py` loads it automatically. You can also run `ant auth login` instead.

Environment variables:

| Variable | Default | Meaning |
|---|---|---|
| `TOWNAI_MODEL` | `claude-sonnet-5-5` | Model that simulates the panels |
| `TOWNAI_PANEL` | `50` | Simulated residents per town panel |

Changing either variable changes the prompts or cache keys, so the next backtest makes new paid API calls.

## Run

**Rebuild the dataset** from `data/raw/`. This step is offline and free:

```bash
python3 data/build_data.py
```

Note that this **overwrites** `towns.json`, `questions.json` and `ground_truth.csv`. If you've added Pulse rows, back them up first (see below).

**Run the backtest:**

```bash
python3 run_backtest.py                                   # all 32 towns
python3 run_backtest.py --towns "Otis,Lenox" --workers 10 # subset, more parallelism (default 8 workers)
```

This writes `results/scorecard.json` and prints per-town errors. Each API response is cached in `results/cache/`, so re-running with the same data, model and panel size makes no API calls. An uncached full run takes 128 panel calls (32 towns × 1 raw run + 3 anchored folds). On Sonnet 5.5 that was about 209k input and 412k output tokens, roughly $4.50, and took about 5.5 minutes.

The pulse-boosted method simulates its county poll from the *other* towns' raw results. A `--towns` subset therefore gives a different pulse-boosted number than a full run.

**Start the demo server:**

```bash
python3 server.py     # -> http://localhost:8000
```

- `GET /api/scorecard`: the contents of `results/scorecard.json`
- `GET /api/flashpoint`: the contents of `results/flashpoint_scorecard.json` (404 if not built)
- `GET /api/fp_towns`: `{"towns": [...]}`, the towns with a saved Flashpoint panel (currently 8)
- `POST /api/ask` with body `{"town": "North Adams", "question": "...", "mode": "cold" | "pulse", "poll_yes_pct": 35, "engine": "flashpoint" | "claude"}` sends one new question to one town. `engine` defaults to `"claude"`; the web UI sends `"flashpoint"` for the 8 Flashpoint towns. Repeat questions are cached and free on both engines.
  - **`engine: "flashpoint"`** (8 towns only; any other town returns 400 with the list): asks the town's saved Flashpoint panel via the MCP `chat` tool. About 30 seconds, **$0.01 per town**, paid in USDC over x402.
    - `cold`: that one panel's answer. Trust label from the town's Flashpoint raw record (`mae_flashpoint_raw` in `results/flashpoint_scorecard.json`).
    - `pulse`: asks all 8 Flashpoint panels in parallel (~$0.08) and returns `town_fp + (poll - county_fp)`, where `county_fp` is the vote-weighted average of the 8 Flashpoint towns: the method `flashpoint_score.py` backtested. Trust label from `mae_flashpoint_pulse`.
    - Also returns `engine: "flashpoint"` and `counts` (the panel's 5-point answer counts).
  - **`engine: "claude"`** (all 32 towns): live Claude calls, 20–40 seconds in `cold` mode, about a minute in `pulse` mode.
    - `cold`: the panel is anchored on the town's 18 real past answers. It gets the town's cold trust label (`mae_anchored`).
    - `pulse`: the same method the backtest scored: a raw AI panel for every one of the 32 towns, then `town_ai + (poll - county_ai)`, where `county_ai` is the vote-weighted average of all the town panels. A separate panel supplies the quotes. It gets the town's `trust_pulse` label.
  - `pulse` needs `poll_yes_pct`, the county-wide Pulse result (0–100).
  - Returns `yes_pct`, `low`/`high` (± typical error), `trust`, `trust_note`, `summary`, `residents` (sketch, 1–5 answer, quote), `model`, and `elapsed_s`; pulse mode adds `raw_town_ai`, `county_ai`, `poll_yes_pct`, `towns_simulated`.

## Flashpoint MCP integration

The backtest now runs on Flashpoint's synthetic respondents through their MCP server at `https://api.flashpoint.ai/mcp`. `townai/flashpoint.py` speaks MCP Streamable HTTP (JSON-RPC 2.0) directly. There is no Flashpoint account or API key: an autonomous agent signs in with a wallet and pays per tool call.

### Setup

```bash
pip install anthropic "x402[evm,httpx]" eth-account certifi
```

Add to `.env` (gitignored; never commit it):

| Variable | Default | Meaning |
|---|---|---|
| `FLASHPOINT_WALLET_ADDRESS` | | The team wallet's address on Base |
| `FLASHPOINT_WALLET_KEY` | | That wallet's private key, used to sign the login challenge and payments |
| `FLASHPOINT_BUDGET_USD` | `8` | Total Flashpoint spend allowed, summed over the spend log |

The wallet needs USDC on Base.

### Auth

Wallet JWT: the client POSTs the address to `/auth/wallet/challenge`, signs the returned message (EIP-191), and exchanges the signature at `/auth/wallet/token` for a 1-hour JWT. The JWT goes in `Authorization: Bearer ...` on every `/mcp` request and is refreshed automatically before it expires.

### Payment

x402, USDC on Base, per tool call. A paid tool answers HTTP 402 with its price. The `x402` library (`x402HttpxClient` + `EthAccountSigner`) signs an EIP-3009 USDC authorization and retries the request. Flashpoint does not settle the payment if the tool errors.

Prices (Flashpoint docs):

| Tool | Price |
|---|---|
| `chat` | $0.01 |
| demographics | $0.05 |
| `tool_survey` | $0.50 |
| `panel` create | $0.50 |
| `panel` create_and_run | $0.60 |
| recruit | $0.50 |

### Spend safety

Every payment passes three checks before it is signed. If any fails, the client refuses to pay and the call fails.

- **Total budget:** spend in the log plus this payment must stay within `FLASHPOINT_BUDGET_USD` (default $8).
- **Per-call ceiling:** each call sets `max_usd` (e.g. $0.60 for create_and_run, $0.02 for status polls). A higher asking price is refused.
- **Hard cap:** no single payment over $1, enforced by the x402 client.

Every payment is appended to `results/flashpoint_spend.jsonl` (time, tool, USD, network).

### Commands

These spend real USDC.

```bash
python3 flashpoint_setup.py                               # once: create the backtest survey ($0.50); already done
python3 flashpoint_backtest.py --towns "Otis,Lenox" --n 50 # one create_and_run per town ($0.60 each)
```

`flashpoint_setup.py` builds the 18-question survey via `tool_survey` and stores its `survey_id` in `results/flashpoint_state.json`. It does nothing if a survey id is already saved.

`flashpoint_backtest.py` starts `panel` create_and_run for each town, polls `panel` status every 60 seconds, and saves the finished job to `results/flashpoint_runs/<Town>.json`. Job ids are saved as soon as a run starts, so re-running resumes polling instead of paying again, and towns with a saved result are skipped.

```bash
python3 flashpoint_score.py --fetch   # one tool_survey call ($0.50) to pull answer counts for towns not yet fetched
python3 flashpoint_score.py           # free: re-score from results/flashpoint_freqs.json
```

`flashpoint_score.py --fetch` asks Flashpoint's survey agent (`tool_survey`) for each finished panel run's answer counts and saves them to `results/flashpoint_freqs.json`. Scoring writes `results/flashpoint_scorecard.json`.

### Live "Ask a town" on Flashpoint

`townai/fp_live.py` puts a reporter's new question to a town's **saved Flashpoint panel** (the one `flashpoint_backtest.py` built; ids are read from `results/flashpoint_runs/`) through Flashpoint's MCP `chat` tool, which can ask an existing synthetic panel a single question. Each call costs $0.01 (`max_usd=0.02`) and takes about 30 seconds. The reply is saved to `results/fp_live_cache/` before it is parsed, keyed by (panel, question), so asking again, or fixing the parser, never pays twice. The parser reads the 5-point answer counts and 3–4 persona quotes from Flashpoint's reply.

Pulse mode asks all 8 panels in parallel (~$0.08) and shifts the town by (poll − vote-weighted Flashpoint 8-town average), as backtested. Trust labels come from the Flashpoint backtest, not the Claude one.

Single-question asks to one panel are fast. (The 300-second limit we hit in an earlier test came from a heavy multi-panel request for answer frequencies, not from this use.)

Example run (real, cached): North Adams, *"Should North Adams add paid parking downtown on weekends?"*
- Cold: **38% yes**, labeled **rough guess** (North Adams' Flashpoint raw track record: 15.6 pts).
- Pulse with a 35% county poll: **31% yes**, range 26–36%, labeled **reliable** (Flashpoint + poll track record: 4.9 pts).
- Quotes from Flashpoint's simulated residents, e.g. a 63-year-old retired nurse: *"With fixed retirement income I notice every extra fee, so paid weekend parking would just make me think twice about coming in."*

### Checking spend

```bash
cat results/flashpoint_spend.jsonl
python3 -c "from townai.flashpoint import spent_so_far; print(f'\${spent_so_far():.2f}')"
```

The log counts only payments this client signed. Check the wallet on a Base block explorer for the on-chain truth.

### Troubleshooting

- **`SSL: CERTIFICATE_VERIFY_FAILED`** (common with python.org Python on macOS, which ships without system certificates): make sure `certifi` is installed. The client already uses certifi's bundle for its own requests; for anything else, set `export SSL_CERT_FILE=$(python3 -m certifi)` or run `Install Certificates.command` in the Python application folder.
- **Payment refused ("budget" or "price")**: a spend guard fired. Check the log; raise `FLASHPOINT_BUDGET_USD` only on purpose.
- **401 on `/mcp`**: the JWT expired or the wallet variables are wrong. The client re-authenticates on its own when the token is near expiry; check `.env`.
- **HTTP 402 that never clears**: the wallet has no or too little USDC on Base.

## Methods

All four methods are scored only on questions they did not see (3-fold cross-validation by question).

Mean errors below are the **Claude stand-in baseline** (Claude Sonnet 5.5 simulating each panel, 32 towns).

| Method | Description | Claude stand-in mean error (pts) | Flashpoint mean error (pts) |
|---|---|---|---|
| `raw` | AI gets public town facts only | 13.8 | 15.7 (8 towns; Claude on same 8: 13.3) |
| `bias_fix` | raw + that town's average miss on the training questions | 14.1 | not planned |
| `anchored` | AI is shown the town's real answers to the training questions | 13.0 | not planned |
| `pulse_boost` | raw, shifted so the county total matches a ~300-person county poll on the same question (simulated from the other 31 towns' real results) | 6.6 | 7.2 (8 towns; Claude on same 8: 6.7) |

Flashpoint was scored on 8 towns (raw and pulse-boosted), with the Claude stand-in baseline recomputed on the same 8 towns for a like-for-like comparison. See [Flashpoint results](#flashpoint-results-8-towns).

Trust labels are based on a town's mean error: ≤5 pts **reliable**, ≤8 **use with caution**, >8 **rough guess**.

- `trust` uses `anchored` (a cold question with no poll).
- `trust_pulse` uses `pulse_boost`.

## Flashpoint results (8 towns)

Source: `results/flashpoint_scorecard.json`. One Flashpoint synthetic panel per town, 50 personas each, all 18 questions. Flashpoint's run metadata describes the panels as **uncalibrated** and answered by model `gpt-5.4-mini`. Each panel's 5-point answers are converted to % yes the same way as the Claude engine (definitely/probably yes = yes, torn = half).

Mean miss vs real town results (pts):

| Town | 2024 ballots | Flashpoint raw | Claude raw | Flashpoint + poll | Claude + poll |
|---|---|---|---|---|---|
| Pittsfield | 20,946 | 17.1 | 14.5 | 6.0 | 5.4 |
| North Adams | 5,727 | 15.6 | 13.0 | 4.9 | 5.5 |
| Williamstown | 3,642 | 14.1 | 12.2 | 7.2 | 6.5 |
| Lenox | 3,297 | 14.0 | 13.4 | 7.1 | 5.1 |
| Lee | 3,258 | 17.7 | 12.3 | 5.9 | 5.0 |
| Becket | 1,247 | 15.3 | 11.7 | 6.8 | 9.8 |
| Otis | 1,073 | 18.4 | 12.5 | 9.2 | 5.4 |
| Mount Washington | 125 | 13.4 | 17.1 | 10.6 | 10.7 |
| **All 8** | | **15.7** | **13.3** | **7.2** | **6.7** |

What this shows:

- **Out of the box, Flashpoint's uncalibrated town panels miss by about 16 points**, the same small-group problem Pew described. Raw Flashpoint was worse than the Claude stand-in in 7 of 8 towns (all but Mount Washington).
- **With the ~300-reader poll, both land near 7: Flashpoint 7.2, Claude 6.7.** Flashpoint + poll beat Claude + poll in 3 towns (North Adams, Becket, Mount Washington); Claude was better in the other 5.
- **Same question-level failure.** Flashpoint's panels said 87–97% yes on nurse-staffing limits (8-town average 91%); real support was 23–31% (average 27%). Other large misses, as 8-town averages: auditing the Legislature 94% vs 67% real, raising the tipped minimum wage 72% vs 43%, auto right-to-repair 94% vs 74%, recreational marijuana 78% vs 60%. Like the Claude engine, it misses in every town at once, which is what a county poll on the same question corrects.
- Flashpoint's docs say panels can be calibrated against real data. That is exactly the data Berkshire Pulse would supply; these runs used none.

Caveats specific to this run:

- **8 towns is a small test.** Per-town differences of a point or two are within noise.
- **Answer counts came from Flashpoint's survey agent** (one `tool_survey` call). Every question summed to 50 except one Otis question (49) and one Pittsfield question (54). Scoring normalizes each question by its own total.
- **The poll-boost here is limited to the 8 scored towns**, because only they have Flashpoint panels. For each target town, both the simulated 300-person poll and the AI's estimate cover the other 7 scored towns, for Flashpoint and Claude alike (the target town's own real answer is never used). That's why Claude's 8-town pulse number (6.7) differs from its 32-town run (6.6).

**Raw evidence kept in `results/`:** `flashpoint_state.json` and `flashpoint_runs/` hold Flashpoint's full responses, `flashpoint_freqs_raw.txt` is the survey agent's reply the counts were parsed from, `flashpoint_spend.jsonl` logs every settled payment, and `fp_*.log` are the run logs, including the first parallel attempt that failed (one shared MCP session; nothing was charged).

**Spend safeguards:** a per-call price ceiling, a $1 maximum per payment, and a total budget (`FLASHPOINT_BUDGET_USD`, default $8). Payments still in flight count against the budget, so parallel calls in one process can't overshoot it together.

**Cost actually charged: $5.91 USDC in total** (sum of `results/flashpoint_spend.jsonl`). The backtest was $5.81: the survey ($0.50), 8 panel runs (8 × $0.60 = $4.80), one results pull ($0.50), and one $0.01 `chat` test. The remaining $0.10 is live "Ask a town" questions at $0.01 per town panel. Failed calls were not charged, because Flashpoint settles only on success. Putting the other 24 towns on Flashpoint would cost about $15 more (24 × $0.60 + $0.50), beyond the $8 budget cap.

## Plugging in real Berkshire Pulse results

Pulse results use the same schema as the ballot data.

1. Add the question to `data/questions.json`:
   ```json
   {"id": "PULSE2027-001", "year": 2027, "text": "Should North Adams set a 2-hour parking limit on Main Street?",
    "label": "Main St parking limit", "source": "Berkshire Pulse, Jan 2027"}
   ```
2. Append one row per town to `data/ground_truth.csv`:
   ```
   North Adams,PULSE2027-001,41.5,87,Berkshire Pulse
   ```
   The `yes_pct` value is the weighted % yes among that town's respondents, and `n` is the number of respondents. The backtest's simulated poll uses `n` as a weight.
3. Run `python3 run_backtest.py` again. The scorecard and trust labels now include the new question.

Things to know:

- The backtest expects a `ground_truth.csv` row for **every town × question**. Either collect all 32 towns, or limit the run with `--towns` to the towns you have.
- Adding a question changes the raw prompts (they list every question) and the fold assignment, so **most of the cache is invalidated** and the next run costs about the same as a fresh one.
- `data/build_data.py` regenerates the files from `data/raw/` and will **drop** hand-added Pulse rows. Keep them in a separate file and re-append them after a rebuild.
- In the current backtest, `pulse_boost` simulates the county poll from other towns' results. With a real Pulse poll, use the poll's weighted county-wide % yes as the level instead. That's a small change in `run_backtest.py`, and it isn't wired up yet.

## Caveats

- Voters are not all residents.
- Ballot campaigns move votes in ways surveys don't.
- The model may partly remember historical results. New Pulse questions avoid this.
- 50-person synthetic panels add sampling noise.
- The Flashpoint comparison, and the live Flashpoint tool, cover only 8 towns.
- Berkshire Pulse is a proposal; it does not exist and the Eagle has not agreed to it.
- The simulated poll assumes random sampling. Real reader panels need weighting.
