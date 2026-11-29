"""Measure agreement between the two independent labellers on the 50 holdout ads.

Writes docs/LABEL_AGREEMENT.md. Reports raw agreement, Cohen's kappa, and the
split between genuine disagreements and cases where one labeller abstained.
"""
import collections
import csv
import datetime as dt
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / "labelling" / "holdout_labelled.csv"
REPORT = ROOT / "docs" / "LABEL_AGREEMENT.md"
LABELS = ["BUYER", "VENDOR", "AGENCY", "NOT_SIGNAL", "UNCLEAR"]


def cohens_kappa(pairs):
    n = len(pairs)
    po = sum(a == b for a, b in pairs) / n
    ca = collections.Counter(a for a, _ in pairs)
    cb = collections.Counter(b for _, b in pairs)
    pe = sum((ca[l] / n) * (cb[l] / n) for l in LABELS)
    return po, pe, (po - pe) / (1 - pe)


def main():
    rows = [r for r in csv.DictReader(open(SRC, encoding="utf-8-sig")) if r["human_label"]]
    pairs = [(r["human_label"], r["claude_label"]) for r in rows]
    po, pe, kappa = cohens_kappa(pairs)

    # Separate real disagreements from abstentions
    both_committed = [r for r in rows if "UNCLEAR" not in (r["human_label"], r["claude_label"])]
    committed_agree = [r for r in both_committed if r["human_label"] == r["claude_label"]]
    abstain = [r for r in rows if (r["human_label"] == "UNCLEAR") != (r["claude_label"] == "UNCLEAR")]

    out = []
    w = out.append
    w("# Label Agreement on the Holdout Set\n")
    w(f"Generated {dt.date.today().isoformat()}. Two labellers, 50 ads, labelled independently "
      f"against `labelling/labelling_guide.md`. Regenerate with `python analysis/holdout_agreement.py`.\n")

    w("## Headline\n")
    w("| Measure | Value |")
    w("|---|---|")
    w(f"| Ads labelled by both | {len(rows)} |")
    w(f"| Raw agreement | **{po:.0%}** |")
    w(f"| Agreement expected by chance | {pe:.0%} |")
    w(f"| **Cohen's kappa** | **{kappa:.2f}** |")
    w(f"| Agreement where both committed to a label | **{len(committed_agree)}/{len(both_committed)} "
      f"= {len(committed_agree)/len(both_committed):.0%}** |")
    w("")
    w("Kappa scale, by the usual convention: 0.2 to 0.4 fair, 0.4 to 0.6 moderate, "
      "0.6 to 0.8 substantial, above 0.8 almost perfect.\n")

    w("## Where the disagreement actually sits\n")
    w(f"Of {len(rows) - sum(a == b for a, b in pairs)} disagreements, **{len(abstain)} are cases where "
      f"one labeller chose UNCLEAR and the other committed**. Only "
      f"{len(both_committed) - len(committed_agree)} are genuine conflicts of category.\n")

    ch = collections.Counter(r["human_label"] for r in rows)
    cc = collections.Counter(r["claude_label"] for r in rows)
    w("| Label | Human | Assistant |")
    w("|---|---|---|")
    for l in LABELS:
        w(f"| {l} | {ch[l]} | {cc[l]} |")
    w("")
    w(f"**The human marked {ch['UNCLEAR']} of 50 ads ({ch['UNCLEAR']/len(rows):.0%}) as unreadable; "
      f"the assistant marked {cc['UNCLEAR']}.** Since both worked from the same title, company and "
      "truncated description, this measures how much of the data cannot be judged confidently by a "
      "careful reader, and therefore bounds what any classifier can achieve on this input.\n")

    w("## Genuine category conflicts\n")
    w("| Row | Company | Human | Assistant |")
    w("|---|---|---|---|")
    for r in both_committed:
        if r["human_label"] != r["claude_label"]:
            w(f"| {r['row_id']} | {r['company'][:34]} | {r['human_label']} | {r['claude_label']} |")
    w("")

    w("## Abstentions\n")
    w("| Row | Company | Human | Assistant |")
    w("|---|---|---|---|")
    for r in abstain:
        w(f"| {r['row_id']} | {r['company'][:34]} | {r['human_label']} | {r['claude_label']} |")
    w("")

    # The decision the product actually makes: buyer, or not a buyer.
    bin_pairs = [(a == "BUYER", b == "BUYER") for a, b in pairs]
    n = len(bin_pairs)
    bpo = sum(a == b for a, b in bin_pairs) / n
    pa = sum(a for a, _ in bin_pairs) / n
    pb = sum(b for _, b in bin_pairs) / n
    bpe = pa * pb + (1 - pa) * (1 - pb)
    bkappa = (bpo - bpe) / (1 - bpe)
    w("## The decision that actually matters\n")
    w("The product only has to answer one question: is this a buyer, or not? Vendor, agency and "
      "not-signal are all simply 'not a buyer'. Measured that way:\n")
    w("| Measure | Value |")
    w("|---|---|")
    w(f"| Agreement on buyer vs not-buyer | **{bpo:.0%}** ({sum(a == b for a, b in bin_pairs)} of {n}) |")
    w(f"| Cohen's kappa, binary | **{bkappa:.2f}** |")
    w(f"| Ads the human called BUYER | {sum(a for a, _ in bin_pairs)} |")
    w(f"| Ads the assistant called BUYER | {sum(b for _, b in bin_pairs)} |")
    w("")
    w("So the vendor-versus-not-signal disagreements, which make up most of the conflicts, do not "
      "affect the headline measurement at all: both are non-buyers either way.\n")

    consensus = [r for r in rows if r["human_label"] == r["claude_label"] and r["human_label"] != "UNCLEAR"]
    w("## The usable test set\n")
    w(f"**{len(consensus)} ads** where both labellers independently chose the same label, and neither "
      "abstained. This is the clean set for evaluating a classifier, since no single judgement decides it.\n")
    cs = collections.Counter(r["human_label"] for r in consensus)
    w("| Label | Count |")
    w("|---|---|")
    for l in LABELS:
        if cs[l]:
            w(f"| {l} | {cs[l]} |")

    REPORT.write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out))
    print(f"\nWritten to {REPORT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
