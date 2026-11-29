"""Daily collector for Buyer Radar.

Pulls newly posted Singapore job ads that mention business systems from the
Adzuna API and saves the raw responses untouched (ELT: extract and load now,
transform later). Adzuna only returns ads that are live today, so anything not
saved on the day is lost for good. See docs/BUILD_LOG.md, step 1.
"""
import csv
import datetime as dt
import gzip
import json
import os
import pathlib
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
RUN_LOG = ROOT / "data" / "runs.csv"

COUNTRY = "sg"
BASE_URL = f"https://api.adzuna.com/v1/api/jobs/{COUNTRY}/search/{{page}}"
MAX_DAYS_OLD = 2    # two-day window, so a late or missed run loses nothing; duplicates are removed later by ad id
PER_PAGE = 50       # Adzuna maximum per call
MAX_PAGES = 6       # safety cap per query, so one noisy term cannot eat the budget
CALL_BUDGET = 120   # hard stop per run (free tier: 250 per day)
MONTHLY_CAP = 2400  # stay under Adzuna's 2,500 per month, with room for ad-hoc analysis calls
PAUSE_SECONDS = 3   # between calls, keeps us under the 25 per minute limit

# One query per term, so every ad records which signal matched it.
# Terms were chosen after measuring the volume of 45 candidates on 4 Oct 2026
# (see research/term_volumes_2026-10-04.json).
# Rejected as too broad: "implementation" alone (8,328 in 30 days), "digitalization"
# (1,761 per 2 days, 36 calls a day), "system integration" (304), "Power BI" (233).
# Rejected as empty in Singapore: Epicor, Sage 300, Darwinbox.
QUERIES = {
    # Original set, collecting since 21 Sep 2026
    "erp": {"what": "ERP"},
    "sap": {"what": "SAP"},
    "crm": {"what": "CRM"},
    "salesforce": {"what": "Salesforce"},
    "dynamics_365": {"what_phrase": "Dynamics 365"},
    "netsuite": {"what": "NetSuite"},
    "odoo": {"what": "Odoo"},
    "hris": {"what": "HRIS"},
    "wms": {"what": "WMS"},
    "digital_transformation": {"what_phrase": "digital transformation"},
    "system_implementation": {"what_phrase": "system implementation"},

    # Added 4 Oct 2026. History for these begins on this date.
    # ERP, finance and HR platforms we were blind to
    "workday": {"what": "Workday"},
    "s4hana": {"what": "S/4HANA"},
    "successfactors": {"what": "SuccessFactors"},
    "oracle_fusion": {"what_phrase": "Oracle Fusion"},
    "oracle_erp": {"what_phrase": "Oracle ERP"},
    "ms_dynamics": {"what_phrase": "Microsoft Dynamics"},
    "business_central": {"what_phrase": "Business Central"},
    "payroll_system": {"what_phrase": "payroll system"},
    # E-invoicing: Singapore is phasing in a mandate, which forces system changes on a deadline.
    # Zero volume today, kept deliberately so the build-up is captured when it starts.
    "invoicenow": {"what": "InvoiceNow"},
    "e_invoicing": {"what_phrase": "e-invoicing"},
    "peppol": {"what": "Peppol"},
    # Service management, CRM and procurement
    "servicenow": {"what": "ServiceNow"},
    "hubspot": {"what": "HubSpot"},
    "ariba": {"what": "Ariba"},
    "coupa": {"what": "Coupa"},
    "procurement_system": {"what_phrase": "procurement system"},
    "warehouse_management": {"what_phrase": "warehouse management system"},
    # Data platform investment
    "data_platform": {"what_phrase": "data platform"},
    "data_warehouse": {"what_phrase": "data warehouse"},
    "snowflake": {"what": "Snowflake"},
    # Automation, a common first project for a small studio
    "power_platform": {"what_phrase": "Power Platform"},
    "power_automate": {"what_phrase": "Power Automate"},
    "rpa": {"what": "RPA"},
    # Change events
    "cloud_migration": {"what_phrase": "cloud migration"},
    "digitalisation": {"what": "digitalisation"},
    # Retail and commerce systems, the market a small studio can realistically sell to
    "pos_system": {"what_phrase": "point of sale"},
    "ecommerce_platform": {"what_phrase": "e-commerce platform"},
}
# Control sample: the newest ads with no keyword, used later as the denominator for market share.
CONTROL = {"all_newest": {}}
CONTROL_PAGES = 2

calls_made = 0


def credentials():
    """GitHub secrets in the cloud; the local .adzuna.env file when run on a laptop."""
    app_id, app_key = os.getenv("ADZUNA_APP_ID"), os.getenv("ADZUNA_APP_KEY")
    env_file = ROOT / ".adzuna.env"
    if not (app_id and app_key) and env_file.exists():
        values = dict(re.findall(r"^(ADZUNA_APP_\w+)=(.*)$", env_file.read_text(), re.M))
        app_id = values.get("ADZUNA_APP_ID", "").strip()
        app_key = values.get("ADZUNA_APP_KEY", "").strip()
    if not (app_id and app_key):
        sys.exit("Missing ADZUNA_APP_ID or ADZUNA_APP_KEY")
    return app_id, app_key


def fetch(page, params, creds):
    """One API call with retries. Errors never include the URL, because it contains the key."""
    global calls_made
    query = {
        "app_id": creds[0],
        "app_key": creds[1],
        "results_per_page": PER_PAGE,
        "max_days_old": MAX_DAYS_OLD,
        "sort_by": "date",
        "content-type": "application/json",
        **params,
    }
    url = BASE_URL.format(page=page) + "?" + urllib.parse.urlencode(query)
    for attempt in range(3):
        calls_made += 1
        try:
            with urllib.request.urlopen(url, timeout=60) as response:
                return json.load(response)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or attempt == 2:
                raise RuntimeError(f"HTTP {e.code}") from None
        except urllib.error.URLError as e:
            if attempt == 2:
                raise RuntimeError(f"network error: {e.reason}") from None
        finally:
            time.sleep(PAUSE_SECONDS)
        time.sleep(30 * (attempt + 1))


def collect(name, params, max_pages, creds, fetched_at):
    results, total, pages, error = [], None, 0, ""
    try:
        for page in range(1, max_pages + 1):
            if calls_made >= CALL_BUDGET:
                error = "call budget reached"
                break
            data = fetch(page, params, creds)
            pages += 1
            if total is None:
                total = data.get("count")
            batch = data.get("results", [])
            results.extend(batch)
            if len(batch) < PER_PAGE:
                break
    except RuntimeError as e:
        error = str(e)
    return {
        "query": name,
        "params": params,
        "country": COUNTRY,
        "max_days_old": MAX_DAYS_OLD,
        "fetched_at": fetched_at,
        "total_count": total,
        "pages": pages,
        "error": error,
        "results": results,
    }


def calls_used_this_month(today):
    """Read our own run log to see how much of the monthly allowance is already spent."""
    if not RUN_LOG.exists():
        return 0
    prefix = today.strftime("%Y-%m")
    with RUN_LOG.open(encoding="utf-8") as f:
        return sum(int(row["pages"] or 0) for row in csv.DictReader(f)
                   if (row["run_date"] or "").startswith(prefix))


def main():
    global CALL_BUDGET
    creds = credentials()
    now = dt.datetime.now(dt.timezone.utc)

    used = calls_used_this_month(now)
    remaining = MONTHLY_CAP - used
    CALL_BUDGET = max(0, min(CALL_BUDGET, remaining))
    print(f"Monthly allowance: {used} of {MONTHLY_CAP} used, {remaining} left. "
          f"Budget for this run: {CALL_BUDGET}\n")
    if CALL_BUDGET == 0:
        sys.exit("Monthly API allowance exhausted, skipping this run")

    fetched_at = now.isoformat(timespec="seconds")
    day_dir = RAW_DIR / now.strftime("%Y/%m/%d")
    day_dir.mkdir(parents=True, exist_ok=True)

    jobs = [(n, p, MAX_PAGES) for n, p in QUERIES.items()] + [(n, p, CONTROL_PAGES) for n, p in CONTROL.items()]

    # Gap filler. A second run later in the day costs nothing when the morning run
    # worked, and collects the day when it did not. Set FORCE_COLLECT=1 to override.
    if not os.getenv("FORCE_COLLECT"):
        done = {f.name for f in day_dir.glob("*.json.gz")}
        missing = [n for n, _, _ in jobs if f"{n}.json.gz" not in done]
        if not missing:
            print(f"Today's data is already complete ({len(done)} files). Nothing to do.")
            return
        if done:
            print(f"Resuming an incomplete day: {len(missing)} of {len(jobs)} terms still missing.\n")
            jobs = [j for j in jobs if j[0] in missing]
    log_rows, failures = [], 0
    for name, params, max_pages in jobs:
        out = collect(name, params, max_pages, creds, fetched_at)
        # Raw and untouched, gzipped: compact JSON of a year of ads would bloat the repository.
        with gzip.open(day_dir / f"{name}.json.gz", "wt", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False)
        failures += bool(out["error"]) and not out["results"]
        log_rows.append([now.date().isoformat(), fetched_at, name, out["pages"],
                         len(out["results"]), out["total_count"], out["error"]])
        print(f"{name:24s} pages={out['pages']:2d}  ads={len(out['results']):4d}  "
              f"matching={out['total_count']}  {out['error']}")

    new_file = not RUN_LOG.exists()
    with RUN_LOG.open("a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if new_file:
            writer.writerow(["run_date", "fetched_at", "query", "pages", "ads_saved", "total_matching", "error"])
        writer.writerows(log_rows)

    print(f"\nAPI calls this run: {calls_made}")
    if failures == len(jobs):
        sys.exit("Every query failed, nothing collected")


if __name__ == "__main__":
    main()
