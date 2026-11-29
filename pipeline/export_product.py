"""Export the data product and write the run report.

Runs after `dbt build` has passed. Two jobs:
  1. copy the product tables from the warehouse to Parquet files in data/product/,
     the only data that ever leaves the pipeline (git-ignored; not public until Adzuna
     confirms the public use in writing)
  2. write a short report: test results, product sizes and the cleaning log, to the
     GitHub Actions run summary page when running there, otherwise to the screen

Usage:
  python pipeline/export_product.py               # export + report
  python pipeline/export_product.py --write-docs  # also rewrite docs/CLEANING_LOG.md
"""

import collections
import datetime as dt
import json
import os
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
WAREHOUSE = ROOT / "transform" / "warehouse.duckdb"
# dbt overwrites run_results.json on every build; the workflow builds in two parts (before and
# after the buyer predictions) and keeps the first part's results under a second name
RUN_RESULTS = [ROOT / "transform" / "target" / "run_results_before_predictions.json",
               ROOT / "transform" / "target" / "run_results.json"]
OUT_DIR = ROOT / "data" / "product"
PRODUCT_TABLES = ["product_postings", "product_companies", "product_market_weekly",
                  "product_signal_funnel", "product_reliability", "product_posting_systems",
                  "product_status", "product_funnel_steps"]


def flat_select(con, table):
    """Select every column, with list columns written as text ("CRM, ERP"): dashboard tools
    read plain columns reliably, and the bridge table carries the families for filtering."""
    columns = con.sql(f"describe {table}").fetchall()
    lists = [name for name, kind, *_ in columns if kind.endswith("[]")]
    if not lists:
        return f"select * from {table}"
    replaced = ", ".join(f"array_to_string({name}, ', ') as {name}" for name in lists)
    return f"select * replace ({replaced}) from {table}"


def markdown_table(con, sql):
    """Run a query and return its result as a Markdown table."""
    result = con.sql(sql)
    rows = result.fetchall()
    header = "| " + " | ".join(result.columns) + " |"
    rule = "|" + "---|" * len(result.columns)
    body = ["| " + " | ".join(f"{v:,}" if isinstance(v, int) else str(v) for v in row) + " |"
            for row in rows]
    return "\n".join([header, rule, *body])


def test_summary():
    """Count dbt results by status across this run's builds."""
    results = [r for path in RUN_RESULTS if path.exists()
               for r in json.loads(path.read_text(encoding="utf-8"))["results"]]
    if not results:
        return "No dbt results found."
    counts = collections.Counter(r["status"] for r in results)
    problems = [f"- {r['unique_id'].split('.')[-1]}: {r['status']}, {r.get('message')}"
                for r in results if r["status"] not in ("pass", "success")]
    line = f"{counts.pop('pass', 0)} tests passed, {counts.pop('success', 0)} models and seeds built"
    line += "".join(f", {n} {status}" for status, n in sorted(counts.items()))
    return line + ("\n\n" + "\n".join(problems) if problems else "")


def main():
    write_docs = "--write-docs" in sys.argv
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(WAREHOUSE), read_only=True)

    sizes = []
    for table in PRODUCT_TABLES:
        path = OUT_DIR / f"{table.removeprefix('product_')}.parquet"
        con.sql(f"copy ({flat_select(con, table)}) to '{path.as_posix()}' (format parquet, compression zstd)")
        rows = con.sql(f"select count(*) from {table}").fetchone()[0]
        sizes.append(f"| {path.name} | {rows:,} | {path.stat().st_size / 1024:,.0f} KB |")

    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    ads = con.sql("select count(*), max(posted_date_key) from fact_job_ad").fetchone()
    cleaning_log = markdown_table(
        con, "select step, cleaning_step, rows_affected from silver_cleaning_log order by step")
    verdicts = markdown_table(con, """
        select ai_verdict as verdict, count(*) as postings,
               count(*) filter (where last_posted_on >= current_date - 7) as posted_last_7_days
        from product_postings group by 1
        order by array_position(['BUYER', 'UNSURE', 'NOT_BUYER', 'PENDING'], ai_verdict)""")

    report = "\n".join([
        f"# Buyer Radar pipeline run, {now}",
        "",
        f"**{ads[0]:,} unique ads**, newest posted {ads[1]}.",
        "",
        "## Tests",
        test_summary(),
        "",
        "## Data product (private until Adzuna confirms public use)",
        "| File | Rows | Size |",
        "|---|---|---|",
        *sizes,
        "",
        "## Buyer verdicts (AI set-up A; PENDING until the AI reaches a posting)",
        verdicts,
        "",
        "## Cleaning log",
        cleaning_log,
        "",
    ])

    summary_file = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_file:
        with open(summary_file, "a", encoding="utf-8") as f:
            f.write(report)
    print(report)

    if write_docs:
        doc = "\n".join([
            "# Cleaning log",
            "",
            "Every cleaning step and the rows it affected, generated from the `silver_cleaning_log`",
            "model by `pipeline/export_product.py --write-docs`. The reasoning behind each step is in",
            "`CLEANING_QUESTIONS.md`.",
            "",
            f"Generated {now}, from {ads[0]:,} unique ads (newest posted {ads[1]}).",
            "",
            cleaning_log,
            "",
        ])
        (ROOT / "docs" / "CLEANING_LOG.md").write_text(doc, encoding="utf-8", newline="\n")
        print("Wrote docs/CLEANING_LOG.md")


if __name__ == "__main__":
    main()
