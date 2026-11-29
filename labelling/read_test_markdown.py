"""Read the answers from labelling/test_set_to_label.md.

Checks every answer is B, N or U, reports progress and anything malformed, and, once all 250
are answered, writes labelling/test_labels.csv: the sealed test set (row, label, note), joined
to the sampling record in test_key.csv when it is used.

Accepts three layouts: the full file (answers under each "## Ad N of 250" heading), a compact
list of "N. Answer: X" lines each followed by "Note: ...", or bare "N. X" lines.

Usage: python labelling/read_test_markdown.py [path] [--seal]   (default: test_set_to_label.md)
Only --seal writes test_labels.csv, so checking a file can never seal it by accident.
"""

import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "labelling" / "test_set_to_label.md"
OUT = ROOT / "labelling" / "test_labels.csv"
LABELS = {"B": "BUYER", "N": "NOT_BUYER", "U": "UNSURE"}


def main():
    args = [a for a in sys.argv[1:] if a != "--seal"]
    seal = "--seal" in sys.argv
    source = Path(args[0]) if args else SOURCE
    text = source.read_text(encoding="utf-8")
    if re.search(r"^# The \d+ ads", text, flags=re.M):         # the full file
        ads = re.split(r"^# The \d+ ads", text, maxsplit=1, flags=re.M)[1]   # skip the guide
        blocks = re.split(r"^## Ad (\d+) of \d+\s*$", ads, flags=re.M)[1:]
    elif re.search(r"^\d+\.[ \t]*Answer:", text, flags=re.M):   # the compact list
        blocks = re.split(r"^(\d+)\.[ \t]*(?=Answer:)", text, flags=re.M)[1:]
    else:                                                        # bare "12. B" lines
        blocks = []
        for row, value in re.findall(r"^(\d+)\.[ \t]*(\S*)[ \t]*$", text, flags=re.M):
            blocks += [row, f"Answer: {value}\n"]
    answers, problems = {}, []
    for row, body in zip(blocks[0::2], blocks[1::2]):
        answer = re.search(r"^Answer:[ \t]*(.*)$", body, flags=re.M)
        note = re.search(r"^Note:[ \t]*(.*)$", body, flags=re.M)
        value = (answer.group(1).strip().upper() if answer else "")[:1]
        if not value:
            continue
        if value not in LABELS:
            problems.append(f"ad {row}: answer '{answer.group(1).strip()}' is not B, N or U")
            continue
        answers[int(row)] = (LABELS[value], note.group(1).strip() if note else "")

    total = len(blocks) // 2
    if total == 0:
        print("no ads found in this file: check it is a labelling file")
        return
    # Where a finished file is saved: the 250-ad sealed test set, the 300-ad relabel, or the
    # 40-ad weekly check (E2). Anything else is refused, so no other file can overwrite the
    # sealed test set.
    out = {250: OUT, 300: ROOT / "labelling" / "relabel_300_labels.csv",
           40: ROOT / "labelling" / "weekly_check_2026-10-19_labels.csv"}.get(total)
    counts = {name: sum(1 for a, _ in answers.values() if a == name) for name in LABELS.values()}
    print(f"answered {len(answers)} of {total}: " + ", ".join(f"{k} {v}" for k, v in counts.items()))
    for p in problems:
        print("  problem:", p)
    missing = [r for r in range(1, total + 1) if r not in answers]
    if missing:
        print(f"  still blank: {len(missing)} ads, first ones: {missing[:10]}")
        return
    if problems:
        return
    if out is None:
        print(f"complete, but a file of {total} ads has no place to be saved")
        return
    if not seal:
        print(f"complete and valid. Run again with --seal to write {out.relative_to(ROOT)}.")
        return
    with open(out, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["row", "label", "note"])
        for row in sorted(answers):
            writer.writerow([row, *answers[row]])
    print(f"complete: wrote {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
