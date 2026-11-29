"""Rung 2: own text model. TF-IDF and logistic regression on Abdelrahman's training labels.

Design frozen in docs/MODELLING_PLAN.md before this was run. Scores only on the 300 training
labels, with nested cross-validation; never reads the sealed test set. Trains one final model
on all 300 and saves it for the M5 comparison.

Usage: python analysis/text_model.py
"""

import re
import sys
from pathlib import Path

import duckdb
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.model_selection import GridSearchCV, RepeatedStratifiedKFold, StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "analysis" / "output"
SEED = 20261019
STAFFING_NAME = re.compile(r"recruit|staffing|manpower|talent|headhunt|personnel|executive search|employment agency")
FOR_CLIENT = re.compile(r"our client|my client|on behalf of|partnering with")


def load(label_set="training"):
    """The labelled ads with their text and evidence. This script only ever passes 'training';
    final_comparison.py passes 'test' once, in M5, to score the saved model."""
    if label_set not in ("training", "test"):
        sys.exit(f"unknown label set {label_set}")
    con = duckdb.connect(str(ROOT / "transform" / "warehouse.duckdb"), read_only=True)
    df = con.sql(f"""
        select l.is_buyer, l.sampling_weight, e.*
        from fact_label l
        join ({EVIDENCE_SQL}) e using (ad_id)
        where l.is_official and l.label_set = $label_set
        order by l.ad_id""", params={"label_set": label_set}).df()
    con.close()
    return add_flags(df)


# Every input the model reads, for any ad. Shared with pipeline/predict.py, so the daily
# scores are computed from exactly the same inputs as in M3 and M5.
EVIDENCE_SQL = """
    select f.ad_id, f.title, f.description, f.seniority_band, f.names_a_product,
           c.company_name, coalesce(c.role_hint, 'none') as role_hint,
           coalesce(c.sells_it_to_government, false) as gov_it_supplier,
           coalesce(c.is_employer_hidden, false) as hidden_employer
    from fact_job_ad f
    join dim_company c on c.company_key = f.company_key"""


def add_flags(df):
    df["staffing_name"] = df.company_name.str.lower().str.contains(STAFFING_NAME)
    df["for_client"] = (df.title + " " + df.description).str.lower().str.contains(FOR_CLIENT)
    return df


def build_pipeline():
    text = dict(ngram_range=(1, 2), stop_words="english", min_df=2, sublinear_tf=True)
    features = ColumnTransformer([
        ("title", TfidfVectorizer(**text), "title"),
        ("description", TfidfVectorizer(**text), "description"),
        ("categories", OneHotEncoder(handle_unknown="ignore"), ["role_hint", "seniority_band"]),
        ("flags", "passthrough", ["gov_it_supplier", "hidden_employer", "staffing_name",
                                  "for_client", "names_a_product"]),
    ])
    model = LogisticRegression(class_weight="balanced", solver="liblinear", max_iter=5000)
    return Pipeline([("features", features), ("model", model)])


def tuned(seed):
    """Logistic regression whose C is chosen by an inner cross-validation on the fold's own data."""
    return GridSearchCV(build_pipeline(), {"model__C": [0.1, 0.3, 1, 3, 10]},
                        scoring="average_precision",
                        cv=StratifiedKFold(3, shuffle=True, random_state=seed))


def precision_recall_at(scores, y, w, n_flag):
    order = np.argsort(-scores)[:n_flag]
    flagged = np.zeros(len(y), bool)
    flagged[order] = True
    hits = flagged & y
    return (hits.sum() / flagged.sum(), (w * hits).sum() / (w * flagged).sum(),
            hits.sum() / y.sum(), (w * hits).sum() / (w * y).sum())


def main():
    df = load()
    X = df.drop(columns=["is_buyer", "sampling_weight", "ad_id", "company_name"])
    y = df.is_buyer.to_numpy()
    w = df.sampling_weight.to_numpy()
    print(f"training labels: {len(df)} ads, {y.sum()} buyers")

    # Nested cross-validation: every ad is scored by models that never saw it, 10 times over
    outer = RepeatedStratifiedKFold(n_splits=5, n_repeats=10, random_state=SEED)
    scores = np.zeros(len(df))
    counts = np.zeros(len(df))
    chosen_c, fold_ap = [], []
    for i, (train, test) in enumerate(outer.split(X, y)):
        search = tuned(SEED + i).fit(X.iloc[train], y[train])
        p = search.predict_proba(X.iloc[test])[:, 1]
        scores[test] += p
        counts[test] += 1
        chosen_c.append(search.best_params_["model__C"])
        fold_ap.append(average_precision_score(y[test], p))
    scores /= counts

    base = y.mean()
    ap = average_precision_score(y, scores)
    ap_w = average_precision_score(y, scores, sample_weight=w)
    n_rung1 = round(0.579 * len(df))                       # flag the same share as rung 1
    print(f"\naverage precision: {ap:.3f} unweighted, {ap_w:.3f} weighted "
          f"(a random ranking scores about {base:.3f}); per fold {np.mean(fold_ap):.3f} "
          f"+- {np.std(fold_ap):.3f}")
    print("regularisation C chosen per fold:", {c: chosen_c.count(c) for c in sorted(set(chosen_c))})
    for k in (20, 40):
        top = np.argsort(-scores)[:k]
        print(f"precision among the top {k}: {y[top].sum()} of {k} = {y[top].mean():.0%}")
    p_u, p_w, r_u, r_w = precision_recall_at(scores, y, w, n_rung1)
    print(f"flagging the same share as rung 1 ({n_rung1} ads): precision {p_u:.1%} unweighted, "
          f"{p_w:.1%} weighted; recall {r_u:.1%} unweighted, {r_w:.1%} weighted")

    # One final model on all 300, for the sealed-set comparison in M5
    final = tuned(SEED).fit(X, y)
    OUT.mkdir(parents=True, exist_ok=True)
    joblib.dump(final.best_estimator_, OUT / "text_model.joblib")
    pd.DataFrame({"ad_id": df.ad_id, "is_buyer": y, "oof_score": scores}).to_csv(
        OUT / "text_model_oof_training.csv", index=False)
    print(f"\nfinal model: C = {final.best_params_['model__C']}, saved to analysis/output/text_model.joblib")

    # What the final model learned
    pipe = final.best_estimator_
    names = pipe.named_steps["features"].get_feature_names_out()
    coefs = pipe.named_steps["model"].coef_[0]
    order = np.argsort(coefs)
    for heading, picks in (("pushes towards BUYER", order[::-1][:12]), ("pushes towards NOT A BUYER", order[:12])):
        print(f"\n{heading}:")
        for i in picks:
            print(f"   {coefs[i]:+.2f}  {names[i].replace('__', ': ').replace('categories: ', '')}")


if __name__ == "__main__":
    main()
