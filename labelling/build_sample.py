"""Draw the labelling sample from the raw ads.

Deduplicates, drops the control sample, stratifies by search term, shuffles,
and writes three files:

  sample_unlabelled.csv   all sampled ads, no labels (the original)
  blind_holdout.csv       50 of them, for labelling from scratch with no suggestion
  sample_key.csv          hidden columns: ad id, search term, stratum weight

Reproducible: the random seed is fixed.
"""
import csv
import gzip
import json
import math
import pathlib
import random

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "labelling"
SEED = 20261004          # fixed so the exact same sample can be drawn again
TARGET = 300             # total ads to label
HOLDOUT = 50             # of those, labelled blind for an independent test set
MIN_PER_TERM = 2


def load_unique_signal_ads():
    """One record per ad id, control sample excluded, with the terms that matched it."""
    ads, terms = {}, {}
    for f in sorted(RAW.rglob("*.json.gz")):
        blob = json.load(gzip.open(f, "rt", encoding="utf-8"))
        if blob["query"] == "all_newest":
            continue
        for ad in blob.get("results", []):
            ads.setdefault(ad["id"], ad)
            terms.setdefault(ad["id"], set()).add(blob["query"])
    return ads, terms


def main():
    ads, terms = load_unique_signal_ads()
    print(f"unique signal ads: {len(ads):,}")

    # Stratify on the RAREST term that matched each ad, so small terms are not
    # swallowed by the big ones and every stratum is disjoint.
    term_size = {}
    for t_set in terms.values():
        for t in t_set:
            term_size[t] = term_size.get(t, 0) + 1
    strata = {}
    for ad_id, t_set in terms.items():
        primary = min(t_set, key=lambda t: (term_size[t], t))
        strata.setdefault(primary, []).append(ad_id)

    # Square-root allocation: a compromise between equal shares (which over-weights
    # tiny terms) and proportional shares (which lets the biggest term dominate).
    sizes = {t: len(v) for t, v in strata.items()}
    root_total = sum(math.sqrt(n) for n in sizes.values())
    # Clamp to the stratum size last: a term with 1 ad cannot give 2.
    alloc = {t: min(n, max(MIN_PER_TERM, round(TARGET * math.sqrt(n) / root_total)))
             for t, n in sizes.items()}
    # Trim or top up to land exactly on TARGET
    while sum(alloc.values()) != TARGET:
        diff = TARGET - sum(alloc.values())
        order = sorted(alloc, key=lambda t: -sizes[t])
        for t in order:
            if diff == 0:
                break
            if diff > 0 and alloc[t] < sizes[t]:
                alloc[t] += 1; diff -= 1
            elif diff < 0 and alloc[t] > MIN_PER_TERM:
                alloc[t] -= 1; diff += 1

    rng = random.Random(SEED)
    picked = []
    for term in sorted(strata):
        chosen = rng.sample(strata[term], alloc[term])
        weight = sizes[term] / alloc[term]      # how many real ads each sampled ad represents
        picked += [(ad_id, term, weight) for ad_id in chosen]
    rng.shuffle(picked)                          # mix terms so labelling stays fresh

    OUT.mkdir(exist_ok=True)
    rows, key_rows = [], []
    for i, (ad_id, term, weight) in enumerate(picked, start=1):
        ad = ads[ad_id]
        rows.append({
            "row_id": i,
            "title": ad.get("title", "").strip(),
            "company": ((ad.get("company") or {}).get("display_name") or "").strip(),
            "description": (ad.get("description") or "").strip(),
            "label": "",
            "note": "",
        })
        key_rows.append({
            "row_id": i, "ad_id": ad_id, "search_term": term,
            "stratum_weight": round(weight, 3),
            "created": ad.get("created", "")[:10],
            "category": ((ad.get("category") or {}).get("label") or ""),
            "set": "holdout" if i > TARGET - HOLDOUT else "review",
            "url": ad.get("redirect_url", ""),
        })

    def write(path, data, fields):
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(data)

    fields = ["row_id", "title", "company", "description", "label", "note"]
    write(OUT / "sample_unlabelled.csv", rows, fields)
    write(OUT / "blind_holdout.csv", [r for r in rows if r["row_id"] > TARGET - HOLDOUT], fields)
    write(OUT / "sample_key.csv", key_rows,
          ["row_id", "ad_id", "search_term", "stratum_weight", "created", "category", "set", "url"])

    print(f"strata: {len(strata)}  sampled: {len(picked)}  "
          f"(review {TARGET-HOLDOUT}, blind holdout {HOLDOUT})")
    print("\nallocation per search term:")
    for t in sorted(alloc, key=lambda x: -sizes[x]):
        print(f"   {t:24s} population {sizes[t]:5d}   sampled {alloc[t]:3d}   "
              f"weight {sizes[t]/alloc[t]:6.1f}")


if __name__ == "__main__":
    main()
