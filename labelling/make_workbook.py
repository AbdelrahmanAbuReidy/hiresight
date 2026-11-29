"""Build an Excel workbook for reviewing the labels.

Three sheets: the rules, the 250 ads to review (with dropdowns), and the 50
blind holdout ads to label from scratch. No labels are changed here; this only
presents the CSVs in a form that is quick to work through.
"""
import csv
import pathlib

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "Buyer_Radar_Labelling.xlsx"

LABELS = ["BUYER", "VENDOR", "AGENCY", "NOT_SIGNAL", "UNCLEAR"]
FILL = {
    "BUYER": "C6EFCE",        # green
    "VENDOR": "FFF2CC",       # amber
    "AGENCY": "FCE4D6",       # orange
    "NOT_SIGNAL": "EDEDED",   # grey
    "UNCLEAR": "DDEBF7",      # blue
}
HEAD = PatternFill("solid", fgColor="1F3864")
INPUT_FILL = PatternFill("solid", fgColor="FFF9D6")   # pale yellow: cells to edit
THIN = Side(style="thin", color="BFBFBF")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
FONT = "Arial"


def read(name):
    with open(HERE / name, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def style_header(ws, ncols):
    for c in range(1, ncols + 1):
        cell = ws.cell(row=1, column=c)
        cell.fill = HEAD
        cell.font = Font(name=FONT, bold=True, color="FFFFFF", size=10)
        cell.alignment = Alignment(vertical="center", horizontal="center", wrap_text=True)
    ws.row_dimensions[1].height = 28
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(ncols)}{ws.max_row}"


def build_sheet(wb, title, rows, columns, label_col, prefill_from=None):
    ws = wb.create_sheet(title)
    ws.append([c[1] for c in columns])
    for r in rows:
        ws.append([r.get(key, "") for key, _ in columns])

    widths = {"row_id": 7, "title": 46, "company": 26, "description": 70,
              "claude_label": 13, "claude_reason": 40, "final_label": 13,
              "label": 13, "your_note": 26, "note": 26}
    for i, (key, _) in enumerate(columns, start=1):
        ws.column_dimensions[get_column_letter(i)].width = widths.get(key, 16)

    label_idx = [k for k, _ in columns].index(label_col) + 1
    claude_idx = ([k for k, _ in columns].index("claude_label") + 1) if prefill_from else None

    for row in range(2, ws.max_row + 1):
        for col in range(1, len(columns) + 1):
            cell = ws.cell(row=row, column=col)
            cell.font = Font(name=FONT, size=10)
            cell.alignment = Alignment(vertical="top", wrap_text=(columns[col - 1][0] in ("title", "description", "claude_reason")))
            cell.border = BORDER
        ws.row_dimensions[row].height = 46
        # colour the first-pass label so patterns are visible at a glance
        if claude_idx:
            c = ws.cell(row=row, column=claude_idx)
            if c.value in FILL:
                c.fill = PatternFill("solid", fgColor=FILL[c.value])
                c.alignment = Alignment(vertical="top", horizontal="center")
                c.font = Font(name=FONT, size=10, bold=True)
        edit = ws.cell(row=row, column=label_idx)
        edit.fill = INPUT_FILL
        edit.alignment = Alignment(vertical="top", horizontal="center")
        edit.font = Font(name=FONT, size=10, bold=True)

    dv = DataValidation(type="list", formula1='"' + ",".join(LABELS) + '"', allow_blank=True,
                        showDropDown=False, errorTitle="Not a valid label",
                        error="Choose one of: " + ", ".join(LABELS))
    ws.add_data_validation(dv)
    col = get_column_letter(label_idx)
    dv.add(f"{col}2:{col}{ws.max_row}")

    style_header(ws, len(columns))
    return ws


def add_summary(ws, label_col_letter, last_row, anchor_col):
    """Live counts that update as labels are edited."""
    col = get_column_letter(anchor_col)
    nxt = get_column_letter(anchor_col + 1)
    ws[f"{col}1"] = "Your labels so far"
    ws[f"{col}1"].font = Font(name=FONT, bold=True, color="FFFFFF", size=10)
    ws[f"{col}1"].fill = HEAD
    for i, lab in enumerate(LABELS, start=2):
        ws[f"{col}{i}"] = lab
        ws[f"{col}{i}"].font = Font(name=FONT, size=10)
        ws[f"{col}{i}"].fill = PatternFill("solid", fgColor=FILL[lab])
        ws[f"{nxt}{i}"] = f'=COUNTIF({label_col_letter}2:{label_col_letter}{last_row},"{lab}")'
        ws[f"{nxt}{i}"].font = Font(name=FONT, size=10)
    ws[f"{col}{len(LABELS)+2}"] = "Still blank"
    ws[f"{col}{len(LABELS)+2}"].font = Font(name=FONT, size=10, italic=True)
    ws[f"{nxt}{len(LABELS)+2}"] = f'=COUNTBLANK({label_col_letter}2:{label_col_letter}{last_row})'
    ws[f"{nxt}{len(LABELS)+2}"].font = Font(name=FONT, size=10, italic=True)
    ws.column_dimensions[col].width = 18
    ws.column_dimensions[nxt].width = 9


def build_guide(wb):
    ws = wb.create_sheet("How to use this", 0)
    lines = [
        ("Buyer Radar: label review", True),
        ("", False),
        ("Two jobs, in this order:", True),
        ("1. 'Review 250' sheet: check my labels. Change the yellow 'final_label' column only where you disagree.", False),
        ("2. 'Blind holdout 50' sheet: label these yourself. I have not labelled them, and I will not see them before you do.", False),
        ("", False),
        ("The question each label answers:", True),
        ("Is this ad evidence that the organisation that POSTED it is adopting, running or investing in a business system?", False),
        ("", False),
        ("The five labels", True),
        ("BUYER         An end-user organisation hiring to adopt, implement, migrate, run or govern a system of its own", False),
        ("VENDOR        The poster sells or implements systems for other companies (software vendor, integrator, IT consultancy)", False),
        ("AGENCY        A recruitment or staffing firm posted it. The real employer is someone else, named or not", False),
        ("NOT_SIGNAL    An end-user organisation posted it, but the role is not about a system. The keyword appears in passing", False),
        ("UNCLEAR       Title, company and visible text are not enough to decide", False),
        ("", False),
        ("Decide in this order", True),
        ("1. Recruitment or staffing firm?  -> AGENCY, even when the client is named", False),
        ("2. Vendor, integrator or IT consultancy, and the role serves their clients?  -> VENDOR", False),
        ("3. Is the role about a business system for the poster's own organisation?  -> BUYER", False),
        ("4. Otherwise NOT_SIGNAL, or UNCLEAR if you genuinely cannot tell", False),
        ("", False),
        ("The rule I applied most often, and the one worth challenging", True),
        ("Someone who IMPLEMENTS, MIGRATES, ADMINISTERS, GOVERNS or OWNS a system = BUYER.", False),
        ("Someone who merely USES it (a marketer running CRM campaigns, an accountant posting in SAP) = NOT_SIGNAL.", False),
        ("If you disagree with that line, say so. It moves the headline number more than any other decision.", False),
        ("", False),
        ("Two rules that protect the data", True),
        ("Judge only what is shown. Do not look the company up: the classifier will only ever see these three fields.", False),
        ("Use UNCLEAR when it is genuinely unclear. 93% of descriptions are cut off, and a forced guess corrupts the measurement.", False),
        ("", False),
        ("Rows I found hardest, worth checking first:", True),
        ("11, 13, 16, 73, 88, 132, 179, 193, 211, 214, 223", False),
        ("", False),
        ("Full rules with worked examples: labelling_guide.md", False),
    ]
    for text, bold in lines:
        ws.append([text])
        c = ws.cell(row=ws.max_row, column=1)
        c.font = Font(name=FONT, size=11, bold=bold, color="1F3864" if bold else "000000")
    ws.column_dimensions["A"].width = 125
    ws.sheet_view.showGridLines = False
    return ws


def main():
    wb = Workbook()
    wb.remove(wb.active)
    build_guide(wb)

    review_cols = [("row_id", "Row"), ("title", "Job title"), ("company", "Company"),
                   ("description", "Ad text (truncated by the source at 500 characters)"),
                   ("claude_label", "My label"), ("claude_reason", "Why I chose it"),
                   ("final_label", "FINAL LABEL (edit me)"), ("your_note", "Your note")]
    review = read("sample_labelled.csv")
    ws = build_sheet(wb, "Review 250", review, review_cols, "final_label", prefill_from="claude_label")
    add_summary(ws, "G", ws.max_row, 10)

    hold_cols = [("row_id", "Row"), ("title", "Job title"), ("company", "Company"),
                 ("description", "Ad text (truncated by the source at 500 characters)"),
                 ("label", "YOUR LABEL (edit me)"), ("note", "Your note")]
    holdout = read("blind_holdout.csv")
    ws2 = build_sheet(wb, "Blind holdout 50", holdout, hold_cols, "label")
    add_summary(ws2, "E", ws2.max_row, 8)

    wb.save(OUT)
    print(f"written: {OUT.name}")
    print(f"  Review 250       rows {len(review)}")
    print(f"  Blind holdout 50 rows {len(holdout)}")


if __name__ == "__main__":
    main()
