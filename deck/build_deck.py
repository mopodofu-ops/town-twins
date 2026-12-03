"""Build the presentation PDF from results/scorecard.json.

Run: python3 deck/build_deck.py   ->  Town_Twins_Presentation.pdf
"""
import json
import statistics as st
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "Town_Twins_Presentation.pdf"
IMG = ROOT / "deck" / "charts"
IMG.mkdir(parents=True, exist_ok=True)
SC = json.loads((ROOT / "results/scorecard.json").read_text())

W, H = 960, 540
INK, INK2, RULE, PAPER = HexColor("#191919"), HexColor("#5f5f5f"), HexColor("#e4e0d8"), HexColor("#faf8f4")
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
GOOD, WARN, CRIT = HexColor("#0aac23"), HexColor("#d99500"), HexColor("#dc3c3d")
SERIF, SERIFB, SANS, SANSB = "Times-Roman", "Times-Bold", "Helvetica", "Helvetica-Bold"

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "axes.edgecolor": "#bbbbbb",
                     "axes.labelcolor": "#444444", "xtick.color": "#555555", "ytick.color": "#555555",
                     "axes.spines.top": False, "axes.spines.right": False})

# ---------------------------------------------------------------- data
o = SC["overall"]
towns = SC["towns"]
weights = {t["name"]: t["votes_cast_2024"] for t in towns}
qagg = defaultdict(lambda: [0.0, 0.0, 0.0, 0.0])
for x in SC["detail"]:
    a, w = qagg[x["label"]], weights[x["town"]]
    a[0] += w * x["real"]; a[1] += w * x["raw"]; a[2] += w * x["pulse_boost"]; a[3] += w
qrows = sorted(((k, r / s, ai / s, p / s) for k, (r, ai, p, s) in qagg.items()), key=lambda r: abs(r[2] - r[1]))
n_rel = sum(t["trust_pulse"] == "reliable" for t in towns)
n_cau = sum(t["trust_pulse"] == "use with caution" for t in towns)
n_rough = sum(t["trust_pulse"] == "rough guess" for t in towns)
small = [t for t in towns if t["votes_cast_2024"] < 600]
big = [t for t in towns if t["votes_cast_2024"] > 3000]
cost = SC["usage"]["input_tokens"] / 1e6 * 2 + SC["usage"]["output_tokens"] / 1e6 * 10


# ---------------------------------------------------------------- charts
def save(fig, name):
    p = IMG / f"{name}.png"
    fig.savefig(p, dpi=220, bbox_inches="tight", transparent=False, facecolor="white")
    plt.close(fig)
    return str(p)


def chart_methods():
    rows = [("Raw AI town\n(what's sold today)", o["raw"]), ("Track-record\nbias fix", o["bias_fix"]),
            ("Anchored on town's\npast answers", o["anchored"]), ("Pulse-boosted\n(300-reader poll + AI)", o["pulse_boost"])]
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    ys = range(len(rows))[::-1]
    for y, (lbl, v) in zip(ys, rows):
        hi = "Pulse" in lbl
        ax.barh(y, v, height=0.58, color=ORANGE if hi else BLUE, alpha=1 if hi else .55)
        ax.text(v + .3, y, f"{v} pts", va="center", fontsize=12, fontweight="bold", color="#191919")
    ax.set_yticks(list(ys)); ax.set_yticklabels([r[0] for r in rows], fontsize=10.5)
    ax.set_xlim(0, 17); ax.set_xlabel("Average miss vs. real residents (percentage points)")
    ax.xaxis.grid(True, color="#eeeeee"); ax.set_axisbelow(True); ax.tick_params(axis="y", length=0)
    return save(fig, "methods")


def chart_questions():
    fig, ax = plt.subplots(figsize=(8.6, 5.0))
    for i, (lbl, real, raw, pulse) in enumerate(qrows):
        ax.plot([min(real, raw), max(real, raw)], [i, i], color="#d8d3c9", lw=2, zorder=1)
        ax.scatter(raw, i, s=60, color=BLUE, zorder=3, edgecolor="white", linewidth=1.5)
        ax.scatter(real, i, s=70, marker="D", color="#191919", zorder=4, edgecolor="white", linewidth=1.5)
    ax.set_yticks(range(len(qrows))); ax.set_yticklabels([r[0] for r in qrows], fontsize=9.5)
    ax.set_xlim(15, 103); ax.set_xlabel("% yes, county-wide (vote-weighted across 32 towns)")
    ax.xaxis.grid(True, color="#eeeeee"); ax.set_axisbelow(True); ax.tick_params(axis="y", length=0)
    ax.scatter([], [], marker="D", color="#191919", label="Real residents")
    ax.scatter([], [], color=BLUE, label="Raw AI towns")
    ax.legend(loc="lower center", bbox_to_anchor=(.4, 1.0), ncol=2, frameon=False, fontsize=10)
    return save(fig, "questions")


def chart_size():
    fig, ax = plt.subplots(figsize=(6.2, 3.8))
    xs = [t["votes_cast_2024"] for t in towns]
    ax.scatter(xs, [t["mae_raw"] for t in towns], s=42, color=BLUE, edgecolor="white", lw=1.2, label="Raw AI", zorder=3)
    ax.scatter(xs, [t["mae_pulse_boost"] for t in towns], s=42, color=ORANGE, edgecolor="white", lw=1.2, label="Pulse-boosted", zorder=3)
    ax.set_xscale("log"); ax.set_xlim(100, 30000); ax.set_ylim(0, 20)
    ax.set_xticks([100, 300, 1000, 3000, 10000, 30000]); ax.set_xticklabels(["100", "300", "1k", "3k", "10k", "30k"])
    ax.axhspan(0, 5, color="#0aac23", alpha=.07); ax.axhspan(5, 8, color="#fbb315", alpha=.08); ax.axhspan(8, 20, color="#dc3c3d", alpha=.05)
    ax.text(31000, 2.5, "reliable", ha="right", va="center", fontsize=9, color="#06701a")
    ax.text(31000, 6.5, "use with caution", ha="right", va="center", fontsize=9, color="#7a5600")
    ax.text(31000, 18.8, "rough guess", ha="right", va="center", fontsize=9, color="#a52627")
    for t in towns:
        if t["name"] in ("Mount Washington", "New Ashford", "Pittsfield", "North Adams", "Lee", "Otis"):
            ax.annotate(t["name"], (t["votes_cast_2024"], t["mae_pulse_boost"]), xytext=(4, -11),
                        textcoords="offset points", fontsize=8.5, color="#333333")
    ax.set_xlabel("Town size: ballots cast in 2024 (log scale)"); ax.set_ylabel("Average miss (pts)")
    ax.legend(loc="upper center", frameon=False, ncol=2, fontsize=10, bbox_to_anchor=(.45, 1.02))
    return save(fig, "size")


def chart_town(name):
    rows = sorted((x for x in SC["detail"] if x["town"] == name), key=lambda x: x["real"])
    fig, ax = plt.subplots(figsize=(6.0, 4.6))
    for i, x in enumerate(rows):
        vals = [x["real"], x["raw"], x["pulse_boost"]]
        ax.plot([min(vals), max(vals)], [i, i], color="#d8d3c9", lw=2, zorder=1)
        ax.scatter(x["raw"], i, s=40, color=BLUE, zorder=3, edgecolor="white", lw=1.2)
        ax.scatter(x["pulse_boost"], i, s=40, color=ORANGE, zorder=3, edgecolor="white", lw=1.2)
        ax.scatter(x["real"], i, s=48, marker="D", color="#191919", zorder=4, edgecolor="white", lw=1.2)
    ax.set_yticks(range(len(rows))); ax.set_yticklabels([x["label"] for x in rows], fontsize=8.5)
    ax.set_xlim(0, 103); ax.set_xlabel("% yes"); ax.xaxis.grid(True, color="#eeeeee"); ax.set_axisbelow(True)
    ax.tick_params(axis="y", length=0)
    ax.scatter([], [], marker="D", color="#191919", label="Real"); ax.scatter([], [], color=BLUE, label="Raw AI")
    ax.scatter([], [], color=ORANGE, label="Pulse-boosted")
    ax.legend(loc="lower center", bbox_to_anchor=(.35, 1.0), ncol=3, frameon=False, fontsize=9)
    return save(fig, f"town_{name.replace(' ', '_')}")


FP = json.loads((ROOT / "results/flashpoint_scorecard.json").read_text())
VIOLET = "#6a4ce2"


def chart_flashpoint():
    """Grouped bars: raw vs +Pulse poll, Flashpoint vs Claude baseline, same 8 towns."""
    ov = FP["overall"]
    fig, ax = plt.subplots(figsize=(5.6, 3.3))
    groups = ["Raw AI town", "+ 300-reader\nPulse poll"]
    fpv, clv = [ov["flashpoint_raw"], ov["flashpoint_pulse"]], [ov["claude_raw"], ov["claude_pulse"]]
    for i in range(2):
        for dx, v, col, lab in [(-.19, fpv[i], VIOLET, "Flashpoint panels"), (.19, clv[i], BLUE, "Claude baseline")]:
            ax.bar(i + dx, v, width=.34, color=col, label=lab if i == 0 else None)
            ax.text(i + dx, v + .3, f"{v}", ha="center", fontsize=12, fontweight="bold", color="#191919")
    ax.set_xticks([0, 1]); ax.set_xticklabels(groups, fontsize=11); ax.set_ylim(0, 19)
    ax.set_ylabel("Average miss vs. real residents (pts)")
    ax.yaxis.grid(True, color="#eeeeee"); ax.set_axisbelow(True); ax.tick_params(axis="x", length=0)
    ax.legend(frameon=False, fontsize=10, loc="upper right")
    return save(fig, "flashpoint")


IM = {"methods": chart_methods(), "questions": chart_questions(), "size": chart_size(), "na": chart_town("North Adams"),
      "fp": chart_flashpoint()}

# ---------------------------------------------------------------- slide helpers
c = canvas.Canvas(str(OUT), pagesize=(W, H))
c.setTitle("Town Twins: AI stand-ins for every Berkshire town, checked against real residents")
c.setAuthor("Flashpoint AI x The Berkshire Eagle hackathon team")
page = [0]


def wrap(text, font, size, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if c.stringWidth(t, font, size) <= width:
            cur = t
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    return lines


def para(x, y, text, font=SANS, size=15, width=400, color=INK, lead=1.35):
    c.setFillColor(color); c.setFont(font, size)
    for ln in wrap(text, font, size, width):
        c.drawString(x, y, ln); y -= size * lead
    return y


def bullets(x, y, items, size=15, width=400, gap=8, color=INK):
    for it in items:
        bold, _, rest = it.partition("|")
        c.setFillColor(HexColor(ORANGE)); c.circle(x + 3, y + size * .33, 2.6, fill=1, stroke=0)
        if rest:
            y = para(x + 14, y, bold, SANSB, size, width - 14, color)
            y = para(x + 14, y, rest, SANS, size - 1.5, width - 14, INK2)
        else:
            y = para(x + 14, y, bold, SANS, size, width - 14, color)
        y -= gap
    return y


def slide(title, kicker=None, dark=False):
    if page[0]:
        c.showPage()
    page[0] += 1
    c.setFillColor(INK if dark else PAPER); c.rect(0, 0, W, H, fill=1, stroke=0)
    if not dark:
        c.setFillColor(INK); c.rect(0, H - 6, W, 6, fill=1, stroke=0)
        if kicker:
            c.setFillColor(HexColor(ORANGE)); c.setFont(SANSB, 11); c.drawString(48, H - 46, kicker.upper())
        c.setFillColor(INK)
        y = H - 82
        for ln in wrap(title, SERIFB, 31, W - 96):
            c.setFont(SERIFB, 31); c.drawString(48, y, ln); y -= 36
        c.setStrokeColor(RULE); c.setLineWidth(1); c.line(48, 34, W - 48, 34)
        c.setFillColor(INK2); c.setFont(SANS, 9)
        c.drawString(48, 20, "Town Twins  |  Flashpoint AI x The Berkshire Eagle")
        c.drawRightString(W - 48, 20, str(page[0]))
        return y - 6
    return None


def image(path, x, y, w=None, h=None):
    img = ImageReader(path); iw, ih = img.getSize()
    if w and not h:
        h = w * ih / iw
    elif h and not w:
        w = h * iw / ih
    c.drawImage(img, x, y, w, h, mask="auto")
    return w, h


def fit(path, x, y, maxw, maxh):
    """Draw image scaled to fit inside (maxw x maxh), anchored top-left at (x, y+maxh)."""
    iw, ih = ImageReader(path).getSize()
    k = min(maxw / iw, maxh / ih)
    c.drawImage(ImageReader(path), x, y + maxh - ih * k, iw * k, ih * k, mask="auto")


def box(x, y, w, h, fill="#ffffff", stroke=RULE):
    c.setFillColor(HexColor(fill) if isinstance(fill, str) else fill); c.setStrokeColor(stroke); c.setLineWidth(1)
    c.roundRect(x, y, w, h, 6, fill=1, stroke=1)


def stat(x, y, w, num, label, color=INK):
    box(x, y, w, 118)
    c.setFillColor(color); c.setFont(SERIFB, 44); c.drawString(x + 18, y + 64, num)
    para(x + 18, y + 42, label, SANS, 12, w - 36, INK2, 1.3)


def badge(x, y, label, col):
    c.setFont(SANSB, 11); tw = c.stringWidth(label, SANSB, 11)
    c.setFillColor(col); c.roundRect(x, y - 5, tw + 20, 20, 10, fill=1, stroke=0)
    c.setFillColor(HexColor("#ffffff")); c.drawString(x + 10, y + 1, label)
    return tw + 20


# ---------------------------------------------------------------- slides
# 1 Title
slide("", dark=True)
c.setFillColor(HexColor(ORANGE)); c.setFont(SANSB, 13); c.drawString(64, 410, "FLASHPOINT AI  x  THE BERKSHIRE EAGLE")
c.setFillColor(HexColor("#ffffff")); c.setFont(SERIFB, 64); c.drawString(64, 330, "Town Twins")
para(64, 280, "An AI stand-in for every Berkshire town, checked against real residents, with its track record published.",
     SERIF, 26, 760, HexColor("#efefef"), 1.3)
c.setFillColor(HexColor("#9c9c9c")); c.setFont(SANS, 13)
c.drawString(64, 90, "Hackathon prototype  |  working demo, real data from all 32 Berkshire County towns")

# 2 Problem
y = slide("Synthetic respondents are fast and cheap, and wrong about small places", "The problem")
y = bullets(48, y - 18, [
    "What Flashpoint sells|An AI plays a 60-year-old retired teacher and answers survey questions as she would. Answers come back in seconds and cost almost nothing.",
    "Where it breaks|It's decent at what Americans in general think and bad at what one small, specific group thinks, such as the people of one town.",
    "The evidence|A Pew study this fall found AI answers off by about 11 points on average, with errors growing larger and less predictable as the group shrinks.",
    "Why it matters to a local paper|Every question the Eagle cares about is a small group: North Adams, Lenox, Otis. Nobody can afford to poll each town every week.",
], size=16, width=520, gap=12)
stat(620, 300, 290, "~11 pts", "Average miss of AI survey answers (Pew study this fall)", HexColor("#1a5fae"))
stat(620, 160, 290, "32 towns", "In Berkshire County. Many have fewer than 1,000 voters.")

# 2b The Eagle
y = slide("The Berkshire Eagle: 32 towns, no town-level polling", "The Eagle")
bullets(48, y - 16, [
    "A local paper that bet on local|Published daily since 1892. After two decades of chain ownership and newsroom cuts, Berkshire investors bought it back in 2016 and reinvested in reporting.",
    "Its beat is 32 towns|From Pittsfield (20,946 ballots in 2024) to Mount Washington (125). Statewide polls never break out the Berkshires, let alone one town.",
    "So town opinion goes unmeasured|Reporters lean on select board meetings, letters and whoever answers the phone. The loudest voices stand in for the whole town.",
    "It already funds civic coverage|The Berkshire Eagle Local Journalism Fund, with the Berkshire Taconic Community Foundation, backs reporting on education, health and the economy.",
], size=15, width=560, gap=10)
stat(650, 340, 260, "1892", "Published daily since")
stat(650, 225, 260, "2016", "Back in local Berkshire hands after chain ownership")
stat(650, 110, 260, "0 of 32", "Towns with their own regular opinion poll", HexColor("#1a5fae"))
c.setFillColor(INK2); c.setFont(SANS, 9)
c.drawString(48, 40, "Sources: The Berkshire Eagle (Wikipedia); Nieman Lab (2018); AP via WGBH (2019). Ballots: MA Secretary of State, 2024.")

# 3 Idea
y = slide("Build an AI version of each town, then keep checking it against real people", "The idea")
steps = [("1", "Ask real residents", "Questions go to the Eagle's Berkshire Pulse reader panel."),
         ("2", "Ask the AI town", "\"AI North Adams\" answers the same questions."),
         ("3", "Compare", "Real said 62% yes and AI said 55%: the AI was 7 points off."),
         ("4", "Calibrate and retest", "Adjust, then test only on questions it hasn't seen."),
         ("5", "Publish the scorecard", "\"AI North Adams is usually within 6 pts. AI Mount Washington: don't trust it yet.\"")]
bw, gap = 160, 12
for i, (n, h, d) in enumerate(steps):
    x = 48 + i * (bw + gap)
    box(x, 200, bw, 190)
    c.setFillColor(HexColor(ORANGE)); c.setFont(SERIFB, 34); c.drawString(x + 14, 345, n)
    para(x + 14, 318, h, SANSB, 14, bw - 26)
    para(x + 14, 280, d, SANS, 12, bw - 26, INK2, 1.3)
para(48, 150, "Every answer a reporter gets carries an honest warning label based on that town's real track record: "
     "reliable, use with caution, or rough guess.", SERIF, 20, 860, INK, 1.3)

# 4 What we built
y = slide("We built it and tested it on real data from all 32 towns", "What we built")
y = bullets(48, y - 14, [
    "Real ground truth, today|Until the Pulse panel exists, we use what residents actually voted: town-by-town results of 18 Massachusetts statewide ballot questions, 2016-2024 (576 town-by-question results, MA Secretary of State).",
    "Flashpoint's synthetic panels, via its MCP|Our agent created a 50-persona Flashpoint panel for 8 towns and ran each through the same 18 questions.",
    "A baseline for all 32 towns|A Claude-built panel of 50 residents per town, scored the same way, so every town has a track record.",
    "Honest scoring|Every number is measured only on questions the method had NOT seen (3-fold cross-validation by question).",
    "A working newsroom tool|Reporter picks a town and types a question. About 30 seconds later: % yes, likely range, trust label, and quotes from simulated residents.",
], size=15, width=560, gap=8)
stat(650, 318, 260, "576", "Real town-by-question results used as ground truth")
stat(650, 186, 260, f"${FP['spent_usd']:.2f}", "Paid to Flashpoint in USDC for all 8 town panels, per call over x402")

# 4b Flashpoint MCP
fo = FP["overall"]
y = slide("Running on Flashpoint's MCP: their panels, scored against real residents", "Flashpoint")
fit(IM["fp"], 40, 46, 470, y - 52)
para(540, y - 16, "How it's wired", SANSB, 15, 370)
yy = bullets(540, y - 42, [
    "Wallet sign-in|Our agent signs a challenge with its wallet; no accounts, no API keys.",
    "Pays per call in USDC (x402)|$0.60 per town panel; Flashpoint only settles if the call succeeds. Spend caps in code.",
    "Same 18 questions, same scoring|8 towns from Pittsfield (20,946 voters) to Mount Washington (125).",
], size=13, width=370, gap=6)
para(540, yy - 8, f"Out of the box, Flashpoint's uncalibrated town panels miss real residents by {fo['flashpoint_raw']} pts. "
     f"With a 300-reader Pulse poll setting the level, the miss falls to {fo['flashpoint_pulse']} pts. "
     "That gap is the product: Flashpoint's panels plus the Eagle's real data.", SANS, 13, 370, INK, 1.35)

# 5 Result: raw AI
y = slide(f"Out of the box, the AI town misses by {o['raw']} points, and the usual fixes barely help", "Result 1 - baseline run, all 32 towns")
image(IM["methods"], 40, 70, w=560)
para(630, 400, "What we tried", SANSB, 16, 290)
bullets(630, 372, [
    f"Raw AI town|Public facts only: {o['raw']} pts",
    f"Correct by the town's average miss|{o['bias_fix']} pts. No better.",
    f"Show the AI the town's real past answers|{o['anchored']} pts. Barely better.",
    f"Add a small real poll on the same question|{o['pulse_boost']} pts. Error cut in half.",
], size=14, width=290, gap=8)

# 6 Key finding
y = slide("The key finding: the AI misses on the question, in every town at once", "Why")
fit(IM["questions"], 40, 46, 530, y - 52)
para(600, y - 20, "Biggest misses, county-wide", SANSB, 15, 320)
yy = y - 48
for lbl, real, raw, _ in sorted(qrows, key=lambda r: -abs(r[2] - r[1]))[:3]:
    c.setFont(SANSB, 13); c.setFillColor(INK); c.drawString(600, yy, lbl)
    c.setFont(SANS, 13); c.setFillColor(INK2); c.drawString(600, yy - 18, f"AI: {raw:.0f}% yes   Real: {real:.0f}% yes")
    yy -= 46
para(600, yy - 6, "Ballot campaigns, fine print and second thoughts move real people. The AI can't see that, and a "
     "town's own track record can't fix a miss that is about the question.", SANS, 13, 320, INK2, 1.35)
para(600, yy - 98, "But a little real data on the SAME question can.", SANSB, 14, 320, HexColor("#b44a14"))

# 7 Refined idea
y = slide("The refined idea: a small real poll plus AI towns gives town-level answers", "The product")
box(48, 170, 270, 210); box(345, 170, 270, 210); box(642, 170, 270, 210, "#fff4ec", HexColor(ORANGE))
for x, h, d in [(48, "A Pulse poll alone", "300 readers county-wide gives a solid county number. But it can't say what Tyringham or Otis thinks: a handful of respondents per town."),
                (345, "AI towns alone", f"Instant answers for every town, but off by {o['raw']} pts on average. Not safe to publish."),
                (642, "Pulse poll + AI towns", f"The poll sets the county-wide level and the AI splits it across 32 towns. Average miss: {o['pulse_boost']} pts.")]:
    para(x + 18, 345, h, SERIFB, 20, 240)
    para(x + 18, 310, d, SANS, 13.5, 236, INK2, 1.4)
c.setFillColor(INK); c.setFont(SANSB, 28); c.drawCentredString(331, 265, "+"); c.drawCentredString(628, 265, "=")
para(48, 130, "Not \"AI instead of a panel\". The panel is what makes the AI usable, and that is exactly the "
     "dependency on Berkshire Pulse.", SERIF, 19, 860, INK, 1.3)
para(48, 70, "In the backtest the poll is simulated by drawing 300 voters from the other 31 towns' real results, so the "
     "target town's own answer is never used.", SANS, 11, 860, INK2)

# 7b The product
fo = FP["overall"]
y = slide("What we offer: Town Twins", "The product")
cards = [("1", "Ask a town", "A reporter picks a town and types a question. In about 30 seconds: % yes, a likely range, "
                             "a trust label with advice on whether to publish, and quotes from simulated residents. "
                             "Runs on each town's own Flashpoint panel, $0.01 a question."),
         ("2", "The calibration loop", f"A quick poll of ~300 readers county-wide sets the level; the AI towns split it town by town. "
                                       f"Flashpoint's panels went from {fo['flashpoint_raw']} pts off to {fo['flashpoint_pulse']}."),
         ("3", "The public scorecard", "Every AI town's track record against real results, published for readers, "
                                       "including the towns where the AI does badly.")]
for i, (n, h, d) in enumerate(cards):
    x = 48 + i * 292
    box(x, 150, 276, y - 170)
    c.setFillColor(HexColor(ORANGE)); c.setFont(SERIFB, 34); c.drawString(x + 18, y - 64, n)
    hy = para(x + 18, y - 92, h, SERIFB, 20, 240)
    para(x + 18, hy - 8, d, SANS, 13, 240, INK2, 1.4)
box(48, 52, 864, 78, "#fff4ec", HexColor(ORANGE))
para(70, 104, "What we sell isn't cheap opinion data. Everyone has that. It's opinion data with an honest accuracy "
     "label: knowing when the AI is right.", SERIF, 18, 820, INK, 1.3)

# 8 Scorecard
y = slide("The public scorecard: honest, town by town", "Scorecard")
fit(IM["size"], 40, 46, 520, y - 52)
x0 = 590
para(x0, y - 18, "With a Pulse poll", SANSB, 15, 320)
yy = y - 50
for label, col, n, names in [
    ("Reliable", GOOD, n_rel, ", ".join(f"{t['name']} {t['mae_pulse_boost']}" for t in sorted(towns, key=lambda t: t["mae_pulse_boost"]) if t["trust_pulse"] == "reliable")),
    ("Use with caution", WARN, n_cau, "e.g. North Adams 5.5, Pittsfield 5.7, Great Barrington 7.0"),
    ("Rough guess", CRIT, n_rough, ", ".join(f"{t['name']} {t['mae_pulse_boost']}" for t in towns if t["trust_pulse"] == "rough guess"))]:
    bw_ = badge(x0, yy, f"{label}: {n} towns", col)
    yy = para(x0, yy - 22, names, SANS, 12, 320, INK2, 1.3) - 14
para(x0, yy - 4, f"Smaller towns are harder. Towns under 600 voters miss by {st.mean(t['mae_pulse_boost'] for t in small):.1f} pts with a poll; "
     f"towns over 3,000 miss by {st.mean(t['mae_pulse_boost'] for t in big):.1f}. Without a poll, no town earns \"reliable\".",
     SANS, 12.5, 320, INK, 1.35)

# 9 Drill-down
y = slide("Inside one town: AI North Adams, question by question", "Scorecard detail")
fit(IM["na"], 40, 46, 530, y - 50)
na = next(t for t in towns if t["name"] == "North Adams")
para(600, y - 20, "Each row is a real ballot question", SANSB, 15, 320)
para(600, y - 46, "Black diamond: what North Adams residents actually voted. Blue: the raw AI town. Orange: AI with a "
     "county-wide Pulse poll.", SANS, 13, 320, INK2, 1.35)
stat(600, 190, 150, f"{na['mae_raw']}", "Raw AI miss (pts)", HexColor("#1a5fae"))
stat(762, 190, 150, f"{na['mae_pulse_boost']}", "With Pulse poll (pts)", HexColor("#b44a14"))
badge(600, 150, "Use with caution", WARN)
para(600, 120, "Directional: good enough to frame a story, not to print as a number without checking.", SANS, 12.5, 310, INK2)

# 10 Demo
y = slide("The reporter's view: an answer in about 30 seconds, with a warning label", "Live demo")
box(48, 42, 420, y - 50)
c.setFillColor(INK2); c.setFont(SANS, 11); c.drawString(66, y - 30, "AI NORTH ADAMS  |  FLASHPOINT PANEL + COUNTY POLL (35% yes)")
para(66, y - 58, "\"Should North Adams add paid parking downtown on weekends?\"", SERIF, 16, 380)
c.setFillColor(INK); c.setFont(SERIFB, 56); c.drawString(66, y - 150, "31% yes")
c.setFillColor(INK2); c.setFont(SANS, 12); c.drawString(66, y - 172, "Likely range 26-36%  |  typically 4.9 pts off")
badge(66, y - 202, "Reliable", GOOD)
qy = para(66, y - 234, "\"With fixed retirement income I notice every extra fee, so paid weekend parking would just make me think twice about coming in.\"", SERIF, 13, 380, INK)
qy = para(66, qy - 1, "63-year-old retired nurse", SANS, 10.5, 380, INK2)
qy = para(66, qy - 10, "\"I work downtown odd hours as a line cook, so paid parking on weekends feels like another cost.\"", SERIF, 13, 380, INK)
para(66, qy - 1, "28-year-old restaurant worker", SANS, 10.5, 380, INK2)
bullets(500, y - 18, [
    "1. Pick a town, type a question|8 towns answer from their own Flashpoint panel over MCP: about 30 seconds, $0.01. All 32 have a Claude baseline.",
    "2. Cold mode (no poll yet)|The same panel with no poll said 38% yes, labeled \"rough guess\": uncalibrated panels miss by about 16 pts.",
    "3. Pulse mode|Enter the county-wide poll result. Flashpoint asks all 8 town panels, the poll sets the level, and the label improves.",
    "4. Always shown|\"AI estimate, not a poll. For anything important, ask real people.\"",
], size=14, width=410, gap=9)
para(500, 70, "Real run of the prototype on Flashpoint's MCP. Quotes are from Flashpoint's simulated residents; quotes trimmed.", SANS, 10.5, 410, INK2)

# 10b A week at the Eagle
y = slide("A week at the Eagle with Town Twins", "The Eagle's story")
steps = [("Mon", "A story breaks", "North Adams officials float paid weekend parking downtown."),
         ("Mon, 30 min later", "Ask AI North Adams", "Flashpoint panel: 38% yes, labeled \"rough guess\". Good for framing interviews, not for print."),
         ("Tue", "Pulse poll", "About 300 Eagle readers county-wide answer the same question."),
         ("Wed", "A number to print", "Panel + poll: 31% yes (26-36%), labeled \"reliable\". The story quotes it with the label."),
         ("Later", "The scorecard learns", "When residents vote or weigh in, the miss is scored and published for every town.")]
bw, gap, x0, top = 164, 12, 48, y - 24
for i, (day, head, body) in enumerate(steps):
    x = x0 + i * (bw + gap)
    box(x, 150, bw, top - 150)
    c.setFillColor(HexColor(ORANGE)); c.setFont(SANSB, 11); c.drawString(x + 14, top - 26, day.upper())
    hy = para(x + 14, top - 50, head, SERIFB, 16, bw - 28, INK, 1.2)
    para(x + 14, hy - 8, body, SANS, 12, bw - 28, INK2, 1.35)
para(48, 120, "Every question the Eagle asks makes every AI town better calibrated, and the public scorecard shows it.",
     SERIF, 18, 860, INK, 1.3)
c.setFillColor(INK2); c.setFont(SANS, 9.5)
c.drawString(48, 52, "Illustrative week. The AI numbers are from a real prototype run on Flashpoint's MCP with a 35% county poll entered; Berkshire Pulse is proposed, not yet running.")

# 10c Why the Eagle
y = slide("Why the Eagle is the right first partner", "Fit")
bullets(48, y - 16, [
    "Local ownership, local mission|Its owners bought the paper to keep Berkshire news local. Town-by-town opinion is that mission in data form.",
    "A reader relationship to build on|Berkshire Pulse turns readers into contributors, and they can watch their answers improve the town scorecard.",
    "Ground truth on its doorstep|32 towns with public voting records and Town Meetings: a natural test bed to calibrate and prove AI towns.",
    "A fundable civic project|Town-level opinion data fits the Local Journalism Fund's model of donor-backed coverage of public issues.",
    "A model other papers can copy|If it works in the Berkshires, Flashpoint can offer the same scorecard to any local paper with a reader panel.",
], size=15, width=860, gap=11)
c.setFillColor(INK2); c.setFont(SANS, 9.5)
c.drawString(48, 52, "Berkshire Pulse is our proposal and does not exist yet. Nothing here implies the Eagle has signed on.")

# 11 Value for the Eagle
y = slide("What Town Twins changes for the Eagle", "Value")
cards = [("Covers the beat polls never reach", "32 towns, from Pittsfield (~21,000 voters) to Mount Washington (125). "
          "Today the loudest voices at a meeting stand in for the whole town."),
         ("Knows when to trust the AI", "North Adams on weekend parking: 38% yes, \"rough guess\" with no poll; 31% (26-36%), "
          "\"reliable\" with the reader poll. Credibility is protected, not risked."),
         ("One poll, 32 local stories", "One county-wide reader poll becomes a town-by-town map of opinion that no other "
          "outlet in the county can produce."),
         ("Readers become contributors", "Pulse readers see their answers sharpen their own town's AI, building on the "
          "reader relationship the local owners have rebuilt since 2016."),
         ("Fits how the Eagle funds civic work", "Town-level opinion data is a public-interest project of the kind the "
          "Local Journalism Fund already backs. A possibility, not an agreement."),
         ("The Eagle becomes the proof case", "First to have it, and the newsroom other local papers copy when Flashpoint "
          "takes the model elsewhere.")]
cw, ch = 276, 150
for i, (h, d) in enumerate(cards):
    x, yy = 48 + (i % 3) * 292, y - 24 - (i // 3) * (ch + 14)
    box(x, yy - ch, cw, ch)
    c.setFillColor(HexColor(ORANGE)); c.setFont(SANSB, 11); c.drawString(x + 16, yy - 24, f"{i + 1:02d}")
    hy = para(x + 16, yy - 46, h, SERIFB, 15.5, cw - 32, INK, 1.2)
    para(x + 16, hy - 6, d, SANS, 11.5, cw - 32, INK2, 1.35)

# 11b Value for Flashpoint
y = slide("What Flashpoint gets", "Value")
bullets(48, y - 16, [
    "Proof, not claims|The first public, town-by-town scorecard for synthetic respondents. Every vendor claims accuracy; this shows it.",
    "A calibration engine|Every Pulse wave adds real answers for every town, so every AI town gets measurably better.",
    "A repeatable product|The same playbook (panels, poll, scorecard) for any local paper with a reader panel.",
    "A moat|Competitors can't copy local ground truth they don't have.",
], size=16, width=860, gap=14)
para(48, 110, "Together: the Eagle brings readers and local trust, Flashpoint brings the panels. Neither works as well alone.",
     SERIF, 19, 860, INK, 1.3)

# 12 Moat
y = slide("Why competitors can't easily copy this", "Moat")
bullets(48, y - 16, [
    "Local ground truth is scarce|Every synthetic-research company claims accuracy. None can prove it for a single town, because none has real local people to check against.",
    "The track record compounds|Each Pulse wave adds answers for every town. The scorecard gets more precise and the AI towns get better calibrated, month after month.",
    "Trust is the product|A public scorecard that admits \"AI Mount Washington: don't trust it yet\" is more credible than any vendor's marketing claim.",
    "Newsroom partnership|The Eagle brings the panel and the readers. Flashpoint brings the models. Neither works as well alone.",
], size=16, width=860, gap=14)

# 13 Caveats
y = slide("What we're honest about", "Caveats")
bullets(48, y - 16, [
    "Voters are not all residents|Our stand-in ground truth is ballot results. The Pulse panel will measure residents directly.",
    "Campaigns move votes|Surveys and ballots can differ. Part of the AI's miss on nurse staffing likely reflects a heavy opposition campaign.",
    "The model may remember history|It may partly recall past election results, which would flatter the AI. Fresh Pulse questions remove that, so real-world error could be higher.",
    "Panels and polls are noisy|50-person synthetic panels add roughly 7 pts of noise. The simulated poll assumes random sampling; a real reader panel needs weighting.",
    "8 towns on Flashpoint|Flashpoint's panels were tested on 8 of 32 towns, and their answer counts came back through Flashpoint's analysis agent, not raw responses.",
], size=15, width=860, gap=10)

# 13b Status
y = slide("What's real today, and what's proposed", "Status")
for x, h, col, items in [
    (48, "Built and tested", GOOD, [
        "32-town scorecard|All 32 towns scored against 576 real ballot results.",
        "Flashpoint panels for 8 towns|Created, run and paid for through Flashpoint's MCP.",
        "Live \"Ask a town\" on Flashpoint|Each town's saved panel answers new questions: ~30 s, $0.01.",
        "The calibration result|A ~300-person poll halves the error, with the poll simulated from real ballot results."]),
    (500, "Proposed", WARN, [
        "Berkshire Pulse reader panel|Does not exist yet. The Eagle has not signed on to anything.",
        "The other 24 towns on Flashpoint|About $15 more, beyond the $8 budget cap we set for the hackathon.",
        "Calibrating Flashpoint panels directly|Flashpoint can calibrate an existing panel; feeding it real votes is the next experiment."])]:
    c.setFillColor(col); c.circle(x + 7, y - 25, 6, stroke=0, fill=1)
    c.setFillColor(INK); c.setFont(SERIFB, 22); c.drawString(x + 22, y - 32, h)
    bullets(x, y - 64, items, size=14.5, width=410, gap=10)

# 14 Roadmap
y = slide("Roadmap and the ask", "Next")
for i, (when, h, d) in enumerate([
        ("Month 1", "Launch Berkshire Pulse", "Recruit readers in every town; first county-wide wave of questions."),
        ("Month 2", "First live scorecard", "Score every AI town on fresh questions it could not have memorized; publish."),
        ("Month 3", "Weighting + newsroom rollout", "Weight the panel to each town's population; put the tool in reporters' hands."),
        ("Month 6", "Second paper", "Repeat the playbook with another local paper and its reader panel.")]):
    x = 48 + i * 222
    box(x, 220, 206, 170)
    c.setFillColor(HexColor(ORANGE)); c.setFont(SANSB, 12); c.drawString(x + 16, 362, when.upper())
    para(x + 16, 336, h, SERIFB, 18, 176)
    para(x + 16, 290, d, SANS, 12.5, 176, INK2, 1.35)
para(48, 170, "The ask", SANSB, 16, 860)
para(48, 144, "Partner with the Eagle on a Berkshire Pulse pilot. We bring a working engine and an honest scorecard; "
     "the panel turns it from a demo into the first synthetic-research product that can prove its accuracy, town by town.",
     SERIF, 19, 860, INK, 1.3)

# 15 Appendix
y = slide("Appendix: method in one slide", "Appendix")
bullets(48, y - 10, [
    f"Data|18 MA statewide ballot questions (2016-2024), town-level Yes/(Yes+No) for 32 Berkshire towns; 2024 presidential results as public town facts. Source: electionstats.state.ma.us.",
    f"AI panel|{SC['model']}, {SC['panel_size']} simulated residents per town; 5-point answers; % yes = share 4-5 plus half of 3.",
    "Raw|Public town facts only.",
    "Bias fix|Raw + the town's mean miss on its training questions.",
    "Anchored|Town's real answers to training questions in the prompt.",
    f"Pulse-boosted|Raw + (simulated {SC['poll_n']}-person county poll - AI county estimate). Poll drawn from the other 31 towns' real results.",
    f"Scoring|{SC['k_folds']}-fold cross-validation by question; mean absolute error in points. Labels: up to 5 reliable, up to 8 use with caution, above 8 rough guess.",
    f"Cost|{SC['usage']['input_tokens']:,} input + {SC['usage']['output_tokens']:,} output tokens for the full backtest (about ${cost:.2f}); a live question costs a few cents.",
], size=13, width=860, gap=4)

c.save()
print(f"wrote {OUT} ({page[0]} slides)")
