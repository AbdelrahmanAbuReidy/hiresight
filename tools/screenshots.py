"""Capture images of the project's major results, for the final report.

Each shot RUNS something real (a dbt command, a query on the warehouse, a call to GitHub's
API, or a web page) and renders the actual output as an image, with the command and a
caption. Nothing is typed in by hand, so every image can be regenerated and checked.

Images rendered from command output are labelled "Rendered from real output"; captures of
a web page are labelled "Screenshot". docs/screenshots/README.md indexes every image with
what it shows, the report section it belongs to, and how it was produced.

Needs: Microsoft Edge (headless, for rendering) and Pillow (for trimming).
Usage:  python tools/screenshots.py              # every shot
        python tools/screenshots.py 05 11        # only shots whose number starts with these
"""

import contextlib
import datetime as dt
import html
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from pathlib import Path

import duckdb
from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "screenshots"
WORK = ROOT / "transform" / "target" / "screenshots"           # temporary HTML, git-ignored
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
DBT = str(ROOT / ".venv" / "Scripts" / "dbt.exe")
DBT_ARGS = ["--project-dir", "transform", "--profiles-dir", "transform"]
ANSI = re.compile(r"\x1b\[[0-9;]*m")
BG = (13, 17, 23)                                               # page background, for trimming


# ---------------------------------------------------------------- what produces the text

def run_dbt(args, keep=None):
    """Run dbt and return its output, optionally keeping only matching lines."""
    out = subprocess.run([DBT, *args, *DBT_ARGS], cwd=ROOT, capture_output=True, text=True,
                         encoding="utf-8", errors="replace").stdout
    lines = [ANSI.sub("", l) for l in out.splitlines()]
    if keep:
        lines = [l for l in lines if re.search(keep, l)]
    return "\n".join(lines)


def run_sql(sql, max_rows=40, max_col_width=70):
    """Run a query on the warehouse and return DuckDB's table output."""
    con = duckdb.connect(str(ROOT / "transform" / "warehouse.duckdb"), read_only=True)
    buffer = io.StringIO()
    try:
        with contextlib.redirect_stdout(buffer):
            con.sql(sql).show(max_width=260, max_rows=max_rows, max_col_width=max_col_width)
    finally:
        con.close()                       # release the file, or a later dbt build cannot write
    return buffer.getvalue().rstrip()


def github(path):
    """GET from the GitHub API with the token in .mcp.json (never printed)."""
    token = json.load(open(ROOT / ".mcp.json"))["mcpServers"]["github"]["env"]["GITHUB_PERSONAL_ACCESS_TOKEN"]
    request = urllib.request.Request(f"https://api.github.com/repos/AbdelrahmanAbuReidy/buyer-radar{path}",
                                     headers={"Authorization": f"Bearer {token}"})
    if path.endswith(("/logs", "/zip")):
        # GitHub answers with a redirect to a storage server, which rejects GitHub's token:
        # read the redirect address and follow it without the token.
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *args):
                return None
        try:
            urllib.request.build_opener(NoRedirect).open(request, timeout=60)
        except urllib.error.HTTPError as redirect:
            with urllib.request.urlopen(redirect.headers["Location"], timeout=60) as response:
                return response.read()
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def collector_history():
    runs = github("/actions/runs?per_page=30")["workflow_runs"]
    rows = [f"{r['created_at'][:16].replace('T', ' ')}  {r['event']:18s} {r['status']:10s} {r['conclusion']}"
            for r in runs]
    ok = sum(r["conclusion"] == "success" for r in runs)
    every = []                                     # the whole record, page by page
    for page in range(1, 20):
        batch = github(f"/actions/runs?per_page=100&page={page}")["workflow_runs"]
        every += batch
        if len(batch) < 100:
            break
    scheduled = [r for r in every if r["event"] == "schedule" and r["status"] == "completed"]
    failed = [r["created_at"][:10] for r in every if r["conclusion"] == "failure"]
    return "started (UTC)     trigger            status     result\n" + "\n".join(rows) + \
           f"\n\n{ok} of the {len(runs)} most recent runs succeeded" + \
           f"\nsince {min(r['created_at'][:10] for r in every)}: " \
           f"{sum(r['conclusion'] == 'success' for r in scheduled)} of {len(scheduled)} scheduled runs succeeded" + \
           (f"; failed: {', '.join(failed)}" if failed else "")


def ci_run(run_id):
    """Step timings of the transform job, and dbt's verdict from its log."""
    jobs = github(f"/actions/runs/{run_id}/jobs")["jobs"]
    parse = lambda s: dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    lines = []
    for job in jobs:
        seconds = (parse(job["completed_at"]) - parse(job["started_at"])).seconds
        lines.append(f"job {job['name']}: {job['conclusion']} in {seconds // 60} min {seconds % 60} s")
        for step in job["steps"]:
            if step.get("completed_at") and not step["name"].startswith(("Post ", "Set up", "Complete")):
                s = (parse(step["completed_at"]) - parse(step["started_at"])).seconds
                lines.append(f"   {step['name'][:70]:70s} {step['conclusion']:8s} {s:4d} s")
        if job["name"] == "transform":
            log = github(f"/actions/jobs/{job['id']}/logs").decode("utf-8", "replace")
            verdict = [ANSI.sub("", l.split(" ", 1)[1]) for l in log.splitlines()
                       if "Done. PASS" in l or "Finished running" in l]
            lines += ["", "dbt on GitHub's machine:", *("   " + v.strip() for v in verdict)]
    return "\n".join(lines)


def latest_good_run():
    """The most recent successful run of the workflow."""
    return github("/actions/runs?status=success&per_page=1")["workflow_runs"][0]["id"]


def markdown_to_text(lines):
    """Markdown report lines as plain text: headings bare, tables in aligned columns."""
    out, table = [], []

    def flush():
        if table:
            widths = [max(len(row[i]) for row in table) for i in range(len(table[0]))]
            out.extend("   " + "  ".join(c.ljust(w) if i == 0 else c.rjust(w)
                                        for i, (c, w) in enumerate(zip(row, widths))) for row in table)
            table.clear()
    for line in lines:
        if line.startswith("|---"):
            continue
        if line.startswith("|"):
            table.append([c.strip() for c in line.strip("|").split("|")])
            continue
        flush()
        out.append(line.replace("**", "").lstrip("# "))
    flush()
    return "\n".join(out).strip()


def ci_report(run_id):
    """The run report GitHub shows on the run's Summary page, read from the job log, where
    pipeline/export_product.py also prints it (the Summary page itself has no API)."""
    job = next(j for j in github(f"/actions/runs/{run_id}/jobs")["jobs"] if j["name"] == "transform")
    log = [ANSI.sub("", l.split(" ", 1)[1]) if " " in l else ""
           for l in github(f"/actions/jobs/{job['id']}/logs").decode("utf-8", "replace").splitlines()]
    start = next(i for i, l in enumerate(log) if l.startswith("# Buyer Radar pipeline run"))
    end = next(i for i, l in enumerate(log) if i > start and l.startswith("## Cleaning log"))
    return markdown_to_text(log[start:end]) + "\n\n(the full report continues with the 21-step cleaning log)"


def ci_artifact(run_id):
    """The data product GitHub kept with the run: the artifact's details and the files inside."""
    import zipfile
    artifact = github(f"/actions/runs/{run_id}/artifacts")["artifacts"][0]
    archive = zipfile.ZipFile(io.BytesIO(github(f"/actions/artifacts/{artifact['id']}/zip")))
    lines = [f"artifact '{artifact['name']}', private to the repository",
             f"   kept with run {run_id}, created {artifact['created_at'][:16].replace('T', ' ')} UTC, "
             f"expires {artifact['expires_at'][:10]}",
             f"   {artifact['size_in_bytes'] / 1024:,.0f} KB compressed, containing:"]
    lines += [f"      {f.filename:28s}{f.file_size / 1024:>8,.0f} KB" for f in archive.infolist()]
    return "\n".join(lines)


def product_report():
    """Run the export and keep the top of its report, without Markdown symbols."""
    out = subprocess.run([str(ROOT / ".venv/Scripts/python.exe"), "pipeline/export_product.py"],
                         cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                         env={**os.environ, "PYTHONIOENCODING": "utf-8"}).stdout
    lines = []
    for line in out.split("## Cleaning log")[0].splitlines():
        if line.startswith("|---"):
            continue
        line = line.replace("**", "").lstrip("# ")
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            line = f"   {cells[0]:24s}{cells[1]:>10s}{cells[2]:>12s}"
        lines.append(line)
    return "\n".join(lines).strip()


def text_model_report():
    """Run the rung 2 text model (nested cross-validation on training labels) and keep its report."""
    out = subprocess.run([str(ROOT / ".venv/Scripts/python.exe"), "analysis/text_model.py"],
                         cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                         env={**os.environ, "PYTHONIOENCODING": "utf-8"}).stdout
    return out.strip()


def final_report():
    """Run the one final comparison on the sealed test set (reads the cache and saved model, no API calls)."""
    out = subprocess.run([str(ROOT / ".venv/Scripts/python.exe"), "analysis/final_comparison.py"],
                         cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                         env={**os.environ, "PYTHONIOENCODING": "utf-8"}).stdout
    short = {"Rung 0": "0  Keywords", "Rung 1": "1  Registry rules", "Rung 2: own": "2  Text model, rung 1's count",
             "Rung 2 at": "2  Text model, rung 3's count *", "Rung 3": "3  AI model, set-up A"}
    rows = [out.splitlines()[0], "",
            f"{'Rung':32s} {'Flagged':>7s} {'Caught':>9s} {'Precision (95% range)':>22s} {'Recall':>7s} {'F1':>5s}  Against keywords"]
    for line in out.splitlines():
        if line.startswith("| Rung"):
            c = [x.strip() for x in line.strip("|").split("|")]
            name = next(v for k, v in short.items() if c[0].startswith(k))
            rows.append(f"{name:32s} {c[1]:>7s} {c[2]:>9s} {c[3]:>22s} {c[5]:>7s} {c[6]:>5s}  {c[7]}")
        elif line.startswith("| Average precision"):
            rows += ["", "Text model ranking: average precision " + line.strip("|").split("|")[1].strip()
                     + " (random ranking 0.056)"]
    rows.append("* supplementary row: same workload as the AI model")
    return "\n".join(rows)


def weekly_check_report():
    """Score E2 (reads the blind labels and the key, no API calls) and show its report."""
    subprocess.run([str(ROOT / ".venv/Scripts/python.exe"), "analysis/weekly_check.py"], cwd=ROOT,
                   capture_output=True, env={**os.environ, "PYTHONIOENCODING": "utf-8"}, check=True)
    lines = (ROOT / "docs" / "WEEKLY_CHECK.md").read_text(encoding="utf-8").replace("**", "").splitlines()
    summary = [l for l in lines if l.startswith("| Group") or l.startswith("| Top 20 (") or l.startswith("| Random")]
    out = markdown_to_text([l.replace("Top 20 (AI buyers, one per company, by text model score)", "Top 20")
                            for l in summary]).splitlines()
    out += ["", next(l for l in lines if l.startswith("Target:")), "",
            f"   {'Rank':>4s}  {'Company':26s} {'Title':54s} {'Score':>5s}  Label"]
    start = lines.index("## The top 20, in rank order")
    for line in lines[start + 4:]:
        if not line.startswith("|"):
            break
        c = [x.strip().replace("\\", "") for x in line.strip("|").split(" | ")]
        out.append(f"   {c[0]:>4s}  {c[1][:26]:26s} {c[2][:54]:54s} {c[3]:>5s}  {c[4]}")
    return "\n".join(out)


def llm_report():
    """Score every cached AI set-up on the training labels (reads the cache, no API calls)."""
    out = subprocess.run([str(ROOT / ".venv/Scripts/python.exe"), "analysis/llm_classifier.py", "--score"],
                         cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                         env={**os.environ, "PYTHONIOENCODING": "utf-8"}).stdout
    lines = [l for l in out.strip().splitlines() if not l.startswith("|---")]
    rows = []
    for line in lines:
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            rows.append(f"{cells[0][:38]:38s} {cells[2]:>7s} {cells[3]:>13s} {cells[4].split(' (')[0]:>9s} "
                        f"{cells[5]:>7s} {cells[6]:>5s} {cells[9]:>7s}")
        else:
            rows.append(line)
    return "\n".join(rows)


def evaluation_report():
    """Run the model evaluation on the training labels and keep its summary and table."""
    out = subprocess.run([str(ROOT / ".venv/Scripts/python.exe"), "analysis/evaluate_models.py"],
                         cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                         env={**os.environ, "PYTHONIOENCODING": "utf-8"}).stdout
    return out.strip()


# ---------------------------------------------------------------- the shot list

SHOTS = [
    dict(num="01", name="collector_runs", section="Data collection",
         title="The collector runs itself on GitHub Actions",
         command="GitHub API: the 30 most recent workflow runs",
         caption="The latest 30 runs, and the record since collection began. The one failure (6 Oct) was a runner shutdown; the next run recovered its ads.",
         text=collector_history),
    dict(num="02", name="dbt_debug", section="Data Preparation, step 1",
         title="dbt and DuckDB set up and connected",
         command="dbt debug",
         caption="All configuration and connection checks pass.",
         text=lambda: run_dbt(["debug"], keep=r"dbt version|adapter|OK|checks passed")),
    dict(num="03", name="bronze_tests", section="Data Preparation, step 2",
         title="Bronze layer: raw files exposed to SQL, with source checks",
         command="dbt build --select path:models/bronze, plus the checks on the raw data",
         caption="The raw files load as two views, and the checks for API errors, missing days, volume and the control query all pass.",
         text=lambda: run_dbt(["build", "--select", "path:models/bronze", "assert_no_api_errors",
                               "assert_no_collection_gaps", "assert_no_uncovered_days",
                               "assert_daily_volume_normal", "assert_control_query_returns_ads",
                               "--exclude", "path:models/bronze/bronze_acra_entities.sql",
                               "path:models/bronze/bronze_gebiz_awards.sql"],
                              keep=r"(OK created|PASS|WARN|ERROR|Done\.)")),
    dict(num="04", name="cleaning_log", section="Data Preparation, steps 3 to 6",
         title="The cleaning log: every step and the rows it affected",
         command="select * from silver_cleaning_log",
         caption="Recalculated on every build, so the numbers in the report cannot drift from the data.",
         text=lambda: run_sql("select step, cleaning_step, rows_affected from silver_cleaning_log order by step")),
    dict(num="05", name="reposts", section="Data Preparation, step 4",
         title="Reposts: one job posted ten times under new ids",
         command="Standard Chartered 'Senior Engineer' ads, grouped into postings",
         caption="Identical descriptions (similarity 1.0) days apart: one posting, not ten jobs. Counting ads would overstate demand.",
         text=lambda: run_sql("""
            select ad_id, posted_date_key as posted, posting_id, is_repost
            from fact_job_ad
            where company_key = 'standardchartered' and title like 'Senior Engineer%'
            order by posted_date_key, ad_id""")),
    dict(num="06", name="entity_resolution", section="Data Preparation, step 5",
         title="Entity resolution: many spellings, one company",
         command="Companies with the most spellings, after resolution",
         caption="4,085 spellings resolved to about 3,250 companies, a 20% collapse, without fuzzy merging.",
         text=lambda: run_sql("""
            select company_name, spelling_count, ads, spellings[1:3] as some_spellings
            from int_companies where not is_anonymous
            order by spelling_count desc, ads desc limit 12""", max_col_width=62)),
    dict(num="07", name="registry_match", section="Data Preparation, step 6",
         title="Matching companies to Singapore's company register (ACRA)",
         command="Share of ads by match confidence",
         caption="Every match records how it was made. High and medium confidence cover about 63% of ads; low-confidence matches contribute no industry.",
         text=lambda: run_sql("""
            select coalesce(registry_match_confidence, 'unmatched') as confidence,
                   count(*) as companies, sum(ads) as ads,
                   round(100.0 * sum(ads) / sum(sum(ads)) over (), 1) as pct_of_ads
            from int_company_profile where not is_employer_hidden
            group by 1 order by companies desc""")),
    dict(num="08", name="registry_vs_labels", section="Data Preparation, step 6; Modelling M1",
         title="Official registers already identify most sellers",
         command="Abdelrahman's blind training labels against evidence from ACRA and GeBIZ",
         caption="Of 43 ads from companies ACRA registers as employment agencies, none is a buyer; government IT suppliers are almost never buyers.",
         text=lambda: run_sql("""
            select l.label as blind_label, count(*) as ads,
                   count(*) filter (where p.role_hint = 'Recruitment agency') as acra_employment_agency,
                   count(*) filter (where p.role_hint in ('IT vendor', 'Consultancy')) as acra_it_or_consultancy,
                   count(*) filter (where p.sells_it_to_government) as wins_gov_it_contracts
            from fact_label l
            join fact_job_ad f using (ad_id)
            join int_company_profile p on p.company_id = f.company_key
            where l.is_official and l.label_set = 'training'
            group by 1 order by ads desc""")),
    dict(num="09", name="reproduced_baseline", section="Data Preparation, step 7",
         title="September draft round: figures reproduced in SQL (history)",
         command="September draft labels: weighted shares, and Cohen's kappa computed in SQL",
         caption="The September round, an AI-assisted first draft later replaced, reproduced exactly in SQL: 12.6% and kappa 0.53 / 0.71.",
         text=lambda: run_sql("""
            select label, count(*) as ads,
                   round(100.0 * count(*) / sum(count(*)) over (), 1) as unweighted_pct,
                   round(100.0 * sum(sampling_weight) / sum(sum(sampling_weight)) over (), 1) as weighted_pct
            from fact_label where label_round = 'draft_sept' and label_set = 'review' group by 1 order by ads desc""")
            + "\n\n" + run_sql("select * from label_agreement where comparison <> 'retest, buyer or not' order by comparison desc")),
    dict(num="10", name="business_question", section="Data Preparation, step 8",
         title="The star schema answers a business question in one query",
         command="analyses/erp_demand_by_industry.sql",
         caption="Which industries in Singapore are hiring for ERP, in real postings, excluding sellers and hidden employers.",
         text=lambda: (run_dbt(["compile", "--select", "erp_demand_by_industry"]) and "") + run_sql(
             (ROOT / "transform/target/compiled/buyer_radar/analyses/erp_demand_by_industry.sql")
             .read_text(encoding="utf-8").replace("[1:5]", "[1:2]"), max_col_width=48)),
    dict(num="11a", name="lineage_job_ads", section="Data Preparation, step 8",
         title="Lineage: how a job ad reaches the star schema",
         url="+fact_job_ad", size=(1700, 950),
         caption="dbt's documentation site, filtered to everything that builds fact_job_ad (tests hidden)."),
    dict(num="11b", name="lineage_companies", section="Data Preparation, steps 5 and 6",
         title="Lineage: how companies are resolved and enriched",
         url="+dim_company", size=(1900, 1050),
         caption="Ads, the company register and government awards meet in dim_company (tests hidden)."),
    dict(num="11c", name="lineage_product", section="Data Preparation, steps 8 and 9",
         title="Lineage: from the star schema to the data product",
         url="fact_job_ad+ dim_company+ bridge_job_ad_term+", size=(1500, 850),
         caption="The gold tables feed the market mart, the business question and the three product tables; the custom checks guarding them are shown too."),
    dict(num="12", name="full_build", section="Data Preparation, step 9",
         title="The full build: every model and test, from raw files to product",
         command="dbt build",
         caption="Every model built and every data test passed, with no warnings.",
         text=lambda: run_dbt(["build"], keep=r"Finished running|Done\.|Completed")),
    dict(num="13", name="github_run", section="Data Preparation, step 9",
         title="The same pipeline running by itself on GitHub",
         command="GitHub API: jobs and steps of the first automated run (19 Oct 2026)",
         caption="Collect, install, download, build and test, export. GitHub's machine passed the same checks as the laptop.",
         text=lambda: ci_run(39199149582)),
    dict(num="14", name="data_product", section="Data Preparation, step 9",
         title="The data product: small, safe, and checked",
         command="python pipeline/export_product.py",
         caption="Three Parquet files, about 400 KB, with no descriptions, salary or contact details, enforced by a test.",
         text=lambda: product_report()),
    dict(num="15", name="label_rounds", section="Modelling M1",
         title="An answer key to trust: blind labels against the September draft",
         command="Buyer share by labelling round, and Abdelrahman's retest after a month",
         caption="Blind labels find buyers in about 1 in 15 to 20 keyword ads, half the draft's rate; the same person agreed with himself on all 50 retested ads.",
         text=lambda: run_sql("""
            select label_round, label_set, labeller, label_kind, count(*) as ads,
                   count(*) filter (where is_buyer) as buyers,
                   round(100.0 * sum(sampling_weight) filter (where is_buyer) / sum(sampling_weight), 1) as weighted_buyer_pct
            from fact_label
            where labeller <> 'gold' and not (label_round = 'draft_sept' and label_set = 'holdout')
            group by all order by label_round desc, label_set""")
            + "\n\n" + run_sql("select comparison, ads, observed_agreement, cohens_kappa from label_agreement where comparison = 'retest, buyer or not'")),
    dict(num="16", name="rung1_results", section="Modelling M2",
         title="Simple rules remove sellers, but not the real problem",
         command="python analysis/evaluate_models.py   (training labels), and what rung 1 removed",
         caption="Registry rules remove 42% of ads and are 94% right, yet precision barely moves: most non-buyers are ordinary roles mentioning a system in passing.",
         text=lambda: evaluation_report() + chr(10) * 2 + run_sql("""
            select coalesce(p.rung1_reason, '(kept as lead)') as rung1_outcome, count(*) as ads,
                   count(*) filter (where l.is_buyer) as buyers
            from fact_label l join rule_predictions p using (ad_id)
            where l.is_official and l.label_set = 'training'
            group by 1 order by ads desc""")),
    dict(num="17", name="text_model", section="Modelling M3",
         title="Own text model: reading the role, cross-validated",
         command="python analysis/text_model.py   (nested cross-validation on the 300 training labels)",
         caption="Half of the model's top 20 leads are real buyers, against 1 in 13 for keywords; the words it learned match the labelling guide.",
         text=lambda: text_model_report()),
    dict(num="18", name="ai_model", section="Modelling M4",
         title="An AI model following the labelling guide, four set-ups",
         command="python analysis/llm_classifier.py --score   (300 training labels, Cloudflare Workers AI)",
         caption="Set-up A catches 22 of 23 buyers flagging only 36 ads, at 3.9 neurons an ad; chosen by the rule frozen before scoring.",
         text=lambda: llm_report()),
    dict(num="19", name="final_comparison", section="Modelling M5",
         title="The final exam: every rung scored once on the sealed test set",
         command="python analysis/final_comparison.py   (250 sealed test ads, Abdelrahman's blind labels)",
         caption="The AI model hands over 26 leads of which 10 are real buyers, against 1 in 18 for keywords; lower than on training, as expected.",
         text=lambda: final_report()),
    dict(num="20", name="buyer_leads", section="Modelling M6",
         title="The AI model at work: today's buyer leads in the data product",
         command="product_postings: verdicts so far, and the newest postings the AI calls buyers",
         caption="New postings get a verdict daily inside the free allowance, with the AI's reason; the registry column shows its known weakness, sellers it calls buyers.",
         text=lambda: run_sql("""
             select ai_verdict, count(*) as postings
             from product_postings group by 1
             order by array_position(['BUYER', 'UNSURE', 'NOT_BUYER', 'PENDING'], ai_verdict)""")
         + "\n\n" + run_sql("""
             select p.last_posted_on as posted, left(p.company_name, 30) as company,
                    left(p.title, 44) as title, p.ai_reason as why_a_buyer,
                    coalesce(c.seller_evidence, '') as registry_says
             from product_postings p
             join product_companies c using (company_key)
             where p.ai_verdict = 'BUYER'
             order by p.last_posted_on desc, p.text_model_score desc limit 10""", max_col_width=44)),
    # GitHub pages of the private repository need the owner's login, so these two are
    # rendered from GitHub's API for the latest successful run; shot 01 is the run list.
    dict(num="21", name="ci_daily_pipeline", section="Modelling M6",
         title="The daily pipeline on GitHub Actions, now with buyer predictions",
         command="GitHub API: jobs and steps of the latest successful run, and the data product it kept",
         caption="Collect, build and test, predict, save, test again, export: every step green, and the private data product kept with the run.",
         text=lambda: (lambda run: ci_run(run) + "\n\n" + ci_artifact(run))(latest_good_run())),
    dict(num="22", name="ci_run_report", section="Modelling M6",
         title="The run report on GitHub after every run",
         command="GitHub API: the report pipeline/export_product.py writes to the run's Summary page",
         caption="What the owner sees each morning: ads collected, tests passed, product sizes and buyer verdicts.",
         text=lambda: ci_report(latest_good_run())),
    dict(num="24", name="weekly_top_20", section="Evaluation E2",
         title="The weekly top 20, checked by hand, blind",
         command="python analysis/weekly_check.py   (week of 19 Oct 2026, 40 shuffled ads, Abdelrahman's blind labels)",
         caption="18 of the 20 leads a founder would get that week are real buyers, against 3 in a random 20; both misses are sellers.",
         text=lambda: weekly_check_report()),
    dict(num="25", name="findings_noise_and_systems", section="Evaluation E3",
         title="Findings F1 and F2: who makes the noise, and which systems have buyers",
         command="analyses/f1_keyword_noise.sql and analyses/f2_buyers_by_system.sql   (Singapore postings)",
         caption="39% of keyword postings come from sellers or hidden employers; ERP has the most AI-flagged buyers, CRM ads are mostly users.",
         text=lambda: (run_dbt(["compile", "--select", "path:analyses"]) and "") + "\n\n".join(
             run_sql((ROOT / f"transform/target/compiled/buyer_radar/analyses/{name}.sql").read_text(encoding="utf-8"))
             for name in ("f1_keyword_noise", "f2_buyers_by_system"))),
    # Kept, not regenerated: the test files and the public link were deleted after the test.
    dict(num="23", name="live_data_route", section="Deployment, step 2",
         title="The live data route: Cloudflare Pages to the public Power BI link",
         kept="Screenshot of the public Power BI link in headless Edge with no sign-in, 29 Oct 2026, "
              "two captures side by side; the test was then deleted"),
]


# ---------------------------------------------------------------- rendering

PAGE = """<!doctype html><html><head><meta charset="utf-8"><style>
body {{ margin: 0; background: rgb{bg}; font-family: 'Segoe UI', sans-serif; }}
.card {{ margin: 28px; border-radius: 10px; overflow: hidden; background: #161b22;
         box-shadow: 0 0 0 1px #30363d; display: inline-block; min-width: 860px; }}
.bar {{ background: #21262d; padding: 12px 18px; color: #e6edf3; font-size: 17px; font-weight: 600; }}
.dot {{ display: inline-block; width: 12px; height: 12px; border-radius: 6px; margin-right: 7px; }}
pre {{ margin: 0; padding: 14px 20px; font-family: 'Cascadia Mono', Consolas, monospace;
       font-size: 15px; line-height: 1.35; white-space: pre; }}
.cmd {{ color: #7ee787; border-bottom: 1px solid #30363d; }}
.out {{ color: #e6edf3; }}
.foot {{ padding: 10px 20px 14px; color: #8b949e; font-size: 14px; border-top: 1px solid #30363d; }}
.foot b {{ color: #c9d1d9; }}
</style></head><body><div class="card">
<div class="bar"><span class="dot" style="background:#ff5f56"></span><span class="dot" style="background:#ffbd2e"></span><span class="dot" style="background:#27c93f"></span>&nbsp; {title}</div>
<pre class="cmd">$ {command}</pre>
<pre class="out">{output}</pre>
<div class="foot"><b>{caption}</b><br>{label} · Buyer Radar · {when}</div>
</div></body></html>"""


def edge_capture(target, png, width, height, wait_ms=3000):
    # Its own profile folder: without one, a headless run can be handed to an Edge window
    # already open on the laptop and silently produce no image (seen after an Edge update).
    # A fresh folder each time: a profile left behind by an earlier run had the same effect.
    with tempfile.TemporaryDirectory(dir=WORK, ignore_cleanup_errors=True) as profile:
        subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                        f"--user-data-dir={profile}",
                        "--force-device-scale-factor=2", f"--window-size={width},{height}",
                        f"--virtual-time-budget={wait_ms}", f"--screenshot={png}", target],
                       capture_output=True, timeout=120)
        # The launcher can return before its headless child has written the image: wait for it
        for _ in range(60):
            if Path(png).exists():
                break
            time.sleep(0.5)
    if not Path(png).exists():
        raise RuntimeError(f"Edge produced no image for {target}")


def trim(png):
    """Crop away empty background around the card."""
    image = Image.open(png).convert("RGB")
    box = ImageChops.difference(image, Image.new("RGB", image.size, BG)).getbbox()
    if box:
        pad = 24
        image.crop((max(box[0] - pad, 0), max(box[1] - pad, 0),
                    min(box[2] + pad, image.width), min(box[3] + pad, image.height))).save(png)


def render_text(shot, when):
    output = shot["text"]()
    lines = output.splitlines() or [""]
    width = max(900, min(2600, int(max(len(l) for l in lines + [shot["command"]]) * 9.2) + 120))
    height = len(lines) * 21 + 260
    page = WORK / f"{shot['num']}.html"
    page.write_text(PAGE.format(bg=BG, title=html.escape(shot["title"]), command=html.escape(shot["command"]),
                                output=html.escape(output), caption=html.escape(shot["caption"]),
                                label="Rendered from real output", when=when), encoding="utf-8")
    png = OUT / f"{shot['num']}_{shot['name']}.png"
    edge_capture(page.as_uri(), str(png), width, height)
    trim(png)
    return png


def crop_graph(png):
    """Cut the empty space around a dbt lineage graph, keeping its filter bar as evidence."""
    image = Image.open(png).convert("RGB")
    w, h = image.size
    bar_top = int(h * 0.915)                              # the filter bar along the bottom
    area = image.crop((0, int(h * 0.09), w, bar_top))
    small = area.resize((area.width // 8, area.height // 8))
    blank = max(small.getcolors(small.width * small.height))[1]   # most common colour = background
    inside = area.crop((int(w * 0.02), 0, int(w * 0.98), area.height))   # ignore the white page edge
    box = ImageChops.difference(inside, Image.new("RGB", inside.size, blank)).convert("L").point(
        lambda v: 255 if v > 40 else 0).getbbox()
    if not box:
        return
    pad = 70
    graph = area.crop((0, max(box[1] - pad, 0), w, min(box[3] + pad, area.height)))
    title = image.crop((0, 0, w, int(h * 0.09)))
    bar_bottom = next((y for y in range(bar_top, h)        # the dark bar ends where the page turns white
                       if sum(image.getpixel((int(w * 0.03), y))) > 600), h)
    bar = image.crop((0, bar_top, w, bar_bottom))
    out = Image.new("RGB", (w, title.height + graph.height + bar.height), blank)
    out.paste(title, (0, 0))
    out.paste(graph, (0, title.height))
    out.paste(bar, (0, title.height + graph.height))
    out.save(png)


def render_lineage(shot, when):
    """Serve dbt's documentation site briefly and capture a filtered lineage graph."""
    server = subprocess.Popen([DBT, "docs", "serve", "--port", "8765", "--no-browser", *DBT_ARGS],
                              cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(7)
        png = OUT / f"{shot['num']}_{shot['name']}.png"
        select = urllib.parse.quote(shot["url"])
        edge_capture(f"http://localhost:8765/#!/overview?g_v=1&g_i={select}&g_e=resource_type:test",
                     str(png), *shot["size"], wait_ms=15000)
        crop_graph(png)
        return png
    finally:
        server.terminate()


def main():
    wanted = sys.argv[1:]
    OUT.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)
    when = dt.datetime.now().strftime("%d %b %Y, %H:%M")
    for shot in SHOTS:
        if shot.get("kept") or (wanted and not any(shot["num"].startswith(w) for w in wanted)):
            continue
        png = render_lineage(shot, when) if shot.get("url") else render_text(shot, when)
        print(f"{png.relative_to(ROOT)}  {Image.open(png).size}")

    index = ["# Screenshots for the report", "",
             "Generated by `tools/screenshots.py`, which runs each command or query for real and renders",
             "its output. Regenerate them all with `python tools/screenshots.py` before writing the report.",
             "Images marked *Rendered from real output* show actual command output in a terminal-style frame;",
             "*Screenshot* means a capture of a web page.", "",
             "| Image | Report section | Shows | Produced by |", "|---|---|---|---|"]
    for shot in SHOTS:
        how = (shot["kept"] if shot.get("kept")
               else f"Screenshot of dbt docs lineage graph, selection `{shot['url']}`" if shot.get("url")
               else f"`{shot['command']}`")
        index.append(f"| [{shot['num']}_{shot['name']}.png]({shot['num']}_{shot['name']}.png) | "
                     f"{shot['section']} | {shot['title']} | {how} |")
    index += ["", "GitHub's own pages for this private repository need the owner's login, so the run list (01),",
              "the run with its data product (13, 21) and the run report (22) are rendered from GitHub's API instead.", ""]
    (OUT / "README.md").write_text("\n".join(index), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
