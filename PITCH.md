# AI Towns: Berkshire County, checked against real residents

**Flashpoint AI x The Berkshire Eagle**: an AI town for each of Berkshire County's 32 towns ("AI North Adams", "AI Lenox"), built on Flashpoint's synthetic respondents. Each one is scored against real residents and comes with a public scorecard and a plain trust label on every answer.

**How it's wired:** our agent calls Flashpoint's MCP server directly, signs in with a wallet, and pays per call in USDC over x402. No accounts, no contracts; a 50-resident town panel costs $0.60. Our first full backtest used Claude as a stand-in for Flashpoint; those numbers are the **Claude stand-in baseline** below. We then ran Flashpoint's own panels for 8 towns and scored them the same way ($5.81), and the live "Ask a town" tool now asks those 8 panels new questions through Flashpoint at $0.01 a town. Total actually charged so far: **$5.91 USDC**.

---

## The key finding

**When the AI gets a question wrong, it gets it wrong in nearly every town at once.** In the Claude stand-in baseline, we backtested AI stand-ins for all 32 towns against 18 real ballot questions:

- The AI thought about **100%** would back letting the State Auditor audit the Legislature. The real figure was **66–69%**.
- It thought **70–80%** would back nurse-staffing limits. After a heavy opposition campaign, the real figure was **26–28%**.

Flashpoint's own panels showed the same failure: on nurse-staffing limits they said **87–97%** yes across 8 towns; the real figure was **23–31%**.

These are misses on the question itself, not on the town, so a town's own track record can't fix them. A small amount of real data on the same question can. A quick county-wide reader poll of about 300 people cut the error in half, **from 13.8 to 6.6 points**.

So the product we're pitching is not "AI instead of a panel". It is **a small panel plus AI, giving town-level answers the panel alone can't give.** A 300-person county poll can't tell you what Tyringham thinks. With AI, it can tell you within about 5 points.

## The problem

Flashpoint sells synthetic respondents: an AI that answers surveys as a given type of person. They work reasonably well for national opinion but badly for small, specific groups such as a single town. Per a Pew study this fall, AI answers were off by about 11 points on average, with errors getting larger and less predictable as the group got smaller. Local newsrooms need answers about exactly those small groups, and they can't afford to poll each town.

## The idea (refined by what we found)

1. **AI towns.** Each Berkshire town gets a 50-resident Flashpoint synthetic panel that answers any survey question on a 5-point scale, converted to % yes.
2. **Berkshire Pulse.** The Eagle's reader panel runs quick county-wide polls. Each poll sets the overall level for a question, and the AI town models split that level across the 32 towns (small-area estimation).
3. **Public scorecard and trust labels.** Every town carries a running accuracy record, and every answer is labeled **reliable** (≤5 pts typical error), **use with caution** (≤8), or **rough guess** (>8).

## What we proved with real data

Ground truth is the real town-level results of 18 Massachusetts statewide ballot questions from 2016–2024, for all 32 Berkshire towns (576 town-by-question results from electionstats.state.ma.us), rephrased as survey questions. Every number below comes from questions the method did not see (3-fold cross-validation by question).

**Claude stand-in baseline** (Claude Sonnet 5.5 simulating each panel, all 32 towns):

| Method | What the AI gets | Mean error (pts) |
|---|---|---|
| Raw AI (what's sold today) | Public town facts only (2024 turnout, presidential split) | **13.8** |
| Track-record bias fix | Raw AI shifted by the town's average past miss | **14.1** |
| Anchored | The town's real past answers included in the prompt | **13.0** |
| **Pulse-boosted** | **Raw AI, with the level set by a ~300-reader county poll on the same question** | **6.6** |

**Flashpoint synthetic respondents** (8 towns spanning sizes: Pittsfield, North Adams, Williamstown, Lenox, Lee, Otis, Becket, Mount Washington; one 50-persona Flashpoint panel per town, same 18 questions, same out-of-sample scoring). Flashpoint's run metadata describes these panels as uncalibrated, answered by `gpt-5.4-mini`.

| Method | Flashpoint mean error (pts) | Claude stand-in, same 8 towns (pts) |
|---|---|---|
| Raw | **15.7** | 13.3 |
| Pulse-boosted | **7.2** | 6.7 |

- **Out of the box, Flashpoint's uncalibrated town panels miss by about 16 points.** That's the problem Pew described. Raw Flashpoint was worse than the Claude stand-in in 7 of 8 towns (all but Mount Washington).
- **The calibration loop is the product.** A ~300-reader poll on the same question cuts Flashpoint's miss from 15.7 to **7.2**, close to the Claude stand-in's 6.7. With the poll, Flashpoint was better in 3 towns (North Adams 4.9, Becket 6.8, Mount Washington 10.6) and Claude in the other 5.
- **Same question-level misses.** 8-town averages, Flashpoint vs real: nurse-staffing limits 91% vs 27%, auditing the Legislature 94% vs 67%, tipped minimum wage 72% vs 43%, auto right-to-repair 94% vs 74%.
- **Flashpoint's docs say panels can be calibrated against real data.** Berkshire Pulse is exactly that data. These runs used none.
- **8 towns is a small test**, so a point or two between towns is noise. Answer counts were pulled through Flashpoint's survey agent; every question summed to 50 except one Otis question (49) and one Pittsfield question (54), and scoring normalizes by each question's total.

Cost of the 8-town Flashpoint backtest: **$5.81 USDC** (survey $0.50, 8 panels × $0.60, one results pull $0.50, one $0.01 test). With the live questions asked since, total spend is **$5.91** (`results/flashpoint_spend.jsonl`). Flashpoint settles only on success, so failed calls cost nothing.

The simulated poll draws 300 voters from the other 31 towns' real results. The target town's own result is never used.

**Town scorecard, with a Pulse poll (Claude stand-in baseline):**
- **Reliable:** Lee 4.0, Lenox 4.8, Otis 5.0, Tyringham 5.0
- **Use with caution:** 25 towns, including North Adams 5.5 and Pittsfield 5.7
- **Rough guess:** Becket 9.0, New Ashford 8.4 (164 voters), Mount Washington 10.1 (125 voters)

**Without a poll (cold question):** all 32 towns are "rough guess" (anchored error 11.0–16.3). That's why the labels matter.

Running the full Claude stand-in backtest (128 panels of 50 residents) cost about 209k input and 412k output tokens, roughly **$4.50**, and took about 5.5 minutes.

## Demo flow

The live tool runs on Flashpoint. For the 8 towns with Flashpoint panels (Pittsfield, North Adams, Williamstown, Lenox, Lee, Becket, Otis, Mount Washington), a question goes to that town's saved Flashpoint panel through Flashpoint's MCP `chat` tool: about 30 seconds and $0.01, paid in USDC over x402. Answers are cached, so a repeat is free. The other 24 towns answer from the Claude baseline, and a toggle ("⚡ Flashpoint panel" / "Claude baseline") switches engines.

1. Open the **town scorecard**: every town with its measured error and trust label, and the 8-town Flashpoint results.
2. A reporter on deadline asks **"AI North Adams"**, engine set to Flashpoint panel: *"Should North Adams add paid parking downtown on weekends?"*
3. **Cold (no poll yet):** North Adams' Flashpoint panel says **38% yes**, with a short summary of what divides residents and quotes from simulated residents. The label says **rough guess**: uncalibrated, this panel has missed North Adams by 15.6 points.
4. **Pulse mode:** the reporter enters a county-wide poll result, here **35% yes**. The tool asks all 8 Flashpoint panels in parallel (about $0.08) and shifts North Adams by the gap between the poll and the panels' vote-weighted average, the method we backtested. North Adams comes out at **31% yes, likely range 26–36%**, labeled **reliable** (its Flashpoint + poll track record is 4.9 points).
5. The quotes, from Flashpoint's simulated residents:
   - 63-year-old retired nurse: *"With fixed retirement income I notice every extra fee, so paid weekend parking would just make me think twice about coming in."*
   - 28-year-old restaurant worker: *"I work downtown odd hours as a line cook, so paid parking on weekends feels like another cost."*
6. Every screen says: *AI estimate, not a poll. For anything important, ask real people.* The reporter can use the cold number to frame interviews, and cite the poll-boosted one with its label.

## Why the Berkshire Eagle

**A paper that bet on staying local.** The Berkshire Eagle has published daily since 1892, and the Miller family owned it from 1891 to 1995. Then came two decades of chain ownership and newsroom cuts: under MediaNews, a newsroom of about 40 was cut by more than 25%. On May 1, 2016, a group of local Berkshire County investors, publisher Fredric Rutberg among them, bought the paper back, and they added newsroom staff and investigative capacity rather than cutting it.

**A 32-town beat with no town-level polling.** The Eagle covers every town in Berkshire County, from Pittsfield (20,946 ballots in 2024) to Mount Washington (125). No poll breaks out a single Berkshire town. Between elections, reporters gauge town opinion from select board meetings, letters to the editor and whoever answers the phone, so the loudest voices end up standing in for the whole town.

**A reporter's week with Town Twins** (illustrative; the AI numbers are from our real Flashpoint run, and Berkshire Pulse is proposed, not running):
- *Monday:* North Adams officials float paid weekend parking downtown. Half an hour later the reporter asks AI North Adams: Flashpoint's panel says 38% yes, labeled *rough guess*. That's good for deciding whom to interview, not for print.
- *Tuesday:* a Berkshire Pulse poll asks about 300 readers county-wide the same question.
- *Wednesday:* with the poll at 35%, North Adams comes out at 31% yes (26–36%), labeled *reliable*. The story can quote it, with the label.
- *Later:* when residents actually weigh in, the miss is scored and published on the town scorecard, for every town.

**Why it's the right first partner.**
- *Mission fit.* Owners who bought the paper to keep Berkshire news local; town-by-town opinion is that mission in data form.
- *Readers to build on.* Pulse would turn readers into contributors who can watch their answers sharpen their own town's scorecard.
- *A natural test bed.* 32 towns with public voting records and Town Meetings, from a city to a town of 125 voters: exactly the small-group range where synthetic respondents struggle.
- *A copyable model.* If it works in the Berkshires, the same playbook fits any local paper with a reader panel.

**What the Eagle gets.** Fast town-level estimates on deadline, each with an honest label; one county poll turned into a 32-town map of opinion; a reason for readers to join Pulse ("your town's voice"); and a recurring story in the monthly scorecard, including the misses.

**How it could be funded and sustained.** This is a possibility, not an arrangement. The Eagle already runs a hybrid for-profit/nonprofit model: the Berkshire Eagle Local Journalism Fund, with the Berkshire Taconic Community Foundation, takes donations to fund coverage of education, health, economic development, and arts and culture. A civic project that measures what each town thinks about local issues could plausibly fit that model. The running costs on the AI side are small (cents per question; about $0.60 per new town panel), so the real cost is recruiting and weighting the reader panel. Whether any of this fits the Fund is for the Eagle and its donors to decide.

**What this is not.** The Eagle has not signed on to anything. Berkshire Pulse is our proposal and does not exist. Our ask is a conversation about a pilot.

Sources: [The Berkshire Eagle (Wikipedia)](https://en.wikipedia.org/wiki/The_Berkshire_Eagle); [Nieman Lab, Jan 2018](https://www.niemanlab.org/2018/01/local-owners-bought-this-newspaper-back-from-a-cost-cutting-national-chain-next-step-bringing-back-the-readers/); [WGBH, June 2019](https://www.wgbh.org/news/local/2019-06-19/a-newspaper-bucks-layoff-trend-and-hopes-readers-respond). Ballot counts: MA Secretary of State, 2024.

## What Flashpoint gets

- **Proof, not claims:** the first public, town-level accuracy record for synthetic respondents, measured, published and updated, so buyers can see where it works and where it doesn't.
- **A calibration engine:** every Pulse wave adds real answers for every town, so every AI town gets measurably better.
- **A repeatable product:** the same panels + poll + scorecard playbook for any local paper with a reader panel.
- **Readers and towns win too:** small towns that never get polled show up in coverage, with honest error bars.

## Why competitors can't copy it

- **Proprietary local ground truth.** Only the Eagle's reader panel produces fresh, town-tagged Berkshire answers. Anyone can call an LLM, but nobody else can check its answers against these residents.
- **A public track record that compounds.** Each Pulse poll is both a product input and a new scorecard entry. Months of published, town-by-town accuracy can't be produced on demand.
- **Trust built on honest labels.** A newsroom brand that publishes its own misses is hard to undercut with an unlabeled competitor.

## Roadmap

1. **Launch the Berkshire Pulse panel.** Pulse results go into the same `ground_truth.csv` schema the backtest already uses.
2. **Monthly public scorecard.** Re-score every town and publish the changes, including the misses.
3. **Weighting.** Weight reader-panel responses by town, age, and party so the poll level reflects the population and not just Eagle readers.
4. **Expand** to other Eagle-type local papers: same engine, new county, new panel.

## Honest caveats

- **Voters are not all residents.** Ballot results measure people who voted, not every adult.
- **Campaigns move votes in ways surveys don't.** The nurse-staffing collapse partly reflects a heavy opposition campaign, and some "error" is real opinion change before election day.
- **The model may partly remember historical results.** New Pulse questions about events after training remove this risk.
- **50-person synthetic panels add sampling noise.**
- **The Flashpoint comparison is 8 towns.** It's a small test, run on uncalibrated panels, and the live Flashpoint tool covers the same 8. Putting the other 24 towns on Flashpoint would cost about $15 more (24 × $0.60 + $0.50), beyond our current $8 budget cap.
- **Berkshire Pulse doesn't exist yet.** It is our proposal; the Eagle has not agreed to it.
- **The simulated poll assumes random sampling.** Real reader panels are self-selected and need weighting before the poll-boost numbers hold.

---

## 60-second demo script

> **(0–10s)** "Synthetic respondents (AI answering surveys as a type of person) do fine nationally. Per a Pew study this fall, they're off by about 11 points on average, and worse for small groups. Local news is entirely small groups."
>
> **(10–25s)** *[Scorecard on screen]* "We built an AI stand-in for every one of Berkshire County's 32 towns and scored it against real results from 18 ballot questions. In our Claude stand-in baseline, raw AI was off by 13.8 points. Our biggest finding: its misses are about the question, not the town. It thought nearly everyone would back auditing the Legislature. Real support was about two-thirds, in every town. We ran Flashpoint's own panels on 8 towns: uncalibrated, they missed by 15.7, with the same question-level misses."
>
> **(25–45s)** *[Live tool, engine "Flashpoint panel": ask "AI North Adams": "Should North Adams add paid parking downtown on weekends?"]* "Here's a reporter on deadline. This goes to North Adams' own Flashpoint panel over MCP, thirty seconds, one cent. Cold, it says 38% yes, and the label says rough guess, because uncalibrated it has missed North Adams by 15.6 points. Now enter a 35% county poll. Flashpoint asks all eight town panels, the poll sets the level, and North Adams comes out at 31%, range 26 to 36, labeled reliable. A simulated retired nurse says every extra fee makes her think twice about coming in."
>
> **(45–60s)** "A small reader panel plus AI gives town-level answers the panel alone can't. The Eagle, locally owned since 2016 with a 32-town beat and no town polling, is the natural first partner for a Berkshire Pulse pilot; that panel is our proposal. Flashpoint gets the first public town-level accuracy proof. Everything you saw cost $5.91 in Flashpoint calls, paid per call."
