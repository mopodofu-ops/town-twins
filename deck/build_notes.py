"""Build the presenter versions of the deck from Town_Twins_Presentation.pdf + deck/speaker_notes.json.

Outputs:
  Town_Twins_Presentation.pptx         - one full-bleed slide image per slide, speaker notes in the notes pane
                                         (PowerPoint / Keynote / Google Slides presenter view)
  Town_Twins_Speaker_Notes.pdf         - printable: slide thumbnail + timing + script per page, then Q&A prep

Run: python3 deck/build_notes.py   (after deck/build_deck.py)
"""
import json
import subprocess
import tempfile
from pathlib import Path

from pptx import Presentation
from pptx.util import Emu
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent.parent
DECK = ROOT / "Town_Twins_Presentation.pdf"
NOTES = json.loads((ROOT / "deck/speaker_notes.json").read_text())


def render_pages(tmp):
    subprocess.run(["pdftoppm", "-png", "-r", "144", str(DECK), str(tmp / "p")], check=True)
    return sorted(tmp.glob("p-*.png"))


def slide_titles():
    """First line of each page's text, to match notes to slides by title."""
    titles = []
    for page in PdfReader(str(DECK)).pages:
        lines = [l.strip() for l in (page.extract_text() or "").splitlines() if l.strip()]
        titles.append(" ".join(lines[:4]).lower())
    return titles


def match_notes(n_pages):
    """Pair each page with its notes entry by title; fall back to order."""
    titles = slide_titles()
    out, used = [], set()
    for i in range(n_pages):
        hit = None
        for j, s in enumerate(NOTES["slides"]):
            key = s["title"].lower()[:28]
            if j not in used and key and key in titles[i]:
                hit = j
                break
        if hit is None:
            hit = next((j for j in range(len(NOTES["slides"])) if j not in used), None)
        if hit is not None:
            used.add(hit)
        out.append(NOTES["slides"][hit] if hit is not None else {"title": "", "time_s": 0, "notes": ""})
    return out


def plain(t):
    return t.replace("*", "")


def build_pptx(pngs, notes):
    prs = Presentation()
    prs.slide_width, prs.slide_height = Emu(12192000), Emu(6858000)  # 16:9
    blank = prs.slide_layouts[6]
    for png, n in zip(pngs, notes):
        s = prs.slides.add_slide(blank)
        s.shapes.add_picture(str(png), 0, 0, prs.slide_width, prs.slide_height)
        s.notes_slide.notes_text_frame.text = f"[~{n['time_s']}s]  {plain(n['notes'])}"
    out = ROOT / "Town_Twins_Presentation.pptx"
    prs.save(out)
    return out


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def emph(t):
    """*word* -> bold."""
    parts = esc(t).split("*")
    return "".join(f"<b>{p}</b>" if i % 2 else p for i, p in enumerate(parts))


def build_notes_pdf(pngs, notes):
    out = ROOT / "Town_Twins_Speaker_Notes.pdf"
    doc = SimpleDocTemplate(str(out), pagesize=letter, leftMargin=54, rightMargin=54, topMargin=48, bottomMargin=48,
                            title="Town Twins - speaker notes")
    h = ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=13, leading=16, spaceAfter=4)
    meta = ParagraphStyle("m", fontName="Helvetica", fontSize=9.5, textColor=HexColor("#777777"), spaceAfter=8)
    body = ParagraphStyle("b", fontName="Times-Roman", fontSize=13, leading=18.5)
    qh = ParagraphStyle("qh", fontName="Helvetica-Bold", fontSize=11.5, leading=15, spaceBefore=10)
    qa = ParagraphStyle("qa", fontName="Times-Roman", fontSize=12, leading=16.5)
    total = sum(n["time_s"] for n in notes)
    story = [Paragraph("Town Twins - speaker notes", ParagraphStyle("t", fontName="Times-Bold", fontSize=24, leading=28)),
             Paragraph(f"{len(notes)} slides | about {total // 60} min {total % 60:02d} s | "
                       "words in bold are the ones to stress", meta), Spacer(1, 6)]
    elapsed = 0
    for i, (png, n) in enumerate(zip(pngs, notes), 1):
        elapsed += n["time_s"]
        story += [Image(str(png), width=504, height=283.5),
                  Spacer(1, 8),
                  Paragraph(f"Slide {i}: {esc(n['title'])}", h),
                  Paragraph(f"~{n['time_s']} s on this slide | cumulative {elapsed // 60}:{elapsed % 60:02d}", meta),
                  Paragraph(emph(n["notes"]), body),
                  PageBreak()]
    story.append(Paragraph("Q&amp;A prep", ParagraphStyle("t2", fontName="Times-Bold", fontSize=22, leading=26)))
    for item in NOTES.get("qa", []):
        story += [Paragraph(emph("Q: " + item["q"]), qh), Paragraph(emph(item["a"]), qa)]
    doc.build(story)
    return out


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        pngs = render_pages(Path(d))
        notes = match_notes(len(pngs))
        for i, n in enumerate(notes, 1):
            print(f"  slide {i:2d} -> notes for: {n['title'][:60]}")
        print("wrote", build_pptx(pngs, notes))
        print("wrote", build_notes_pdf(pngs, notes))
