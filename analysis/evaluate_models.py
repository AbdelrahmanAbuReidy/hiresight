"""Score every rung of the modelling ladder against Abdelrahman's official blind labels.

By default it scores on the TRAINING labels (300 ads). The sealed test set is used once, in
M5, for all models together, and only with --final: without it, this script refuses to read
the test labels at all.

For each model:
  flagged     ads the model calls buyers
  precision   of the flagged ads, the share that are buyers (weighted by sampling weight,
              and unweighted with a 95% Wilson interval)
  recall      of the real buyers, the share the model flagged (weighted and unweighted)
UNSURE labels count as "not a buyer": a lead the labeller could not confirm is not a lead.

Usage:
  python analysis/evaluate_models.py            # training labels
  python analysis/evaluate_models.py --final    # sealed test set: M5 only
"""

import math
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent

# model name -> (table, prediction column); a new rung adds one line here
MODELS = {
    "Rung 0: keyword baseline": ("rule_predictions", "rung0_buyer"),
    "Rung 1: registry and agency rules": ("rule_predictions", "rung1_buyer"),
}


def wilson(k, n, z=1.96):
    """95% Wilson interval for a proportion k/n: better than k/n +- 2 SE for small counts."""
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (centre - half, centre + half)


def main():
    label_set = "test" if "--final" in sys.argv else "training"
    con = duckdb.connect(str(ROOT / "transform" / "warehouse.duckdb"), read_only=True)
    labels = con.sql(f"""
        select ad_id, is_buyer, label, sampling_weight
        from fact_label where is_official and label_set = '{label_set}'""").fetchall()
    print(f"Scored on the {label_set} labels: {len(labels)} ads, "
          f"{sum(r[1] for r in labels)} buyers, {sum(r[2] == 'UNSURE' for r in labels)} unsure "
          "(counted as not a buyer)\n")

    lines = ["| Model | Flagged | Buyers caught | Precision (weighted) | Precision (unweighted, 95% range) | Recall (weighted) | Recall (unweighted) |",
             "|---|---|---|---|---|---|---|"]
    for name, (table, column) in MODELS.items():
        pred = dict(con.sql(f"select ad_id, {column} from {table}").fetchall())
        rows = [(is_buyer, bool(pred.get(ad_id, False)), w) for ad_id, is_buyer, _, w in labels]
        flagged = [r for r in rows if r[1]]
        hits = [r for r in flagged if r[0]]
        buyers = [r for r in rows if r[0]]
        w_prec = sum(r[2] for r in hits) / sum(r[2] for r in flagged) if flagged else float("nan")
        w_rec = sum(r[2] for r in hits) / sum(r[2] for r in buyers) if buyers else float("nan")
        lo, hi = wilson(len(hits), len(flagged))
        lines.append(f"| {name} | {len(flagged)} | {len(hits)} of {len(buyers)} | {w_prec:.1%} | "
                     f"{len(hits) / len(flagged):.1%} ({lo:.1%} to {hi:.1%}) | {w_rec:.1%} | "
                     f"{len(hits) / len(buyers):.1%} |")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
