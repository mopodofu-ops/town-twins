# AI Towns: Berkshire County, checked against real residents

**Flashpoint AI x The Berkshire Eagle**: an AI town for each of Berkshire County's 32 towns ("AI North Adams", "AI Lenox"), built on Flashpoint's synthetic respondents. Each one is scored against real residents and comes with a public scorecard and a plain trust label on every answer.

**How it's wired:** our agent calls Flashpoint's MCP server directly, signs in with a wallet, and pays per call in USDC over x402. No accounts, no contracts; a 50-resident town panel costs $0.60. Our first full backtest used Claude as a stand-in for Flashpoint; those numbers are the **Claude stand-in baseline** below. We then ran Flashpoint's own panels for 8 towns and scored them the same way, for **$5.81 USDC** actually charged.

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

Cost actually charged on-chain: **$5.81 USDC** (survey $0.50, 8 panels × $0.60, one results pull $0.50, one $0.01 test). Flashpoint settles only on success, so failed calls cost nothing.

The simulated poll draws 300 voters from the other 31 towns' real results. The target town's own result is never used.

**Town scorecard, with a Pulse poll (Claude stand-in baseline):**
- **Reliable:** Lee 4.0, Lenox 4.8, Otis 5.0, Tyringham 5.0
- **Use with caution:** 25 towns, including North Adams 5.5 and Pittsfield 5.7
- **Rough guess:** Becket 9.0, New Ashford 8.4 (164 voters), Mount Washington 10.1 (125 voters)

**Without a poll (cold question):** all 32 towns are "rough guess" (anchored error 11.0–16.3). That's why the labels matter.

Running the full Claude stand-in backtest (128 panels of 50 residents) cost about 209k input and 412k output tokens, roughly **$4.50**, and took about 5.5 minutes.

## Demo flow

1. Open the **town scorecard**: a county-wide list of towns, each with its measured error and trust label.
2. A reporter on deadline asks **"AI North Adams"**: *"Would you support a 2-hour parking limit on Main Street?"*
3. The answer comes back as **% yes**, a 2–3 sentence summary of what divides residents, and sample resident quotes.
   Today the live answer comes from the Claude engine. Flashpoint's `chat` endpoint timed out at 300 seconds in our testing, and a fresh per-question Flashpoint panel run costs about $1.10 and takes minutes.
4. Next to it is the **trust label**. With no Pulse poll yet, North Adams is a **rough guess** (about 11 points of typical error). Once a quick Pulse poll has run on the question, it becomes **use with caution** (about 5.5 points).
5. The reporter can write *"an AI estimate, rough guess"* or wait for the poll. Either way the story is honest about how reliable the number is.

## What each partner gets

- **Flashpoint AI:** the first public, town-level accuracy proof for synthetic respondents. It's measured, published, and updated, so buyers can see exactly where the product works and where it doesn't. It's also a repeatable "small panel + AI" product to sell to other markets.
- **The Berkshire Eagle:** fast, labeled town-level estimates on deadline. A reason for readers to join Berkshire Pulse ("your town's voice"). A recurring story in the monthly scorecard.
- **Readers and towns:** small towns that never get polled finally show up in coverage, with honest error bars.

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
- **The Flashpoint comparison is 8 towns.** It's a small test, run on uncalibrated panels.
- **The simulated poll assumes random sampling.** Real reader panels are self-selected and need weighting before the poll-boost numbers hold.

---

## 60-second demo script

> **(0–10s)** "Synthetic respondents (AI answering surveys as a type of person) do fine nationally. Per a Pew study this fall, they're off by about 11 points on average, and worse for small groups. Local news is entirely small groups."
>
> **(10–25s)** *[Scorecard on screen]* "We built an AI stand-in for every one of Berkshire County's 32 towns and scored it against real results from 18 ballot questions. In our Claude stand-in baseline, raw AI was off by 13.8 points. Our biggest finding: its misses are about the question, not the town. It thought nearly everyone would back auditing the Legislature. Real support was about two-thirds, in every town. We ran Flashpoint's own panels on 8 towns: uncalibrated, they missed by 15.7, with the same question-level misses."
>
> **(25–45s)** *[Type into "AI North Adams": 2-hour parking limit on Main Street]* "So here's a reporter on deadline. AI North Adams answers with a percentage, what divides residents, and quotes. Next to it is the label: rough guess. We don't hide that. Add a quick 300-reader Berkshire Pulse poll on the same question and the error drops from 13.8 to 6.6, and Flashpoint's from 15.7 to 7.2. North Adams becomes 'use with caution', and Lee and Lenox become 'reliable'."
>
> **(45–60s)** "A small reader panel plus AI gives town-level answers the panel alone can't. Flashpoint gets the first public town-level accuracy proof, and the Eagle gets fast, honestly labeled numbers. The full Claude stand-in backtest cost four and a half dollars, and the 8-town Flashpoint run cost $5.81, paid per call."
