# Town Twins - presentation script
22 slides, about 14:54 spoken. Words in *asterisks* are the ones to stress.

## [0:00] Slide 1: Town Twins

_(about 22 s)_

Hi, we're the Town Twins team. Flashpoint sells AI people who answer surveys. The Berkshire Eagle needs to know what *individual towns* think. We built an AI stand-in for every one of Berkshire County's 32 towns, checked each one against how real residents actually voted, and published every town's track record, including where it fails. Let's start with the problem.

## [0:22] Slide 2: Synthetic respondents are fast and cheap, and wrong about small places

_(about 36 s)_

Synthetic respondents are fast and cheap, but they get worse as the group gets smaller. An AI can play a retired teacher and answer a survey in seconds for almost nothing. That works passably for what Americans in general think. A Pew study this fall found AI answers off by about *11 points* on average, with errors growing as the group shrinks. Local news is nothing but small groups. Berkshire County has 32 towns, and many have fewer than 1,000 voters. Nobody can afford to poll Otis or Tyringham every week. So here's what we set out to do.

## [0:58] Slide 3: The Berkshire Eagle: 32 towns, no town-level polling

_(about 45 s)_

Our partner in this story is The Berkshire Eagle. It has published daily since 1892, and the Miller family owned it for over a century. Then came two decades of chain ownership and newsroom cuts; at one point a newsroom of about 40 was cut by more than a quarter. In 2016, local Berkshire investors bought it back and added reporters and investigative capacity. Its beat is 32 towns, from Pittsfield, with almost 21,000 ballots cast in 2024, to Mount Washington, with 125. No poll breaks out a single Berkshire town. So reporters lean on select board meetings, letters, and whoever picks up the phone, and the loudest voices stand in for the whole town. That's the gap we set out to fill.

## [1:43] Slide 4: Build an AI version of each town, then keep checking it against real people

_(about 36 s)_

The idea: build an AI version of each town, and never stop checking it against real people. It's a five-step loop. Ask real residents through the Eagle's Berkshire Pulse reader panel. Ask "AI North Adams" the same question. Compare: if real says 62% yes and the AI says 55%, it was 7 points off. Calibrate, and retest only on questions it hasn't seen. Then publish the scorecard. The output is a warning label on every answer: reliable, use with caution, or rough guess, based on that town's real record. Pulse doesn't exist yet, so here's how we tested it today.

## [2:19] Slide 5: We built it and tested it on real data from all 32 towns

_(about 47 s)_

We built it and tested it on real data from all 32 towns. Until Pulse exists, our ground truth is how residents actually voted: 18 Massachusetts statewide ballot questions from 2016 to 2024, town by town. That's *576* real results from the Secretary of State. In our baseline run, a language model built 50 realistic residents per town, with age, work, politics, and year-round versus second-home, and answered each question as each of them would. Every number we show is scored only on questions the method hadn't seen, using 3-fold cross-validation. That baseline cost *$4.54* and took about five minutes. On top of it, eight towns now have their own Flashpoint panel, and the reporter tool you'll see asks those panels live. Here's how we plugged into Flashpoint.

## [3:06] Slide 6: Running on Flashpoint's MCP: their panels, scored against real residents

_(about 57 s)_

We connected the same backtest to Flashpoint's actual product through their MCP server. No account, no API key: our agent signs a login challenge with a wallet and pays each call in USDC over *x402*, behind hard spend caps. We ran one 50-persona Flashpoint panel for each of eight towns, Pittsfield down to Mount Washington. Flashpoint's own metadata calls these panels uncalibrated. Out of the box they missed real residents by *15.7 points*, worse than our Claude baseline's 13.3, and worse in seven of eight towns. They made the same misses on the question itself: about 91% yes on nurse-staffing limits, where real support was 27%. Add the 300-reader poll and Flashpoint drops to *7.2*, close to Claude's 6.7. That calibration loop is the product. Eight towns is a small test. The backtest run cost $5.81; counting the live questions we've asked since, we've paid Flashpoint $5.91 in total. Here's what the baseline showed across all 32 towns.

## [4:03] Slide 7: Out of the box, the AI town misses by 13.8 points, and the usual fixes barely help

_(about 36 s)_

Out of the box, the AI town misses by *13.8 points*, and the usual fixes barely help. We tried correcting each town by its average past miss: 14.1, actually a bit worse. We tried showing the AI the town's real past answers: 13.0, barely better. In other words, knowing a town's history doesn't help much. What worked was adding a small real poll, about 300 readers county-wide, on the *same* question. That cut the average miss to *6.6 points*, roughly in half, measured on questions the method never saw. The interesting part is why the first two fixes failed.

## [4:39] Slide 8: The key finding: the AI misses on the question, in every town at once

_(about 40 s)_

Here's our key finding: when the AI misses, it misses on the question, in every town at once. Look at nurse staffing limits in 2018. The AI said 78% yes county-wide. Real voters said *26%*, after a heavy opposition campaign. Auditing the Legislature: the AI said 100%, real was 69%. Auto right-to-repair: 100% versus 72%. These misses show up in Lenox, in Adams, everywhere, because they're about the question, not the town. Campaigns, fine print and second thoughts move real people, and the AI can't see any of that. So a town's own track record can't fix it. A little real data on the same question can. That's the product.

## [5:19] Slide 9: The refined idea: a small real poll plus AI towns gives town-level answers

_(about 43 s)_

So we refined the idea: a small real poll plus AI towns gives town-level answers that neither gives alone. A 300-reader Pulse poll gives a solid county number, but only a handful of respondents in Tyringham or Otis. AI towns alone answer for every town instantly, but miss by 13.8. Put them together: the poll sets the county-wide level, the AI splits it across 32 towns, and the average miss drops to *6.6*. One caveat: in the backtest the poll is simulated from the other 31 towns' real results, so the target town's answer is never used. This isn't AI instead of a panel. The panel is what makes the AI usable. So here's what we're offering.

## [6:02] Slide 10: What we offer: Town Twins

_(about 47 s)_

So here's what we're offering: Town Twins, in three parts. One, Ask a town. A reporter types a question and in about 30 seconds gets a percent yes, a likely range, a trust label that says whether it's safe to publish, and quotes from simulated residents. It runs on each town's own Flashpoint panel, at a cent a question. Two, the calibration loop. A county poll of about 300 readers sets the level, and the AI towns split it by town. On Flashpoint's panels, that cut the error roughly in half, from *15.7* points to *7.2*. Three, the public scorecard: every AI town's track record against real results, published, weak towns included. What we sell isn't cheap opinion data. It's opinion data with an honest accuracy label. Here's that scorecard.

## [6:49] Slide 11: The public scorecard: honest, town by town

_(about 37 s)_

This is the public scorecard, town by town. Blue is raw AI, orange is with a Pulse poll. Every town drops, but not equally. With a poll, four towns earn "reliable": Lee at 4.0 points, Lenox, Otis, and Tyringham. Twenty-five are "use with caution," like North Adams at 5.5 and Pittsfield at 5.7. Three stay "rough guess": Becket, New Ashford, and Mount Washington, which cast just 125 ballots and misses by 10.1. Small towns are harder: under 600 voters, the average miss is *7.3*; over 3,000, it's 5.7. And without a poll, *no* town earns reliable. Let's zoom into one town.

## [7:26] Slide 12: Inside one town: AI North Adams, question by question

_(about 39 s)_

Inside one town: AI North Adams, question by question. Each row is a real ballot question. Black is how North Adams actually voted, blue is the raw AI, orange is with a county poll. Raw, the AI misses North Adams by *13.0 points*, and it leans too far toward yes. Nurse staffing is the starkest row: the AI said 80%, the town voted 28%, and with the poll it lands right on it. With the poll, the miss drops to *5.5*. That earns "use with caution": good enough to frame a story, not to print as a hard number without checking. Here's what a reporter actually sees.

## [8:05] Slide 13: The reporter's view: an answer in about 30 seconds, with a warning label

_(about 64 s)_

[Switch to the live tool.] This is the reporter's view, and it now runs on Flashpoint. Pick AI North Adams, leave the engine on "Flashpoint panel," and ask: "Should North Adams add paid parking downtown on weekends?" About 30 seconds and one cent later, North Adams' own Flashpoint panel answers. Cold, with no poll: *38% yes*, labeled *rough guess*, because uncalibrated, this panel has missed North Adams by 15.6 points. Now Pulse mode: enter a 35% county poll. Flashpoint asks all eight town panels, about eight cents, and the poll sets the level. North Adams lands at *31% yes*, range 26 to 36, labeled *reliable*: its Flashpoint-plus-poll record is 4.9 points. The quotes are Flashpoint's simulated residents: a 63-year-old retired nurse on a fixed income who'd "think twice about coming in," and a 28-year-old line cook for whom it's "another cost." Every screen says: AI estimate, not a poll. [If the call stalls, use the slide; it's a real saved run, and repeats are cached.] So what would a week at the Eagle look like?

## [9:09] Slide 14: A week at the Eagle with Town Twins

_(about 46 s)_

Here's how this could work in a real newsroom week. To be clear, this week is illustrative; only the AI numbers come from our real run. Monday, a story breaks: North Adams officials float paid weekend parking downtown. Half an hour later, a reporter asks AI North Adams. Flashpoint's panel says 38% yes, labeled rough guess: useful for deciding whom to interview, not for print. Tuesday, a Berkshire Pulse poll goes to about 300 readers county-wide. Pulse is our proposal; it doesn't exist yet. Wednesday, with the poll at 35%, North Adams comes out at 31%, range 26 to 36, labeled reliable, and the story can quote it with the label. Later, when residents actually weigh in, we score the miss and publish it for every town.

## [9:55] Slide 15: Why the Eagle is the right first partner

_(about 47 s)_

Why start with the Eagle? First, mission. Its local owners bought the paper back in 2016 to keep Berkshire news local, and they've invested in reporting since. Town-by-town opinion is that mission in data form. Second, readers. Pulse would turn readers into contributors who can watch their answers sharpen their own town's scorecard. Third, ground truth on its doorstep: 32 towns with public voting records and Town Meetings. Fourth, funding. The Berkshire Eagle Local Journalism Fund, with the Berkshire Taconic Community Foundation, already takes donations for coverage of education, health, economic development, and the arts. A civic opinion project could plausibly fit that model, though that's for the Eagle and its donors to decide. If it works here, other papers can copy it. So what changes for the Eagle?

## [10:42] Slide 16: What Town Twins changes for the Eagle

_(about 45 s)_

Here's what changes for the Eagle, in six ways. One, it covers the beat polls never reach: 32 towns, from Pittsfield's roughly 21,000 voters to Mount Washington's 125, where today the loudest voices stand in for the town. Two, reporters know when to trust the AI. North Adams parking was 38%, *rough guess*, with no poll, and 31%, *reliable*, with the reader poll. That protects the paper's credibility. Three, one poll becomes 32 local stories, a town-by-town map no other outlet can produce. Four, readers become contributors, building on the reader relationship the local owners have rebuilt since 2016. Five, it could fit the Local Journalism Fund model, though nothing is agreed. Six, the Eagle becomes the proof case other papers copy. And for Flashpoint?

## [11:27] Slide 17: What Flashpoint gets

_(about 42 s)_

Flashpoint gets four things. First, proof instead of claims. Every synthetic-research vendor says its respondents are accurate; Flashpoint would have the first public, town-by-town scorecard showing where they are and where they aren't, measured on its own panels. Second, a calibration engine. Every Pulse wave adds a real answer for every town, so every AI town gets measurably better, and the scorecard shows it. Third, a repeatable product: a small reader panel plus AI towns, offered to any local paper with readers willing to answer a few questions a month. Fourth, a moat. The scarce ingredient isn't the model, it's local ground truth, and competitors don't have it. Which is why this is hard to copy.

## [12:09] Slide 18: Why competitors can't easily copy this

_(about 35 s)_

Competitors can't easily copy this, because the scarce part isn't the model. It's local ground truth. Every synthetic-research vendor claims accuracy. None can prove it for a single town, because none has real Berkshire residents to check against. The track record compounds: each Pulse wave adds a new answer for all 32 towns, so the scorecard gets sharper month after month. And a scorecard that openly says "AI Mount Washington: don't trust it yet" is more credible than any marketing claim. The Eagle brings the readers; Flashpoint brings the models. Now, what we're honest about.

## [12:44] Slide 19: What we're honest about

_(about 46 s)_

Here's what we're honest about. First, voters aren't all residents. Ballot results are our stand-in, and Pulse will measure residents directly. Second, campaigns move votes. Some of the nurse-staffing miss is a real opinion shift a survey might not show. Third, and most important: the model may *remember* past election results, which would flatter it. So real-world error could be higher than what we've shown. Fresh Pulse questions fix that. Fourth, 50-person synthetic panels add roughly 7 points of noise, and our simulated poll assumes random sampling, while a real reader panel needs weighting. And Flashpoint covers only 8 of 32 towns so far, with answer counts that came back through Flashpoint's analysis agent rather than raw responses. So here's exactly what's real today, and what's proposed.

## [13:30] Slide 20: What's real today, and what's proposed

_(about 42 s)_

Let's be precise about what's real today and what's proposed. Built and tested: the 32-town scorecard against real ballot results; Flashpoint panels for eight towns, created and paid for through Flashpoint's MCP; the live Ask-a-town tool, running on those Flashpoint panels; and the calibration result, with the poll simulated from real ballot results. Total paid to Flashpoint so far: *$5.91*. Proposed: first, the Berkshire Pulse reader panel. It doesn't exist, and the Eagle hasn't signed on. Second, the other 24 towns on Flashpoint, about $15 more, beyond the $8 cap we set ourselves. Third, calibrating Flashpoint panels directly against real votes: Flashpoint supports calibrating an existing panel, and that's our next experiment. So here's the plan.

## [14:12] Slide 21: Roadmap and the ask

_(about 42 s)_

Our ask: partner with the Eagle on a Berkshire Pulse pilot. Month one, launch Pulse and recruit readers in every town. Month two, publish the first live scorecard, scored on fresh questions the AI could not have memorized. That's the real test of the caveat we just named. Month three, weight the panel to each town's population and put the tool in reporters' hands. Month six, take the playbook to a second paper. We bring a working engine, already running live on Flashpoint's own panels, and an honest scorecard. The panel turns it from a demo into the first synthetic-research product that can show its accuracy, town by town. Thank you. We'd love your questions.

## [14:54] Slide 22: Appendix: method in one slide

_(about 0 s)_

Backup slide, for Q&A only. Data: 18 Massachusetts statewide ballot questions from 2016 to 2024, town-level yes over yes-plus-no for all 32 towns, from electionstats.state.ma.us, with 2024 presidential results as public town facts. AI panel in our baseline run: 50 simulated residents per town, answering on a 5-point scale. % yes is the share answering 4 or 5, plus half the 3s. Four methods: raw, public facts only; bias fix, shifted by the town's mean training miss; anchored, with the town's real training answers in the prompt; and Pulse-boosted, raw plus the gap between a simulated 300-person county poll and the AI's county estimate, with the poll drawn from the other 31 towns. Scoring is 3-fold cross-validation by question, mean absolute error in points. Labels: up to 5 reliable, up to 8 caution, above 8 rough guess. Total backtest about 209 thousand input and 412 thousand output tokens, about $4.54.

---

# Q&A prep

**Q: How do I give the 6-minute version?**

Present 8 slides, about 5 minutes 55 seconds at 165 words a minute: Town Twins (22 s), Synthetic respondents (36 s), The Berkshire Eagle (45 s), Running on Flashpoint's MCP (57 s), The key finding (40 s), What we offer: Town Twins (47 s), The reporter's view demo (64 s), Roadmap and the ask (42 s). Skip everything else and keep it for Q&A: Build an AI version, We built it, Out of the box, The refined idea, The public scorecard, Inside one town, A week at the Eagle, Why the Eagle is the right first partner, What Town Twins changes for the Eagle, What Flashpoint gets, Why competitors can't copy, What we're honest about, What's real today, and the Appendix. Drop each kept slide's closing hand-off line where it names a skipped slide. Add three short bridges: after the demo, "in a newsroom week, the cold number frames Monday's interviews and the poll-boosted number prints Wednesday"; before the ask, "the Eagle's local owners and its Local Journalism Fund make it the natural first partner"; and in the ask, "to be clear, Berkshire Pulse is our proposal, the Eagle hasn't signed on, and fresh Pulse questions are the real test of memorization." If the live call stalls, talk over the demo slide; it is a saved real run.

**Q: Didn't the model just memorize these election results?**

It may partly have, and we say so on the caveats slide. If it did, that flatters the AI, so real-world error could be higher than 13.8 raw and 6.6 with a poll. Two things limit the worry: the raw AI still missed by 13.8 points, which is not what good recall looks like (it said 100% on auditing the Legislature, real was 69%), and the fix is built into the roadmap. Month two scores every town on fresh Pulse questions asked after the model's training, which it cannot have seen.

**Q: Ballot results aren't survey answers. Why is this a fair test?**

It's a stand-in, not the target. Ballots measure voters, not all residents, and campaigns move votes in ways a survey taken weeks earlier might not. Some of the nurse-staffing miss is probably a real opinion shift. We used ballots because they're the only real town-level answers to the same questions across all 32 towns, with no sampling error. Pulse is meant to replace them with real survey answers from residents.

**Q: Tiny towns like Mount Washington have 125 voters. Can this work there?**

Not well yet, and the scorecard says so. With a poll, towns under 600 voters miss by 7.3 points on average versus 5.7 for towns over 3,000. Mount Washington sits at 10.1 and New Ashford at 8.4, both labeled rough guess. Part of that is real noise: with 125 ballots, the town's own result swings a lot. We'd rather publish "don't trust it yet" than hide it.

**Q: What does this cost?**

Our Claude baseline backtest of all 32 towns cost about $4.54 in model usage and took about five minutes. Flashpoint has charged $5.91 in USDC on-chain in total: the 8-town backtest was $5.81 ($0.50 to create the survey, eight town panels at $0.60, $0.50 to pull the results, and a one-cent test), and the rest is live questions at a cent per town panel, about eight cents for a Pulse-mode question across all eight panels. Repeat questions are cached and free, and failed calls cost nothing because Flashpoint only settles on success. Putting the other 24 towns on Flashpoint would be about 24 times $0.60 plus a $0.50 results pull, roughly $15 more, which is beyond our current $8 budget cap. The expensive part is the Pulse panel itself.

**Q: How do you protect the privacy of Pulse readers?**

The method only needs the county-wide % yes for each question. So in our design, individual reader answers would stay with the Eagle, and only that aggregate number would reach the AI or Flashpoint. The scorecard publishes per-town accuracy of the AI, not what any reader said. The panel itself still needs a normal consent and data-retention policy before launch; that's the Eagle's to set, and we haven't built it yet.

**Q: Why not just poll every town?**

Cost and sample size. Polling 32 towns properly would take hundreds of respondents per town, including towns with a few hundred voters, every time a question comes up. A single 300-reader county poll gives a solid county number but only a handful of people in Tyringham or Otis. The AI's job is to split that county number across towns. With the poll it's within 6.6 points on average, versus 13.8 without.

**Q: Has the Eagle signed on?**

No. The Eagle hasn't agreed to anything, and nothing we've shown should suggest otherwise. Berkshire Pulse, the reader panel, is our proposal; it doesn't exist. Everything in the deck runs on public ballot data and Flashpoint's synthetic panels, and the week-at-the-Eagle slide is illustrative. The facts about the Eagle (its history, the 2016 local purchase, the Local Journalism Fund) come from public sources: Wikipedia, Nieman Lab and WGBH. Whether a project like this fits the Fund is for the Eagle and its donors to decide. Our ask is a conversation about a pilot.

**Q: What does Flashpoint specifically gain?**

A public, measured, town-level accuracy record for synthetic respondents, which nobody in the market has, measured on their own panels. Uncalibrated, their town panels missed by 15.7 points across eight towns; with a 300-reader poll, 7.2. That's the case for the product: Flashpoint's docs say panels can be calibrated against real data, and the Eagle's Pulse panel is exactly that data. It also gives them a repeatable product, a small real panel plus AI for town-level answers, sold to any paper with a reader panel.

**Q: How would monthly calibration actually run?**

Each month the Eagle sends a Pulse wave of a few questions. Those results go into the same ground-truth format the backtest already uses. We ask every AI town the same questions before seeing the results, score them, update each town's running error and trust label, and publish the changes, misses included. The poll result also sets the level for that month's town estimates. Nothing is tuned on a question before it's scored, so the scorecard stays out-of-sample.

**Q: How does the wallet and x402 payment work, and is it safe?**

Flashpoint's MCP has no account or API key for agents. Our agent signs a login challenge with its wallet and gets a one-hour token. When it calls a paid tool, the server answers HTTP 402 with the price; the wallet signs a USDC payment authorization on Base and retries. Flashpoint doesn't settle if the tool errors. We put three guards in front of every signature: a total budget, a per-call price ceiling (for example $0.60 for a panel run, two cents for a live question), and a hard cap of $1 on any single payment. Every payment is logged locally, and the wallet is also checkable on a public block explorer.

**Q: What happens if Berkshire Pulse never launches?**

Then the best part doesn't work. Without a poll on the same question, every town is a rough guess: the anchored AI misses by 11 to 16 points per town. We could still publish a ballot-based scorecard after each election, but that's slow, and it can't rule out memorization. The tool would stay a labeled brainstorming aid, not something a reporter can cite. Pulse, or some real local panel, is the dependency, and we say so on the product slide.

**Q: How do Flashpoint's panels compare to your baseline run?**

Raw, worse; with a poll, the same. Across eight towns, Flashpoint's uncalibrated panels missed by 15.7 points versus 13.3 for our Claude baseline, and were worse in seven of eight towns, all but Mount Washington. With the 300-reader poll both land near seven, Flashpoint 7.2 and Claude 6.7; Flashpoint was better in North Adams, Becket and Mount Washington, Claude in the other five. Both make the same question-level misses, like roughly 90% yes on nurse staffing where real was 27%. Eight towns is a small test, so we wouldn't read much into a point either way.

**Q: How does the live "Ask a town" tool use Flashpoint?**

For the eight towns with Flashpoint panels (Pittsfield, North Adams, Williamstown, Lenox, Lee, Becket, Otis and Mount Washington), the tool asks that town's saved Flashpoint panel, the same one we backtested, through Flashpoint's MCP chat tool, which can put a single new question to an existing synthetic panel. It takes about 30 seconds and costs a cent, paid in USDC over x402, and answers are cached per panel and question, so repeats are free. In Pulse mode it asks all eight panels in parallel, about eight cents, and shifts the town by the poll minus the vote-weighted Flashpoint eight-town average: the method we backtested. Trust labels come from Flashpoint's own backtest record, 15.6 points cold and 4.9 with a poll for North Adams. The other 24 towns use the Claude baseline, and the UI has a toggle between "Flashpoint panel" and "Claude baseline."

**Q: Is 6.6 points good enough to publish?**

Depends on the town, which is why we label every answer. It's within 6.6 points on average, and within 5 in four towns. That's good enough to frame a story ("most of North Adams seems opposed") but not to print as a precise number. Close calls near 50% should go to real people, and the tool says so on every answer.
