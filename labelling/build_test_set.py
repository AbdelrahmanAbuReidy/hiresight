"""Draw the sealed test set for Modelling: 250 keyword-matched postings, never seen before.

Why a new set: the 50-ad gold set holds only six buyers, too few to measure precision, and
the 250 review labels were drafted by an AI, which would flatter an AI classifier. These
250 are labelled blind by Abdelrahman alone, sealed before any model is built, and used
exactly once, for the final comparison.

Same method as build_sample.py, so the two samples are comparable:
  - population: keyword-matched job postings (reposts counted once), none already labelled
  - strata: the rarest search term that matched each posting
  - square-root allocation between equal and proportional shares, at least 2 per term
  - weight = postings in the stratum / postings sampled from it
  - a fixed random seed, so the draw can be reproduced exactly

Reads the warehouse built by dbt. Writes:
  labelling/test_key.csv   row, ad id, posting id, stratum, weight (the sampling record)
  labelling/test_ads.json  what the labeller sees: title, company, description, link
"""

import csv
import json
import math
import random
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
TARGET = 250
MIN_PER_TERM = 2
SEED = 20261019


def main():
    con = duckdb.connect(str(ROOT / "transform" / "warehouse.duckdb"), read_only=True)

    already_labelled = {r[0] for r in con.sql("select distinct ad_id from fact_label").fetchall()}

    # One ad per posting: the earliest, so the description is the original wording.
    postings = con.sql("""
        with ad_terms as (
            select f.posting_id, f.ad_id, f.title, c.company_name, f.description, f.redirect_url,
                   f.posted_date_key, list(b.search_term order by b.search_term) as terms
            from fact_job_ad f
            join bridge_job_ad_term b on b.ad_id = f.ad_id
            join dim_company c on c.company_key = f.company_key
            where f.found_by_keyword
            group by all
        )
        select * from ad_terms
        qualify row_number() over (partition by posting_id order by posted_date_key, ad_id) = 1
    """).fetchall()

    # Drop any posting containing an ad that was already labelled.
    labelled_postings = {r[0] for r in con.sql(f"""
        select distinct posting_id from fact_job_ad
        where ad_id in ({",".join(f"'{a}'" for a in already_labelled)})""").fetchall()}
    rows = {p[0]: p for p in postings if p[0] not in labelled_postings}
    print(f"keyword postings: {len(postings):,}; never labelled: {len(rows):,}")

    term_size = {}
    for p in rows.values():
        for t in p[7]:
            term_size[t] = term_size.get(t, 0) + 1
    strata = {}
    for posting_id, p in rows.items():
        primary = min(p[7], key=lambda t: (term_size[t], t))
        strata.setdefault(primary, []).append(posting_id)

    sizes = {t: len(v) for t, v in strata.items()}
    root_total = sum(math.sqrt(n) for n in sizes.values())
    alloc = {t: min(n, max(MIN_PER_TERM, round(TARGET * math.sqrt(n) / root_total)))
             for t, n in sizes.items()}
    while sum(alloc.values()) != TARGET:
        diff = TARGET - sum(alloc.values())
        for t in sorted(alloc, key=lambda t: -sizes[t]):
            if diff == 0:
                break
            if diff > 0 and alloc[t] < sizes[t]:
                alloc[t] += 1; diff -= 1
            elif diff < 0 and alloc[t] > MIN_PER_TERM:
                alloc[t] -= 1; diff += 1

    rng = random.Random(SEED)
    picked = []
    for term in sorted(strata):
        for posting_id in rng.sample(sorted(strata[term]), alloc[term]):
            picked.append((posting_id, term, sizes[term] / alloc[term]))
    rng.shuffle(picked)

    key, ads = [], []
    for i, (posting_id, term, weight) in enumerate(picked, start=1):
        p = rows[posting_id]
        key.append({"row": i, "ad_id": p[1], "posting_id": posting_id, "stratum": term,
                    "sampling_weight": round(weight, 3), "posted": str(p[6])})
        ads.append({"row": i, "title": p[2], "company": p[3], "description": p[4], "url": p[5]})

    with open(ROOT / "labelling" / "test_key.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(key[0]))
        writer.writeheader()
        writer.writerows(key)
    (ROOT / "labelling" / "test_ads.json").write_text(json.dumps(ads, ensure_ascii=False, indent=0),
                                                      encoding="utf-8")
    print(f"sampled {len(picked)} postings from {len(strata)} strata (seed {SEED})")
    print(f"weights from {min(w for _, _, w in picked):.1f} to {max(w for _, _, w in picked):.1f}")


if __name__ == "__main__":
    main()
