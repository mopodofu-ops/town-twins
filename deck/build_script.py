"""Build the presenter's read-aloud script from deck/speaker_notes.json.

Outputs:
  Town_Twins_Script.pdf - one continuous script: slide cue, running time, what to say, then Q&A prep
  Town_Twins_Script.md  - the same script as plain text (easy to edit or paste into a teleprompter)

Run: python3 deck/build_script.py
"""
import json
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer

ROOT = Path(__file__).resolve().parent.parent
NOTES = json.loads((ROOT / "deck/speaker_notes.json").read_text())


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def emph(t):
    parts = esc(t).split("*")
    return "".join(f"<b>{p}</b>" if i % 2 else p for i, p in enumerate(parts))


def mmss(s):
    return f"{s // 60}:{s % 60:02d}"


def main():
    slides, qa = NOTES["slides"], NOTES.get("qa", [])
    total = sum(s["time_s"] for s in slides)

    # Markdown
    md, t = [f"# Town Twins - presentation script\n", f"{len(slides)} slides, about {mmss(total)} spoken. "
             "Words in *asterisks* are the ones to stress.\n"], 0
    for i, s in enumerate(slides, 1):
        md.append(f"\n## [{mmss(t)}] Slide {i}: {s['title']}\n\n_(about {s['time_s']} s)_\n\n{s['notes']}\n")
        t += s["time_s"]
    if qa:
        md.append("\n---\n\n# Q&A prep\n")
        md += [f"\n**Q: {x['q']}**\n\n{x['a']}\n" for x in qa]
    (ROOT / "Town_Twins_Script.md").write_text("".join(md))

    # PDF
    out = ROOT / "Town_Twins_Script.pdf"
    doc = SimpleDocTemplate(str(out), pagesize=letter, leftMargin=66, rightMargin=66, topMargin=56, bottomMargin=56,
                            title="Town Twins - presentation script")
    title = ParagraphStyle("t", fontName="Times-Bold", fontSize=26, leading=30, spaceAfter=4)
    meta = ParagraphStyle("m", fontName="Helvetica", fontSize=10, textColor=HexColor("#777777"), spaceAfter=14)
    cue = ParagraphStyle("c", fontName="Helvetica-Bold", fontSize=10.5, textColor=HexColor("#f47230"), spaceBefore=14)
    head = ParagraphStyle("h", fontName="Times-Bold", fontSize=15, leading=19, spaceAfter=6)
    body = ParagraphStyle("b", fontName="Times-Roman", fontSize=14, leading=21)
    qh = ParagraphStyle("qh", fontName="Helvetica-Bold", fontSize=11.5, leading=15, spaceBefore=12)
    qb = ParagraphStyle("qb", fontName="Times-Roman", fontSize=12.5, leading=17.5)
    story = [Paragraph("Town Twins - presentation script", title),
             Paragraph(f"Flashpoint AI x The Berkshire Eagle | {len(slides)} slides | about {mmss(total)} spoken | "
                       "bold words are the ones to stress", meta)]
    t = 0
    for i, s in enumerate(slides, 1):
        story.append(KeepTogether([
            Paragraph(f"[{mmss(t)}]  SLIDE {i}  |  about {s['time_s']} s", cue),
            Paragraph(esc(s["title"]), head),
            Paragraph(emph(s["notes"]), body)]))
        t += s["time_s"]
    if qa:
        story += [Spacer(1, 24), Paragraph("Q&amp;A prep", title)]
        for x in qa:
            story.append(KeepTogether([Paragraph(emph("Q: " + x["q"]), qh), Paragraph(emph(x["a"]), qb)]))
    doc.build(story)
    print("wrote", out)
    print("wrote", ROOT / "Town_Twins_Script.md")


if __name__ == "__main__":
    main()
