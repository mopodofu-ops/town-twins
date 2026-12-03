"""Build Town_Twins_Results.xlsx from results/scorecard.json and results/flashpoint_scorecard.json."""
import json
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

fp = json.load(open("results/flashpoint_scorecard.json"))
sc = json.load(open("results/scorecard.json"))
wb = Workbook()
HEAD, FILL = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="257DE0")


def sheet(ws, head, rows):
    ws.append(head)
    for c in ws[1]:
        c.font, c.fill, c.alignment = HEAD, FILL, Alignment(wrap_text=True, vertical="center")
    for r in rows:
        ws.append(r)
    for i, h in enumerate(head, 1):
        w = max([len(str(h))] + [len(str(r[i - 1])) for r in rows])
        ws.column_dimensions[get_column_letter(i)].width = min(max(10, w + 2), 60)
    for row in ws.iter_rows(min_row=2):
        for c in row:
            if isinstance(c.value, float):
                c.number_format = "0.0"
    ws.freeze_panes = "A2"


o = fp["overall"]
ws = wb.active
ws.title = "Summary"
sheet(ws, ["Method (8 towns)", "Avg miss vs real (pts)"], [
    ["Flashpoint panels, raw", o["flashpoint_raw"]], ["Flashpoint + 300-reader poll", o["flashpoint_pulse"]],
    ["Claude baseline, raw", o["claude_raw"]], ["Claude + 300-reader poll", o["claude_pulse"]],
    ["Paid to Flashpoint (USDC)", fp["spent_usd"]]])
sheet(wb.create_sheet("Flashpoint by town"),
      ["Town", "Ballots 2024", "Flashpoint raw", "Claude raw", "Flashpoint + poll", "Claude + poll"],
      [[t["name"], t["votes_cast_2024"], t["mae_flashpoint_raw"], t["mae_claude_raw"], t["mae_flashpoint_pulse"],
        t["mae_claude_pulse"]] for t in fp["towns"]])
sheet(wb.create_sheet("Flashpoint detail"),
      ["Town", "Question", "Real % yes", "Flashpoint raw", "Claude raw", "Flashpoint + poll", "Claude + poll"],
      [[d["town"], d["label"], d["real"], d["flashpoint_raw"], d["claude_raw"], d["flashpoint_pulse"],
        d["claude_pulse"]] for d in fp["detail"]])
sheet(wb.create_sheet("Scorecard 32 towns"),
      ["Town", "Ballots 2024", "Raw", "Bias fix", "Anchored", "Pulse-boosted", "Trust (anchored)", "Trust (pulse)"],
      [[t["name"], t["votes_cast_2024"], t["mae_raw"], t["mae_bias_fix"], t["mae_anchored"], t["mae_pulse_boost"],
        t["trust"], t["trust_pulse"]] for t in sc["towns"]])
wb.save("Town_Twins_Results.xlsx")
print("wrote Town_Twins_Results.xlsx")
