"""E2: score the weekly top 20 against Abdelrahman's blind labels (design frozen in docs/EVALUATION.md).

Joins the labels (labelling/weekly_check_2026-10-19_labels.csv) to the key that says which ad
was in which group, and measures the share of genuine buyers in each group, with its 95% Wilson
range. UNSURE counts as not a buyer. The target is met if at least 16 of the top 20 are buyers.

Writes docs/WEEKLY_CHECK.md (companies and titles only, no ad text).
Usage: python analysis/weekly_check.py
"""

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evaluate_models import wilson    # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
WEEK = "2026-10-19"
LABELS = ROOT / "labelling" / f"weekly_check_{WEEK}_labels.csv"
KEY = ROOT / "labelling" / f"weekly_check_{WEEK}_key.csv"
ADS = ROOT / "labelling" / f"weekly_check_{WEEK}.md"
OUT = ROOT / "docs" / "WEEKLY_CHECK.md"
TARGET = 16


def companies():
    """Row number to company and title, read from the labelling file itself."""
    found, row = {}, None
    for line in ADS.read_text(encoding="utf-8").splitlines():
        if line.startswith("## Ad "):
            row = int(line.split()[2])
        elif line.startswith("**Company:**"):
            found[row] = [line.removeprefix("**Company:**").strip()]
        elif line.startswith("**Title:**"):
            found[row].append(line.removeprefix("**Title:**").strip())
    return found


def cell(text):
    """Keep a "|" inside a title from breaking the Markdown table, and write the long dashes
    some titles carry as hyphens (the project's writing rule; the raw data is untouched)."""
    return str(text).replace("|", r"\|").replace("\u2014", "-").replace("\u2013", "-")


def main():
    labels = {int(r["row"]): r for r in csv.DictReader(LABELS.read_text(encoding="utf-8").splitlines())}
    key = {int(r["row"]): r for r in csv.DictReader(KEY.read_text(encoding="utf-8").splitlines())}
    names = companies()
    ads = [dict(key[row], label=labels[row]["label"], note=labels[row]["note"],
                company=cell(names[row][0]), title=cell(names[row][1])) for row in sorted(key)]

    summary = []
    for group in ("top_20", "random_20"):
        rows = [a for a in ads if a["group"] == group]
        counts = {l: sum(a["label"] == l for a in rows) for l in ("BUYER", "NOT_BUYER", "UNSURE")}
        k, n = counts["BUYER"], len(rows)
        lo, hi = wilson(k, n)
        summary.append((group, n, counts, k / n, lo, hi))

    # The random 20 also show how the AI does on an unfiltered draw.
    random_rows = [a for a in ads if a["group"] == "random_20"]
    ai_buyers = [a for a in random_rows if a["ai_verdict"] == "BUYER"]

    missed = sum(a["label"] == "BUYER" for a in random_rows if a["ai_verdict"] != "BUYER")
    top = summary[0]
    met = top[2]["BUYER"] >= TARGET
    lines = [
        "# E2: the weekly top 20, checked by hand",
        "",
        f"Week of {WEEK} (Monday to Sunday, Singapore time). Design frozen on 22 Oct 2026 in",
        "`docs/EVALUATION.md` before the list was built. Labels: Abdelrahman's, blind, given on 30 Oct 2026",
        "on 40 shuffled ads (the top 20 and 20 random postings from the same week) without knowing",
        "which was which. UNSURE counts as not a buyer. Written by `analysis/weekly_check.py`.",
        "",
        "| Group | Ads | Buyer | Not a buyer | Unsure | Buyer share | 95% range |",
        "|---|---|---|---|---|---|---|",
    ]
    for group, n, c, share, lo, hi in summary:
        name = "Top 20 (AI buyers, one per company, by text model score)" if group == "top_20" else "Random 20 (same week)"
        lines.append(f"| {name} | {n} | {c['BUYER']} | {c['NOT_BUYER']} | {c['UNSURE']} | "
                     f"{share:.0%} | {lo:.0%} to {hi:.0%} |")
    lines += [
        "",
        f"**Target: at least {TARGET} of the top 20 are genuine buyers. Result: {top[2]['BUYER']} of 20, "
        f"target {'met' if met else 'missed'}.**",
        "",
        f"In the random 20, the AI had called {len(ai_buyers)} BUYER; "
        f"{sum(a['label'] == 'BUYER' for a in ai_buyers)} of them were labelled buyers. "
        f"Of the {len(random_rows) - len(ai_buyers)} it did not call BUYER, "
        f"{missed} {'was' if missed == 1 else 'were'} labelled {'a buyer' if missed == 1 else 'buyers'}.",
        "",
        "## The top 20, in rank order",
        "",
        "| Rank | Company | Title | Text model score | Label | Note |",
        "|---|---|---|---|---|---|",
    ]
    for a in sorted((a for a in ads if a["group"] == "top_20"), key=lambda a: int(a["rank"])):
        lines.append(f"| {a['rank']} | {a['company']} | {a['title']} | {a['text_model_score']} | "
                     f"{a['label']} | {a['note']} |")
    lines += [
        "",
        "## The random 20",
        "",
        "| Company | Title | AI verdict | Label | Note |",
        "|---|---|---|---|---|",
    ]
    for a in sorted(random_rows, key=lambda a: a["company"].lower()):
        lines.append(f"| {a['company']} | {a['title']} | {a['ai_verdict']} | {a['label']} | {a['note']} |")
    lines.append("")
    OUT.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print("\n".join(lines[7:17]))
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
