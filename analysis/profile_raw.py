"""Profile the raw collected ads: volume, duplication, field completeness, company names.

CRISP-DM Data Understanding, the "verify data quality" task. Reads only the raw
layer, changes nothing, and writes a markdown report to docs/DATA_PROFILE.md.
"""
import collections
import datetime as dt
import gzip
import json
import pathlib
import re
import statistics

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
REPORT = ROOT / "docs" / "DATA_PROFILE.md"

SUFFIXES = r"(pte\.?\s*ltd\.?|private\s+limited|p\.?t\.?e\.?|ltd\.?|limited|llp|inc\.?|corp\.?|co\.?|group|sg|singapore|asia|pacific)"


def normalise(name):
    """Crude company-name normalisation, to estimate how many names are the same company."""
    s = (name or "").lower()
    s = re.sub(r"[^a-z0-9\s]", " ", s)
    for _ in range(3):
        s = re.sub(rf"\b{SUFFIXES}\b", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def load():
    """Yield (day, query, ad) for every ad in the raw layer."""
    for f in sorted(RAW.rglob("*.json.gz")):
        blob = json.load(gzip.open(f, "rt", encoding="utf-8"))
        day = "-".join(f.parts[-4:-1])
        for ad in blob.get("results", []):
            yield day, blob["query"], ad


def main():
    rows = 0
    ads = {}                                   # id -> ad (first seen)
    days_seen = collections.defaultdict(set)   # id -> days it appeared
    terms_per_ad = collections.defaultdict(set)
    per_day = collections.defaultdict(set)
    control_ids = set()

    for day, query, ad in load():
        rows += 1
        ads.setdefault(ad["id"], ad)
        days_seen[ad["id"]].add(day)
        per_day[day].add(ad["id"])
        if query == "all_newest":
            control_ids.add(ad["id"])
        else:
            terms_per_ad[ad["id"]].add(query)

    signal_ids = set(terms_per_ad)
    out = []
    w = out.append

    w("# Raw Data Profile\n")
    w(f"Generated {dt.date.today().isoformat()} from the raw layer. "
      f"Nothing was modified. Regenerate with `python analysis/profile_raw.py`.\n")

    # 1. Volume and duplication
    w("## 1. Volume and duplication\n")
    dup_rate = 1 - len(ads) / rows if rows else 0
    w(f"| Measure | Value |")
    w(f"|---|---|")
    w(f"| Rows collected | {rows:,} |")
    w(f"| Unique ads | {len(ads):,} |")
    w(f"| Duplicate rate | {dup_rate:.0%} |")
    w(f"| Signal ads (matched a search term) | {len(signal_ids):,} |")
    w(f"| Control-sample ads | {len(control_ids):,} |")
    w(f"| Ads in both signal and control | {len(signal_ids & control_ids):,} |")
    w(f"| Days collected | {len(per_day)} ({min(per_day)} to {max(per_day)}) |")
    w("")
    reappear = collections.Counter(len(d) for d in days_seen.values())
    w("How many days each ad was seen (an ad stays live for a while, and our window overlaps):\n")
    w("| Days seen | Ads |")
    w("|---|---|")
    for k in sorted(reappear):
        w(f"| {k} | {reappear[k]:,} |")
    w("")

    # 2. Field completeness
    w("## 2. Field completeness\n")
    def present(ad, path):
        cur = ad
        for p in path.split("."):
            cur = (cur or {}).get(p) if isinstance(cur, dict) else None
        return cur not in (None, "", [], {})
    fields = ["title", "description", "company.display_name", "created", "category.label",
              "location.display_name", "contract_type", "contract_time", "salary_min", "redirect_url"]
    w("| Field | Present | Missing |")
    w("|---|---|---|")
    for f in fields:
        n = sum(present(a, f) for a in ads.values())
        w(f"| `{f}` | {n/len(ads):.0%} | {len(ads)-n:,} |")
    w("")
    lens = sorted(len(a.get("description") or "") for a in ads.values())
    w(f"Description length: shortest {lens[0]}, median {lens[len(lens)//2]}, "
      f"longest {lens[-1]} characters. "
      f"{sum(1 for x in lens if x >= 495)/len(lens):.0%} are at the 500-character cap, meaning truncated.\n")

    # 3. Search terms
    w("## 3. Search terms\n")
    per_term = collections.Counter()
    for ad_id, terms in terms_per_ad.items():
        for t in terms:
            per_term[t] += 1
    multi = collections.Counter(len(t) for t in terms_per_ad.values())
    w("| Term | Unique ads |")
    w("|---|---|")
    for t, n in per_term.most_common():
        w(f"| {t} | {n:,} |")
    w("")
    w(f"Ads matching more than one term: {sum(v for k, v in multi.items() if k > 1):,} "
      f"({sum(v for k, v in multi.items() if k > 1)/len(terms_per_ad):.0%}). "
      f"They must be counted once, not once per term.\n")

    # 4. Companies
    w("## 4. Companies\n")
    raw_names = collections.Counter()
    norm_map = collections.defaultdict(set)
    for ad_id in signal_ids:
        name = ((ads[ad_id].get("company") or {}).get("display_name") or "").strip()
        raw_names[name] += 1
        norm_map[normalise(name)].add(name)
    variants = {k: v for k, v in norm_map.items() if len(v) > 1}
    w(f"| Measure | Value |")
    w(f"|---|---|")
    w(f"| Distinct company names as posted | {len(raw_names):,} |")
    w(f"| After crude normalisation | {len(norm_map):,} |")
    w(f"| Names that collapse into another | {len(raw_names)-len(norm_map):,} |")
    w(f"| Companies with 1 ad only | {sum(1 for v in raw_names.values() if v == 1):,} |")
    w("")
    w("Examples of one company appearing under several names:\n")
    for k, v in sorted(variants.items(), key=lambda x: -len(x[1]))[:8]:
        w(f"- {' | '.join(sorted(v)[:4])}")
    w("")
    w("Most frequent posters in signal ads:\n")
    w("| Ads | Company |")
    w("|---|---|")
    for name, n in raw_names.most_common(15):
        w(f"| {n} | {name} |")
    w("")

    # 5. Market share
    w("## 5. How much of the market is a signal\n")
    both = len(signal_ids & control_ids)
    w(f"Of the {len(control_ids):,} randomly sampled ads (no keyword), {both:,} also matched a "
      f"search term: {both/len(control_ids):.1%}. That is a first estimate of how much of the "
      f"Singapore job market is system-related hiring.\n")

    REPORT.write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out))
    print(f"\nWritten to {REPORT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
