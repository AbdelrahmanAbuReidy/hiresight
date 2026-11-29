"""Assemble the public website: the site, the data files Power BI refreshes from, and a
small status file for the "updated" line. Writes build/site/, which is then deployed to
Cloudflare Pages:

    python pipeline/publish_site.py
    npx wrangler@3 pages deploy build/site --project-name hiresight --branch main

Public since Adzuna's written permission (docs/ADZUNA_PERMISSION.md). Only the tables the
report reads are published; signal_funnel (the wide funnel) stays private.
"""

import json
import shutil
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
PRODUCT = ROOT / "data" / "product"
OUT = ROOT / "build" / "site"

PUBLISHED = ["postings", "companies", "posting_systems", "market_weekly",
             "funnel_steps", "reliability", "status"]


def main():
    missing = [t for t in PUBLISHED if not (PRODUCT / f"{t}.parquet").exists()]
    if missing:
        raise SystemExit(f"Missing from data/product: {missing}. Run pipeline/export_product.py first")

    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(SITE, OUT)

    data = OUT / "data"
    data.mkdir()
    for table in PUBLISHED:
        shutil.copyfile(PRODUCT / f"{table}.parquet", data / f"{table}.parquet")

    # Every published posting must carry the credit Adzuna requires (also a dbt test)
    uncredited = duckdb.sql(
        f"select count(*) from '{data / 'postings.parquet'}' "
        "where source_credit <> 'Powered by Adzuna' or ad_url is null").fetchone()[0]
    if uncredited:
        raise SystemExit(f"{uncredited} postings lack the Adzuna credit or link: not publishing")

    through, built = duckdb.sql(
        f"select data_through, built_at_sgt from '{data / 'status.parquet'}'").fetchone()
    status = {"data_through": f"{through.day} {through:%b %Y}",
              "updated": f"{built} Singapore time"}
    (data / "status.json").write_text(json.dumps(status), encoding="utf-8")

    files = sorted(p.relative_to(OUT).as_posix() for p in OUT.rglob("*") if p.is_file())
    size = sum((OUT / f).stat().st_size for f in files)
    print(f"build/site: {len(files)} files, {size / 1024:.0f} KB; {status['data_through']}, "
          f"updated {status['updated']}")


if __name__ == "__main__":
    main()
