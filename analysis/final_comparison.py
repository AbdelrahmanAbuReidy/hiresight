"""M5: the one final comparison of every rung on the sealed test set (250 ads, 14 buyers).

Procedure frozen in docs/MODELLING_PLAN.md (section M5) before this was run. Nothing here is
tuned: the rules, the saved text model and AI set-up A are scored exactly as they were frozen.

Writes:
  docs/MODEL_COMPARISON.md            the comparison tables (no ad text)
  analysis/output/final_errors.csv    every miss and false flag of rungs 2 and 3, for reading
                                      (git-ignored: it holds ad text)

Usage: python analysis/final_comparison.py
Needs: analysis/output/text_model.joblib (M3) and set-up A's test answers in the cache
       (python analysis/llm_classifier.py --setup A --final)
"""

import sys
from pathlib import Path

import duckdb
import joblib
import numpy as np
from sklearn.metrics import average_precision_score

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evaluate_models import wilson                       # noqa: E402
from llm_classifier import PROMPT_VERSION, read_cache    # noqa: E402
from text_model import load                              # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "analysis" / "output"


def measures(flagged, y, w):
    """Precision, recall and F1 for one yes or no prediction, with a 95% range on precision."""
    hits = flagged & y
    k, n = int(hits.sum()), int(flagged.sum())
    precision = k / n if n else 0.0
    recall = k / y.sum()
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    lo, hi = wilson(k, n)
    w_prec = (w * hits).sum() / (w * flagged).sum() if n else 0.0
    return dict(flagged=n, hits=k, precision=precision, lo=lo, hi=hi, recall=recall, f1=f1, w_prec=w_prec)


def top(scores, n):
    """Flag the n highest-scored ads."""
    flagged = np.zeros(len(scores), bool)
    flagged[np.argsort(-scores)[:n]] = True
    return flagged


def verdict(a, b):
    """Is model a's precision proven better than b's? Only if the 95% ranges do not overlap."""
    if a["lo"] > b["hi"]:
        return "better, proven"
    if a["precision"] > b["precision"]:
        return "ahead, not proven"
    return "not better"


def main():
    df = load("test")
    y = df.is_buyer.to_numpy()
    w = df.sampling_weight.to_numpy()
    con = duckdb.connect(str(ROOT / "transform" / "warehouse.duckdb"), read_only=True)
    rules = dict(((a, (r0, r1)) for a, r0, r1 in
                  con.sql("select ad_id, rung0_buyer, rung1_buyer from rule_predictions").fetchall()))
    unsure = int(con.sql("select count(*) from fact_label where is_official and label_set = 'test' "
                         "and label = 'UNSURE'").fetchone()[0])
    con.close()

    # Rung 3 answers: set-up A, prompt version 1, every test ad answered
    answers = {r["ad_id"]: r for r in read_cache() if r["setup"] == "A" and r["prompt_version"] == PROMPT_VERSION}
    missing = [a for a in df.ad_id if a not in answers]
    if missing:
        sys.exit(f"{len(missing)} test ads have no set-up A answer yet; run llm_classifier.py --setup A --final")

    # Rung 2 scores from the model saved in M3, never refitted
    model = joblib.load(OUT / "text_model.joblib")
    X = df.drop(columns=["is_buyer", "sampling_weight", "ad_id", "company_name"])
    p = model.predict_proba(X)[:, 1]

    r0 = np.array([bool(rules[a][0]) for a in df.ad_id])
    r1 = np.array([bool(rules[a][1]) for a in df.ad_id])
    r3 = np.array([answers[a]["label"] == "BUYER" for a in df.ad_id])
    results = {
        "Rung 0: keyword baseline": measures(r0, y, w),
        "Rung 1: registry and agency rules": measures(r1, y, w),
        "Rung 2: own text model, at rung 1's flag count": measures(top(p, r1.sum()), y, w),
        "Rung 2 at rung 3's flag count (supplementary)": measures(top(p, r3.sum()), y, w),
        "Rung 3: AI set-up A, prompt v1": measures(r3, y, w),
    }
    base, ai = results["Rung 0: keyword baseline"], results["Rung 3: AI set-up A, prompt v1"]

    lines = [f"Sealed test set: {len(df)} ads, {y.sum()} buyers, {unsure} unsure (counted as not a buyer); "
             "every rung scored once\n",
             "| Model | Flagged | Buyers caught | Precision (95% range) | Precision weighted | Recall | F1 | "
             "Against keywords |",
             "|---|---|---|---|---|---|---|---|"]
    for name, m in results.items():
        against = "" if m is base else verdict(m, base)
        lines.append(f"| {name} | {m['flagged']} | {m['hits']} of {y.sum()} | {m['precision']:.1%} "
                     f"({m['lo']:.0%} to {m['hi']:.0%}) | {m['w_prec']:.1%} | {m['recall']:.1%} | "
                     f"{m['f1']:.2f} | {against} |")
    same = results["Rung 2 at rung 3's flag count (supplementary)"]
    lines += ["", f"Rung 3 against rung 2 at the same workload: {verdict(ai, same)}", "",
              "Rung 2's ranking:", "",
              "| Measure | Value |", "|---|---|",
              f"| Average precision (a random ranking scores {y.mean():.3f}) | {average_precision_score(y, p):.3f} |"]
    for k in (20, 40):
        m = measures(top(p, k), y, w)
        lines.append(f"| Buyers among the top {k} | {m['hits']} of {k} ({m['precision']:.0%}) |")
    report = "\n".join(lines)
    print(report)

    (ROOT / "docs" / "MODEL_COMPARISON.md").write_text(
        "# Model comparison on the sealed test set\n\n"
        "Written by `analysis/final_comparison.py` (Modelling step 5). The procedure was frozen in "
        "`MODELLING_PLAN.md` before this ran; the test set is used once. Labels: Abdelrahman's, blind.\n\n"
        + report + "\n\n*Job data: Jobs by Adzuna.*\n", encoding="utf-8", newline="\n")

    # Every miss and false flag of rungs 2 and 3, for the error analysis
    df["rung2_score"] = p.round(3)
    df["rung2_flag_same_workload"] = top(p, r3.sum())
    df["rung2_flag_designed"] = top(p, r1.sum())
    df["rung1_flag"] = r1
    df["rung3_flag"] = r3
    df["rung3_answer"] = [answers[a]["label"] for a in df.ad_id]
    df["rung3_reason"] = [answers[a]["reason"] for a in df.ad_id]
    errors = df[(df.rung3_flag != df.is_buyer) | (df.rung2_flag_same_workload != df.is_buyer)
                | (df.is_buyer & ~df.rung2_flag_designed)]
    errors.drop(columns=["sampling_weight"]).to_csv(OUT / "final_errors.csv", index=False)
    print(f"\n{len(errors)} ads with an error by rung 2 or 3 written to analysis/output/final_errors.csv")


if __name__ == "__main__":
    main()
