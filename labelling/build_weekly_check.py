"""Evaluation E2: the weekly top 20, mixed with 20 random postings, to label by hand, blind.

The design was frozen on 22 Oct 2026, before any list was built (docs/EVALUATION.md, E2):
  - postings in the data product first posted in the week of 19 to 25 Oct 2026
  - the top 20: those the AI model calls BUYER, one per company (its highest text model
    score), ranked by the text model's score
  - the random 20: drawn with seed 20261026 from the same week's postings, not in the top 20
  - the 40 shuffled together, so the labeller cannot tell which is which

Each ad is shown as the AI read it: the ad of the posting the AI labelled, with its company,
title and 500-character description, and the same guide as the sealed test set.

Reads the warehouse built by dbt. Writes:
  labelling/weekly_check_2026-10-19.md       the 40 ads to label (open this one)
  labelling/weekly_check_2026-10-19_key.csv  which ad is in which group (do not open before labelling)
"""

import csv
import random
from pathlib import Path

import duckdb

from make_test_markdown import HEADER

ROOT = Path(__file__).resolve().parent.parent
WEEK = "2026-10-19"
SEED = 20261026
OUT = ROOT / "labelling" / f"weekly_check_{WEEK}.md"
KEY = ROOT / "labelling" / f"weekly_check_{WEEK}_key.csv"

INTRO = """# Weekly check: 40 ads to label

These 40 postings are from the week of 19 to 25 October 2026. Some are leads the AI model would
hand a founder that week, some are drawn at random from the same week, all shuffled together.
Label them exactly as you labelled the sealed test set, blind: nothing here tells you which ad
is which, and no AI suggestion appears. The answers measure the weekly top 20 against its
target, 16 of 20 genuine buyers. They are kept apart from the sealed test set.

## How to fill it in

After each ad there is a line:

```
Answer:
```

Write **one letter** after the colon: **B** buyer, **N** not a buyer, **U** unsure. Optionally
add a short note on the `Note:` line. You can stop and continue whenever you like. When you are
done, tell Claude in the chat. Do not open `weekly_check_2026-10-19_key.csv` until then.

"""


def main():
    con = duckdb.connect(str(ROOT / "transform" / "warehouse.duckdb"), read_only=True)

    # Every posting first seen that week, with the ad the AI read for it.
    week = con.sql(f"""
        with ai_ad as (
            select posting_id, ad_id
            from buyer_predictions
            where ai_label is not null
            qualify row_number() over (partition by posting_id order by ai_labelled_at desc, ad_id desc) = 1
        )
        select p.posting_id, a.ad_id, p.company_key, p.ai_verdict, p.text_model_score,
               c.company_name as company, f.title, f.description
        from product_postings p
        join ai_ad a       using (posting_id)
        join fact_job_ad f on f.ad_id = a.ad_id
        join dim_company c on c.company_key = f.company_key
        where p.first_posted_week = date '{WEEK}'
        order by p.posting_id
    """).fetchall()
    columns = ["posting_id", "ad_id", "company_key", "ai_verdict", "text_model_score",
               "company", "title", "description"]
    week = [dict(zip(columns, row)) for row in week]
    pending = con.sql(f"""select count(*) from product_postings
                          where first_posted_week = date '{WEEK}' and ai_verdict = 'PENDING'""").fetchone()[0]
    assert pending == 0, f"{pending} postings of the week still wait for the AI"

    # The top 20: AI buyers, one per company, ranked by the text model's score.
    best = {}
    for p in week:
        if p["ai_verdict"] == "BUYER":
            kept = best.get(p["company_key"])
            if kept is None or (p["text_model_score"], -int(p["posting_id"])) > (kept["text_model_score"], -int(kept["posting_id"])):
                best[p["company_key"]] = p
    top = sorted(best.values(), key=lambda p: (-p["text_model_score"], int(p["posting_id"])))[:20]

    # The random 20, from the rest of the week, then all 40 shuffled.
    rng = random.Random(SEED)
    top_ids = {p["posting_id"] for p in top}
    rest = [p for p in week if p["posting_id"] not in top_ids]
    sample = rng.sample(rest, 20)
    ads = [dict(p, group="top_20", rank=i) for i, p in enumerate(top, 1)] + \
          [dict(p, group="random_20", rank="") for p in sample]
    rng.shuffle(ads)

    guide = HEADER.split("## The question", 1)[1].split("---", 1)[0]
    parts = [INTRO, "## The question", guide, "---\n\n# The 40 ads\n"]
    for row, ad in enumerate(ads, 1):
        description = " ".join(ad["description"].split())
        parts.append(f"\n## Ad {row} of {len(ads)}\n\n"
                     f"**Company:** {ad['company']}  \n"
                     f"**Title:** {ad['title']}\n\n"
                     f"> {description}\n\n"
                     "```\nAnswer:\nNote:\n```\n")
    OUT.write_text("".join(parts), encoding="utf-8", newline="\n")
    with open(KEY, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["row", "ad_id", "posting_id", "group", "rank", "ai_verdict", "text_model_score"])
        for row, ad in enumerate(ads, 1):
            writer.writerow([row, ad["ad_id"], ad["posting_id"], ad["group"], ad["rank"],
                             ad["ai_verdict"], ad["text_model_score"]])

    buyers = sum(p["ai_verdict"] == "BUYER" for p in week)
    print(f"week of {WEEK}: {len(week):,} postings, {buyers} AI buyers from {len(best)} companies")
    print(f"top 20 scores: {top[0]['text_model_score']} down to {top[-1]['text_model_score']}")
    print(f"random 20 drawn from the other {len(rest):,} postings: "
          f"{sum(p['ai_verdict'] == 'BUYER' for p in sample)} of them AI buyers")
    print(f"wrote {OUT.relative_to(ROOT)} ({len(ads)} ads) and {KEY.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
