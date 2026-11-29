"""Write the original 300-ad sample as a Markdown file for Abdelrahman to relabel blind:
labelling/relabel_300.md

Why: 250 of these were first labelled by Claude and accepted unchanged, and Claude's labels
turned out looser than careful human labels (MODELLING_QUESTIONS Q72). Relabelling all 300 by
hand makes every training label human, under one standard, and the 50 holdout ads he labelled
in September measure how consistent his judgement is over time. No earlier label is shown.
Same rules and answer format as the sealed test set; read back with read_test_markdown.py.
"""

import csv
from pathlib import Path

from make_test_markdown import HEADER

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "labelling" / "relabel_300.md"

INTRO_OLD = HEADER.split("## How to fill it in")[0]
INTRO_NEW = """# Relabel the original 300 ads

These are the 300 ads from the Data Understanding phase. Label every one yourself, carefully,
with the same rules as the sealed test set. No earlier label is shown, neither Claude's nor
your own from September, so each ad is judged fresh.

Agreed before starting: if your new share of buyers falls inside the sealed test set's range,
3.4% to 9.2%, these become the training labels. If it falls outside, the ads where the two
standards disagree are reviewed against the guide before anything is decided.

"""


def main():
    rows = list(csv.DictReader(open(ROOT / "labelling" / "sample_unlabelled.csv", encoding="utf-8-sig")))
    parts = [HEADER.replace(INTRO_OLD, INTRO_NEW).replace("# The 250 ads", f"# The {len(rows)} ads")
                   .replace("When it is complete it is sealed", "When it is complete it is checked")]
    for r in rows:
        description = " ".join(r["description"].split())
        parts.append(
            f"\n## Ad {r['row_id']} of {len(rows)}\n\n"
            f"**Company:** {r['company']}  \n"
            f"**Title:** {r['title']}\n\n"
            f"> {description}\n\n"
            "```\nAnswer:\nNote:\n```\n"
        )
    OUT.write_text("".join(parts), encoding="utf-8", newline="\n")
    print(f"wrote {OUT.relative_to(ROOT)}: {len(rows)} ads, {OUT.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
