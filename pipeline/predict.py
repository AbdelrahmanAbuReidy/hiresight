"""Daily buyer predictions for every keyword posting, using the models frozen in Modelling.

  1. Text model (rung 2, frozen in M3, tested in M5) scores every keyword ad not scored yet.
     Free and local, so every ad always has a score.
  2. AI model (rung 3, set-up A with prompt version 1, chosen in M4, tested in M5) labels one
     ad per posting not labelled yet, newest postings first, until the day's free allowance
     is used. Postings it has not reached keep the verdict PENDING and are still ranked by
     the text model's score. No new threshold is invented for the text model after the test.

Both results are appended to files in data/predictions/ and committed, so no ad is ever
scored or paid for twice. If Cloudflare credentials are missing or Cloudflare fails, step 2
stops, everything labelled so far is kept, and the run carries on: the pipeline never fails
or costs money because of the AI.

Runs in GitHub Actions after each collection. Do not also run it on the laptop once the
Actions secrets are set: both would append to the same files.

Usage: python pipeline/predict.py [--max-ai N]
"""

import argparse
import csv
import json
import sys
from pathlib import Path

import duckdb
import joblib

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "analysis"))
from llm_classifier import DAILY_FILE, classify, credentials, neurons_used_today, read_jsonl  # noqa: E402
from text_model import EVIDENCE_SQL, add_flags                            # noqa: E402

PREDICTIONS = ROOT / "data" / "predictions"
TEXT_SCORES = PREDICTIONS / "text_model_v1.csv"
AI_LABELS = DAILY_FILE
TEXT_MODEL = ROOT / "pipeline" / "models" / "text_model_v1.joblib"
SETUP = "A"
DAILY_BUDGET = 9000      # neurons a day (UTC); Cloudflare gives 10,000 free, the rest is headroom


def score_text(con):
    """Step 1: the text model scores every keyword ad it has not scored yet."""
    done = set()
    if TEXT_SCORES.exists():
        with open(TEXT_SCORES, encoding="utf-8") as f:
            done = {row["ad_id"] for row in csv.DictReader(f)}
    df = con.sql(f"""
        select e.* from ({EVIDENCE_SQL}) e
        join fact_job_ad f using (ad_id)
        where f.found_by_keyword
        order by e.ad_id""").df()
    df = df[~df.ad_id.isin(done)]
    if df.empty:
        print("text model: no new ads to score")
        return
    model = joblib.load(TEXT_MODEL)
    scores = model.predict_proba(add_flags(df)[list(model.feature_names_in_)])[:, 1]
    new_file = not TEXT_SCORES.exists()
    with open(TEXT_SCORES, "a", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        if new_file:
            writer.writerow(["ad_id", "text_score"])
        writer.writerows(zip(df.ad_id, scores.round(6)))
    print(f"text model: scored {len(df):,} new ads")


def postings_to_label(con, labelled):
    """One ad per posting not labelled yet: its latest ad, newest postings first. Only the
    postings the product shows (keyword-matched, named employer)."""
    rows = con.sql("""
        select f.ad_id, f.posting_id, c.company_name as company, f.title, f.description
        from fact_job_ad f
        join dim_company c on c.company_key = f.company_key
        where f.found_by_keyword and not c.is_employer_hidden
        order by f.posted_date_key desc, f.ad_id desc""").fetchall()
    ads = [dict(zip(["ad_id", "posting_id", "company", "title", "description"], r)) for r in rows]
    done_postings = {ad["posting_id"] for ad in ads if ad["ad_id"] in labelled}
    todo, seen = [], set()
    for ad in ads:
        if ad["posting_id"] not in done_postings and ad["posting_id"] not in seen:
            seen.add(ad["posting_id"])
            todo.append(ad)
    return todo


def label_with_ai(con, max_ads):
    """Step 2: the AI labels new postings within the day's free allowance."""
    account, token = credentials()
    if not token:
        print("AI model: no Cloudflare credentials, skipped; new postings stay PENDING")
        return
    labelled = {r["ad_id"] for r in read_jsonl(AI_LABELS)}
    todo = postings_to_label(con, labelled)
    used = neurons_used_today(account, token)
    print(f"AI model: {len(todo):,} postings waiting; {used:,.0f} neurons used today")
    done = 0
    with open(AI_LABELS, "a", encoding="utf-8", newline="\n") as out:
        for ad in todo[:max_ads]:
            if used >= DAILY_BUDGET:
                print(f"AI model: daily allowance reached at {used:,.0f} neurons; the rest wait for tomorrow")
                break
            try:
                record = classify(account, token, SETUP, ad)
            except Exception as error:                     # Cloudflare down: keep what is done
                print(f"AI model: stopped after {done} postings, Cloudflare error: {str(error)[:150]}")
                break
            used += record["neurons"] or 0
            out.write(json.dumps(record) + "\n")
            out.flush()
            done += 1
            if done % 250 == 0:
                print(f"  {done:,} labelled, {used:,.0f} neurons used today")
    print(f"AI model: labelled {done:,} postings; {max(len(todo) - done, 0):,} still pending; "
          f"{used:,.0f} neurons used today")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-ai", type=int, default=5000, help="most postings the AI labels in one run")
    args = parser.parse_args()
    PREDICTIONS.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(ROOT / "transform" / "warehouse.duckdb"), read_only=True)
    score_text(con)
    label_with_ai(con, args.max_ai)
    con.close()


if __name__ == "__main__":
    main()
