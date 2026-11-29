# Build Log

A running record of every build step: what was done, why, what else was considered, and how to explain it. Raw material for the final report and for interviews.

---

## Step 0: Feasibility probe (21 Sep 2026)

**What:** Tested every candidate data source before committing to the project. Pulled a 500-ad sample from Adzuna Singapore (10 API calls) and labelled who posted the system-related ads.

**Why:** A project without reliable, legal data is not a project. Checking cost an afternoon. Discovering the problem after building would have cost weeks.

**Result:** Adzuna Singapore passed. Found that 54% of "buying signal" ads come from vendors, 14% from agencies, and only 16% from genuine buyers, which became the central problem of the project. Details: [DATA_SOURCE_FEASIBILITY.md](DATA_SOURCE_FEASIBILITY.md).

**Interview version:**
> "Before building anything I tested every data source I could find. Most failed on access or legality. The one that passed also showed me the real problem: only 16% of the ads that look like buying signals actually come from buyers."

---

## Step 1: Daily data collection (21 Sep 2026)

**What:** A Python collector ([collector/collect.py](../collector/collect.py)) that pulls newly posted Singapore job ads mentioning business systems from the Adzuna API, and saves the raw responses untouched, one gzipped JSON file per search term per day, under `data/raw/YYYY/MM/DD/`. A GitHub Actions workflow ([.github/workflows/collect.yml](../.github/workflows/collect.yml)) runs it every morning at 06:00 Singapore time and commits the new files back to the repository. Every run also appends a line per search term to `data/runs.csv`.

**Why this came first:** Adzuna only returns ads that are live today. There is no historical download. Every day without collection is data lost permanently, and the final validation step needs months of history. So collection had to start before cleaning, modelling or dashboards, and keep running in the background while the rest was built.

**Key decisions:**

| Decision | Why | Alternatives considered |
|---|---|---|
| **GitHub Actions** as the scheduler | Free, runs in the cloud while my laptop is off, every run is logged, and failures send an email | A scheduled task on my laptop (off at night); a cloud function (needs a paid cloud setup) |
| **Save raw responses untouched** (ELT, not ETL) | When cleaning rules improve, all history can be reprocessed. It is also an audit trail | Cleaning before saving, which would lose information permanently |
| **Two-day window** (`max_days_old=2`) on a daily run | If a run is late or fails, the next run still captures those ads. Duplicates are removed later by ad id | One-day window: half the volume, but one missed run loses a day for good |
| **One query per search term** | Every ad records which term matched it, so demand can be tracked per system type | One combined query: fewer calls, but the matching term is lost |
| **Control sample** of the 100 newest ads with no keyword | A denominator for later market-share analysis: signal ads against all ads | None |
| **Gzip** | About 234 KB a day, roughly 85 MB a year, comfortable for Git | Plain JSON: roughly 10 times larger |
| **Private repository** | Adzuna's terms do not allow republishing its raw ads | Public repo (not allowed); a separate cloud bucket (more setup) |
| **API key in GitHub encrypted secrets** | The key never appears in code, logs or commits | Committing a config file (unsafe) |

**Search terms and why:** ERP, SAP, CRM, Salesforce, Dynamics 365, NetSuite, Odoo, HRIS, WMS, "digital transformation", "system implementation". Covers the main system families a small studio builds or implements. The word "implementation" on its own was rejected: 8,328 matches in 30 days, mostly unrelated roles.

**Staying inside the free tier:**

| Limit | Free tier | This collector |
|---|---|---|
| Per minute | 25 | 3-second pause between calls, about 20 per minute |
| Per day | 250 | 22 calls on the first run, hard cap of 80 per run |
| Per month | 2,500 | about 660 |

**First run (21 Sep 2026, run locally as a test):** 22 API calls, 794 ads saved. Largest terms: digital transformation 184, SAP 141, CRM 133, ERP 86. The whole Singapore market posted 4,413 new ads in the two-day window.

**Deployed to the cloud (22 Sep 2026):**

- Created the private GitHub repository `buyer-radar` and pushed the collector, the schedule and the research notes.
- Stored the Adzuna ID and key as GitHub Actions secrets, encrypted with the repository's public key before upload, so the values never appear in code, logs or commits.
- Triggered the first cloud run manually rather than waiting for the schedule. Every step passed: 21 API calls, 662 ads, committed back to the repository automatically under my name.
- The daily run commits with GitHub's built-in workflow token, not a personal token, so it keeps running even if my personal access token expires.
- From now on it runs by itself every day at 06:00 Singapore time. A failed run sends an email notification.

| Run | Where | API calls | Ads saved | Whole-market ads in window |
|---|---|---|---|---|
| 21 Sep 2026 | Laptop (test) | 22 | 794 | 4,413 |
| 22 Sep 2026 | GitHub Actions | 21 | 662 | 3,774 |

**Interview version:**
> "The API only gives you ads that are live today, so there was no history to download. The first thing I built wasn't analysis, it was a collector: a GitHub Actions job that runs every morning at 6am Singapore time, pulls the new system-related ads and stores the raw responses untouched. It kept running while I built everything else, so by the time the model was ready I already had weeks of history. I kept the raw data untouched so that whenever my cleaning rules improved, I could reprocess everything from day one."

---

## Step 2: Widen the search terms (4 Oct 2026)

**Where things stood first:** after 14 days of unattended collection, 21 Sep to 4 Oct, the pipeline had captured **4,667 unique ads** across **1,613 companies**, with **13 of 13 scheduled runs successful and zero errors**. It was using only about 12% of the monthly API allowance.

The early finding also held at scale. The companies posting the most "buying signal" ads were Flintex Consulting, re-zoo-me, ABeam Consulting and Accenture: recruitment agencies and consultancies, not buyers.

**What:** Grew the search list from 11 terms to 38.

**Why now rather than later:** the API only returns ads that are live today, so a term's history starts the day it is added and the earlier period can never be recovered. Waiting a month would have meant a month of history for the original terms and none for the new ones, which would look like a sudden surge in the data that was really an artefact of how it was collected.

**How the terms were chosen:** measured first, not guessed. 45 candidates were tested with one API call each, counting how many Singapore ads each returned in a two-day window (`research/term_volumes_2026-10-04.json`).

| Rejected | Ads per 2 days | Reason |
|---|---|---|
| digitalization | 1,761 | 36 calls a day on its own, and too broad to be a system signal |
| system integration | 304 | Matches almost any engineering role |
| Power BI | 233 | Mostly a listed skill rather than evidence of a purchase |
| Epicor, Sage 300, Darwinbox | 0 | No presence in the Singapore market |

**Added (27 terms):** Workday, S/4HANA, SuccessFactors, Oracle Fusion, Oracle ERP, Microsoft Dynamics, Business Central, payroll system, InvoiceNow, e-invoicing, Peppol, ServiceNow, HubSpot, Ariba, Coupa, procurement system, warehouse management system, data platform, data warehouse, Snowflake, Power Platform, Power Automate, RPA, cloud migration, digitalisation, point of sale, e-commerce platform.

**InvoiceNow and Peppol were added deliberately despite returning almost nothing today.** Singapore is phasing in mandatory e-invoicing, which forces system changes on a deadline. If hiring builds up ahead of that deadline, the data will show it from the beginning rather than from the day somebody thought to look.

**A new safeguard:** the API allows 2,500 calls a month. The first run with the wider list used 73, because today was an unusually busy day for the whole market (9,190 new ads against a typical 2,600 to 4,400). Rather than cut useful terms because of one spike, the collector now reads its own run log at the start of each run, counts what the current month has already spent, and reduces its own budget so it cannot breach the monthly cap. Pages per term are also capped at 6, so one noisy term cannot consume the allowance.

**Interview version:**
> "After two weeks of collection I reviewed what I was capturing and realised I was blind to several major platforms. Before adding anything I measured 45 candidate search terms for volume, because three of them would have eaten my entire monthly API quota and four returned nothing at all in that market. I added 27, including two for Singapore's e-invoicing mandate, which returned nothing yet but will show the build-up when it starts. I also made the collector read its own run log and throttle itself so it can never breach the monthly limit."

---

## Step 3: Profile the raw data (4 Oct 2026)

**What:** Wrote [analysis/profile_raw.py](../analysis/profile_raw.py), which reads the raw layer without changing it and writes [docs/DATA_PROFILE.md](DATA_PROFILE.md). It measures volume, duplication, field completeness, search term overlap, company name variation and market share.

**Why:** 14 days of data had been collected and never inspected. In CRISP-DM this is the "verify data quality" task that closes Data Understanding. Doing it before labelling matters, because the profile decides what a fair sample looks like.

**Findings that change later steps:**

| Finding | Number | What it forces |
|---|---|---|
| Duplicate rate | 49% (10,400 rows, 5,332 unique ads) | Deduplicate by ad id before any count. Expected: the two-day overlap window causes it on purpose |
| Ads matching several search terms | 28% | Count an ad once, not once per term, or every figure is inflated |
| Descriptions truncated | 93% at the 500-character cap | The classifier works from the title plus a partial description. The labelling guide must say what to do when an ad cannot be judged |
| Company name variants | 1,817 names, 244 collapse on crude normalisation | Entity resolution is required. Text matching alone is not enough: OCBC (42 ads) and OCBC Bank (39) are the same company but do not match, and nor do Dyson and Dyson Institute, or GovTech Singapore and Government Technology Agency |
| Missing fields | salary 51% missing, contract type 84% missing | Nothing may depend on those fields |
| Single-ad companies | 1,028 of 1,817 | Most companies appear once, so repeat-signal scoring will only apply to a minority |
| System-related share of the market | 18.6% of randomly sampled ads | First market-level estimate, and a usable denominator |

**Interview version:**
> "Before I analysed anything I profiled the raw data. It showed a 49% duplicate rate, which was expected because my collection window overlaps deliberately, but it also showed that 28% of ads match more than one search term, so counting per term would have inflated every number. It showed company names arriving in many spellings, including cases that text matching cannot fix, which is why I joined to the official company register. And it showed salary missing on half the ads, so I knew not to build anything on it."

---

## Step 4: Labelled evaluation set (4 to 5 Oct 2026)

**What:** Sampled 300 ads from the 4,220 collected signal ads, wrote a labelling guide, and labelled every one as BUYER, VENDOR, AGENCY, NOT_SIGNAL or UNCLEAR.

**Sampling:** stratified by search term so rare terms were not lost, with square-root allocation between equal and proportional shares, a fixed random seed for reproducibility, and shuffling so similar ads did not arrive in blocks. Each sampled ad carries a weight equal to the number of real ads it represents. Files: `labelling/build_sample.py`, `labelling/sample_key.csv`.

**Why a fifth label was added:** reading the first ads showed that the biggest problem was not vendors or agencies, but ordinary companies whose ad mentions a keyword in passing: a marketing intern "supporting CRM activities", an accountant posting entries in SAP. Without NOT_SIGNAL these would have been counted as buyers.

**Result, the baseline the project exists to beat:**

| Label | Count of 250 | Unweighted | Weighted to all 3,571 |
|---|---|---|---|
| BUYER | 37 | 14.8% | **12.6%** |
| VENDOR | 53 | 21.2% | 18.6% |
| AGENCY | 53 | 21.2% | 20.9% |
| NOT_SIGNAL | 101 | 40.4% | 44.8% |
| UNCLEAR | 6 | 2.4% | 3.1% |

**Keyword matching therefore yields roughly one useful lead in eight.** The weighted figure is the honest one: the unweighted figure describes the reading pile, which deliberately under-represented the noisiest terms.

**A finding worth carrying forward:** buyer rate varies enormously by search term. Specific product names perform far better than broad phrases.

| Strong | Weak |
|---|---|
| e-invoicing 100% (of 2), data warehouse 67%, HubSpot 50%, SuccessFactors 40%, digitalisation 38% | CRM 4%, Salesforce 6%, digital transformation 7% |

Several of those rates come from two or three ads, so they are indicative only.

### Limitation: the labels are not independently verified

The design was that the assistant would label 250 for review, and 50 would be held back for Abdelrahman to label alone, giving an independent test set that no AI had touched.

What actually happened:

- The 250 were reviewed and accepted without changes.
- Of the 50 holdout ads, 5 were labelled by Abdelrahman and the remaining 45 by the assistant on request.
- On those 5, the two sources **agreed on 1 and disagreed on 4**.

Two consequences, both recorded rather than hidden:

1. **No independent test set exists yet.** A classifier evaluated against these labels is being measured against answers written largely by the same kind of system. Any score must be reported with that caveat, or an independent set must be labelled before the evaluation is claimed as a result.
2. **The disagreement rate is a warning about the guide, not only about the labelling.** Four disagreements out of five suggests the rules are either unclear or were applied differently. Three concerned the same two rules: a staffing firm wins over the content of the role, and an IT services firm delivering for clients is a vendor rather than a buyer. The guide needs worked examples for both before any further labelling.

Files: `labelling/labelling_guide.md`, `sample_labelled.csv`, `holdout_labelled.csv` (human and assistant labels kept in separate columns, never merged).

---

## Step 5: Independent labelling of the holdout (7 Oct 2026)

**What:** Abdelrahman labelled all 50 holdout ads himself, without seeing the assistant's labels, giving a genuinely independent set. The limitation recorded in step 4 is resolved. Agreement is measured in [analysis/holdout_agreement.py](../analysis/holdout_agreement.py), reported in [docs/LABEL_AGREEMENT.md](LABEL_AGREEMENT.md).

**Results:**

| Measure | Value |
|---|---|
| Raw agreement, five labels | 62% |
| Cohen's kappa, five labels | 0.53 (moderate) |
| Agreement where both committed to a label | 30 of 35, 86% |
| **Agreement on buyer vs not-buyer** | **92%, kappa 0.71 (substantial)** |

**Reading the result properly.** The headline 62% understates the position. Of 19 disagreements, 14 are cases where one labeller chose UNCLEAR and the other committed. Only 5 are genuine conflicts of category, and 4 of those are vendor against not-signal, a distinction that does not affect the project at all, because both are non-buyers. On the only decision the product makes, buyer or not, the two labellers agree 92% of the time.

**The finding hiding in the disagreement.** The human marked **15 of 50 ads (30%) as unreadable**; the assistant marked 1. Both saw exactly the same title, company and truncated description. Two readings are possible, and both matter:

1. The assistant was overconfident, committing where the evidence did not support it.
2. Roughly a third of ads genuinely cannot be judged from a 500-character truncated description.

Either way this is a measured ceiling on what any classifier can achieve from this input, and it turns the known 500-character limitation from a caveat into a number.

**The usable test set is 30 ads** where both labellers independently chose the same label and neither abstained. Small, but no single judgement decides any row in it.

**Rules needing a decision before the next labelling pass**, from the 5 genuine conflicts:

| Rows | Question |
|---|---|
| 266, 276, 279, 284 | For a technology company, does the label follow the company (vendor posted it) or the role (internal operations role)? |
| 272 | Is internal data engineering at a manufacturer a system signal, or in-house building, which the guide already calls NOT_SIGNAL? |

---

## Step 6: Settle the contested rules and build the gold standard (7 Oct 2026)

**Rule A2 adopted: for a technology company, judge the role, not the company.** The previous rule labelled every ad from a vendor as VENDOR, including executive assistants and internal HR roles, which carries no information. The replacement follows the principle already in the guide, that the label describes the ad rather than the company: client-facing delivery is VENDOR, a system for their own staff is BUYER, any other internal role is NOT_SIGNAL.

Five rows in the 250 were corrected under the new rule (18, 25, 50, 106, 186). **The baseline did not move:** BUYER stays at 14.8% unweighted and **12.6% weighted**, because the change only moved ads between two non-buyer categories.

**UNCLEAR stays uncapped.** 30% of ads being unreadable is reported as a measured limit of the source data, not reduced by forcing labellers to guess.

**Gold standard built.** `labelling/holdout_labelled.csv` now carries a `gold_label` column, settled as follows:

- Where both labellers agreed, their shared label.
- Where the human abstained and the assistant committed, the human's UNCLEAR stands.
- Where both committed and conflicted, adjudicated against the rules above: rows 266, 276, 279 and 284 by Rule A2, and row 272 to NOT_SIGNAL, where the human's label matched the guide and the assistant's did not.

| Gold label | Count |
|---|---|
| UNCLEAR | 15 |
| VENDOR | 12 |
| NOT_SIGNAL | 9 |
| AGENCY | 8 |
| BUYER | 6 |

**An integrity note kept deliberately.** These corrections were made after seeing the other labeller's answers, so agreement must not be recalculated from them. The reported agreement remains the independent measurement: **62% raw, kappa 0.53, and 92% with kappa 0.71 on buyer versus not-buyer.** The gold labels are for training and evaluation; the independent figures are the measurement.

---

## Step 7: Pipeline incident and hardening (7 Oct 2026)

**What happened:** GitHub emailed a failure notice. The scheduled run on 6 Oct failed with exit code 143, which is the runner receiving a shutdown signal, an infrastructure event on GitHub's side rather than a fault in the collector. The workflow remained active and the 7 Oct run succeeded normally.

**Data impact: none.** The 7 Oct run captured **194 ads that had been posted on 6 Oct**, because every run asks for a two-day window. The overlap built in on day one, which had cost a 49% duplicate rate, paid for itself the first time a run was lost.

**The remaining weakness:** two consecutive failures would lose a day permanently, since the API cannot return past ads.

**Hardening added:** a second scheduled run at 18:00 local, and a check at the start of every run:

- If every search term already has a file for today, the run exits immediately and uses **zero API calls**.
- If some terms are missing, it collects only those.
- `FORCE_COLLECT=1` overrides, for manual re-runs.

So the evening run costs nothing on a normal day and recovers the day when the morning run has failed. Both paths were tested: a complete day skipped cleanly, and a deliberately removed file was detected and refetched on its own.

**Health check at the time of writing:** workflow active, 16 of 17 scheduled runs successful, 275 of the 2,400 monthly API calls used.

**Interview version:**
> "A scheduled run failed one morning because GitHub shut the runner down mid-job. No data was lost, because every run deliberately asks for a two-day window, so the next run picked up the missing day. I then added a second evening run that exits immediately and uses no quota if the day is already complete, and backfills only the missing parts if it is not."

---

## Step 8: Prove the free live-dashboard path before building on it (13 Oct 2026)

**What:** Tested whether a Power BI report can be embedded in a public website, refreshing automatically, for free.

**Why test first:** the dashboard is part of the final live product. Building it in Power BI and only then finding the publishing route blocked would waste the work. Licensing is where BI tools differ most, and the requirements are easy to misread.

**What was established:**

- Power BI's **Publish to web** works on a free licence from My Workspace, needs no account for viewers, and a free licence allows scheduled refresh up to 8 times a day
- It requires a work or school Microsoft account, and the organisation must allow it. The APU account satisfies both
- The published report loaded in a private browser window with no sign-in and remained interactive

**Alternatives considered:** Apache Superset (open source, embeddable, but needs an always-on server, which would mean an Oracle Cloud free virtual machine to maintain), Tableau Public (free, but limited automatic refresh), and dashboards built into the website itself.

**Risk resolved:** the account belongs to the university, so a closure would remove the embedded report. APU confirmed that graduate accounts are retained, so Power BI is the chosen dashboard tool, with Superset as the fallback. The data path, GitHub Actions publishing a file to Cloudflare R2, is the same for every dashboard tool, so switching to Superset later would cost the dashboard rebuild and nothing else.

**Interview version:**
> "Before building the dashboard I proved the publishing route actually worked for free, because BI licensing is easy to get wrong. Power BI's Publish to web passed: the report loaded in a private window with no sign-in and stayed interactive. I also kept the data pipeline independent of the dashboard tool, so if the account it depends on ever goes away, I swap the front end without touching the pipeline."

---

## Step 9: Data Preparation DP1, set up DuckDB and dbt (16 Oct 2026)

**What:** Created a project virtual environment, installed dbt Core with the DuckDB adapter, pinned the versions in `requirements.txt`, and created the dbt project in `transform/` with bronze, silver and gold model folders. `dbt debug` passes all checks.

| Package | Version | Role |
|---|---|---|
| dbt-core | 1.12.6 | Runs the SQL models in dependency order and tests them |
| dbt-duckdb | 1.11.0 | Adapter connecting dbt to DuckDB |
| duckdb | 1.5.6 | The database engine |

**Decisions:**

- **Versions pinned** so the laptop and GitHub Actions build identically. An unpinned upgrade can change behaviour silently
- **Materialisation per layer:** bronze as views (a window onto the raw files, storing nothing), silver and gold as tables
- **`profiles.yml` kept in the repository**, which is safe because DuckDB needs no password, only a file path
- **The warehouse file is git-ignored**, since it is always rebuilt from `data/raw`

**Problem found and fixed:** reading all 585 raw files with `union_by_name=true` ran out of memory, even though the data is only 8.8 MB compressed. That option merges differently shaped files column by column, and with deeply nested JSON the merge exploded. Without it, every file loads in 0.2 seconds. Step 2 will declare the structure explicitly rather than rely on guessing.

**Verification:** DuckDB counted 25,660 ad copies and 11,505 unique ads, exactly matching the Python profiling script. Two independent tools agreeing confirms the files are being read correctly.

**Alternatives considered:** `dbt init`, rejected because it is interactive and hides what it creates; a global install instead of a virtual environment, rejected because it would clash with the Anaconda installation on this laptop.

**Interview version:**
> "I set up dbt with DuckDB in a pinned virtual environment, so local and scheduled builds are identical. Before writing any models I checked that DuckDB could read the raw files, and found that one convenient option ran out of memory on nested JSON. I fixed it, then cross-checked the unique ad count against my earlier Python profiling. Both said 11,505."

---

## Step 10: Data Preparation DP2, the bronze layer and source checks (17 Oct 2026)

**What:** Exposed every raw file to SQL as two dbt models, and added checks that fail the build when the collection is broken.

| Model | Grain, one row per | Rows on 17 Oct |
|---|---|---|
| `bronze_raw_files` | Raw file (one search term on one collection day) | 663 |
| `bronze_ads` | Ad per file, duplicates kept on purpose | 28,862 copies of 12,772 unique ads |

Lineage: `source adzuna.raw_files` → `bronze_raw_files` → `bronze_ads`.

**Design decisions:**

- **Bronze does not clean.** Values stay as Adzuna sent them (dates as text); it only gives fields declared types, flattens the nesting and records the source file and collection date, so any later problem traces back to one file
- **The ad structure is declared, not guessed,** with `from_json` and a written shape. Fields not listed are ignored, so a new field from Adzuna cannot break the build
- **Paths normalised** to forward slashes, because the laptop (Windows) and GitHub Actions (Linux) report them differently

**Approaches tried for reading the files:**

| Approach | Result |
|---|---|
| Let DuckDB guess the full nested structure, merging by name | Ran out of memory |
| Declare the structure inside the source YAML | Curly braces clashed with two template languages, dbt's Jinja and the adapter's Python formatting |
| Read JSON text, then extract every field with JSON arrows | Correct but 88 seconds, because every field re-parses the text |
| **Read the top level only, convert each file once with `from_json`** | **0.2 seconds, robust, chosen** |

**Checks added (P14):**

| Check | Type | Catches |
|---|---|---|
| `not_null`, `unique` on key columns | Generic dbt tests | Missing ids, titles, companies, dates; a file read twice |
| `assert_no_api_errors` | Error | A run that saved an API error |
| `assert_control_query_returns_ads` | Error | `all_newest` returning nothing, meaning the API or collector broke |
| `assert_no_uncovered_days` | Error | Two missing days in a row, where ads were really lost |
| `assert_no_collection_gaps` | Warning | Any missing day, which the two-day window normally rescues |
| `assert_daily_volume_normal` | Warning | A day under a third of the typical volume |
| Source freshness | Warn after 30 hours, error after 3 days | The collector silently stopping |

**Findings:** the gap check found 6 October on its own, the day GitHub shut the runner down mid-job (step 7). The first version treated it as an error, but no data was lost, because the next run's two-day window collected it. The check was split into a warning for any missing day and an error only when the next day is also missing. Freshness also warned on its first run, because the laptop had not pulled the collector's latest commit; after pulling, it passed.

**Result:** 15 checks pass, 1 warning (the known 6 October gap), 0 errors, in 2.4 seconds.

**Interview version:**
> "My bronze layer exposes 663 raw JSON files as one table without cleaning anything, and records which file each row came from. Before writing any transformation I added tests for the ways collection can break: API errors, a control query returning nothing, missing days and stale data. The gap test immediately found a real incident, but it also showed my rule was too blunt, because my two-day overlap window had already recovered that day. So I split it: a missing day is a warning, two in a row is an error."

---

## Step 11: Data Preparation DP3, silver: one clean row per ad (17 Oct 2026)

**What:** Built the first silver models: `stg_job_ads` (one clean row per ad), `bridge_ad_term` (one row per ad and matching search term), and `silver_cleaning_log` (every cleaning rule and how many rows it changed, rebuilt with the data). Added a seed, `foreign_places`, for country tagging.

**Explored before writing any rule.** Each rule came from looking at the data first:

| Looked for | Found | Rule |
|---|---|---|
| HTML | No tags; `&xa;` (a broken non-breaking space code) in 50 ads | Decode `&xa;`, `&amp;`, `&lt;`, `&gt;` |
| Odd endings | 1,314 ads end in `J-18808-Ljbffr`, a job feed's tracking tag, always identical | Remove it |
| Truncation | 11,449 ads (90%) cut at 500 characters, ending in `…` | Remove the marker, flag `is_truncated`; the text cannot be recovered |
| Emails | Of every `@`, one real personal email; the rest were social handles (`@abbvie`), places (`NTU@One-North`) and prices | Replace emails with `[email removed]` |
| Phones | No Singapore numbers; long digit runs were dates and a stock ISIN | Replace Singapore numbers anyway, for future data |
| Location field | Singapore for every ad | Useless for country; use the text |
| Country words | "Malaysia" in 359 ads, mostly as a market covered | See below |

**Country tagging, decided by checking hits by hand.** A loose rule (any foreign place in the title, or "based in" anywhere) tagged 185 ads; a hand check of 40 showed most were wrong: markets covered ("Account Executive - Vietnam"), languages ("Bahasa Indonesia"), company names ("London Stock Exchange Group"), and head offices ("a company based in San Francisco"). The strict rule tags only explicit statements about the role: "Bangkok based" in the title, "the role is based in", or "Location: Hong Kong" without "or Singapore". **16 ads (0.1%)**, all plausible on inspection. Markets covered are a separate signal, deferred to DP4.

**Deduplication** keeps the earliest collected copy, with the search term as a tie-breaker so the same copy is always chosen. Before that, `bridge_ad_term` saves every term that returned each ad.

**Cleaning log (P8), from the model:**

| Step | Rows |
|---|---|
| Ad copies in bronze | 28,862 |
| Duplicate copies removed | 16,090 |
| Unique ads kept | 12,772 |
| Found by at least one system keyword | 10,751 |
| Found only by the control query | 2,021 |
| Matched by more than one keyword | 3,152 |
| Date moved to the next day by UTC to Singapore conversion | 8,071 |
| HTML codes decoded | 50 |
| Tracking tag removed | 1,314 |
| Contact details removed | 1 |
| Truncated at 500 characters (flagged) | 11,449 |
| Tagged as based outside Singapore (kept) | 16 |

**Limitation found:** 8,071 of 12,772 ads (63%) moved to the next day, which looked too high, so the hours were checked. Adzuna's `created` times cluster between midnight and 2am Singapore time (3,857 at 1am alone): they are **Adzuna's overnight import times, not when employers posted**. Posting dates are therefore accurate to about a day, which is fine for weekly and monthly trends but not for time-of-day analysis.

**Tests added:** unique and not-null ad id; not-null title, company, time, date, country; bridge pairs unique; every bridge ad exists in `stg_job_ads` (relationships); no email or phone survives; silver reconciles exactly with bronze (no ad lost or invented); every country is Singapore or in the seed. **37 pass, 1 warning (6 October), 0 errors.**

**Alternatives considered:** keeping the latest copy instead of the earliest (the earliest is the first evidence of the ad); a loose country rule (rejected after the hand check); an external library for HTML decoding (only one broken code was present, so a few `replace` calls are clearer).

**Interview version:**
> "In silver I reduced 28,862 copies to 12,772 unique ads, but saved every matching search term to a bridge table first, so nothing was lost. Every rule came from exploring the data: I found a tracking tag on 1,314 ads, a broken HTML code, and one recruiter's email, which I remove because the tool is public, with a test proving none survive. For country, a loose rule tagged 185 ads as foreign, but when I checked them by hand most were markets covered or company names, so I tightened it to explicit statements and got 16. And when converting to Singapore time moved 63% of ads to the next day, I checked why and found Adzuna's timestamps are overnight import times, which I recorded as a limitation."

---

## Step 12: Data Preparation DP4, reposts and enrichment (18 Oct 2026)

**What:** Two intermediate silver models and one seed.

| Model | What it adds |
|---|---|
| `int_job_postings` | A `posting_id` grouping reposts, `is_repost`, and the word overlap with the previous ad |
| `int_job_ads_enriched` | Each clean ad plus posting, system families, seniority band, markets named in the title, days since posted |
| `search_terms` (seed) | The 38 search terms, each with one of 12 system families and whether it names a product |

**Repost rule (P10):** same company and title (lower case, punctuation removed), within 30 days of the previous ad, and descriptions sharing at least 70% of their words. Each run of reposts becomes one posting, using the "gaps and islands" technique: a running count of the ads that start a new posting. Nothing is deleted.

**How the rule was found, in order** (full questions in `CLEANING_QUESTIONS.md`, Q19 to Q23):

1. Same company and title repeated: 690 groups, 847 extra ads
2. Not all are reposts: Standard Chartered posted one job ten times, word for word; Emerson posted two different jobs with the same title
3. Jaro-Winkler similarity scored Emerson's different jobs 0.90, so it was rejected
4. Character edit distance missed reposts where a header line was added, because Adzuna's 500-character cut pushes the same amount of text off the end
5. Word overlap separated ten hand-judged pairs cleanly: reposts at 0.75 or more, different jobs at 0.66 or less. Cut-off 0.7
6. A bug was found on the way: negative similarity scores, because `levenshtein` counts bytes and `length` counts characters

**Result:** 721 reposts; 12,772 ads become **12,051 postings (5.6% reposts)**. Biggest effect: Flintex Consulting 122 ads, 58 postings; OCBC 107 ads, 64 postings; Standard Chartered 62 ads, 34 postings. This is a lower bound: reposts under a different spelling of the company (OCBC and OCBC Bank) are caught only after step 5.

**Enrichment (P13):**

| Field | Result |
|---|---|
| Seniority band | Senior 3,395, Manager 3,169, Professional 2,938, Leadership 1,628, Not stated 1,201 (9.4%), Entry 441. A hand check of 40 found three kinds of miss (an assistant to a CEO, "SVP", "Leader"), all fixed |
| System families | General Transformation 3,490, ERP 3,334, CRM 2,681, Data and Analytics 1,184, then HR, Automation, IT Service Management and smaller families |
| Markets in title | 155 ads |
| Recency | Days since posted, and a 30-day flag, measured from the newest ad so the same data always gives the same answer |

**Plan change:** first and last seen dates and a "still live" flag were dropped. Every ad was collected over at most 2 days, because the collector asks only for the last two days, so it never learns whether an ad is still open. Recency replaces it. Recorded in `DATA_PREPARATION_PLAN.md`.

**Tests added:** each ad in exactly one posting; postings never mix companies or titles; every search term has a family (catches a term added to the collector but not the lookup); seniority only takes the six allowed values. **55 pass, 1 warning (6 October), 0 errors.**

**Interview version:**
> "Deduplicating by id wasn't enough, because companies repost the same job under new ids. One bank posted the same engineer role ten times in seventeen days. But the same title doesn't always mean the same job, so I compared descriptions too, and testing measures on pairs I'd judged by eye taught me two things: a popular similarity measure rated two different jobs 90% similar, and because Adzuna cuts text at 500 characters, a reposted ad with one extra header line looked 23% different character by character. Comparing shared words fixed both, and showed 5.6% of ads are reposts. I'd also planned a 'still live' flag, but the data showed my collector only sees ads in their first two days, so I replaced it with recency."

**Collector timing fix (18 Oct 2026):** the morning run was scheduled for 22:00 UTC (06:00 Singapore), but raw files are dated by UTC day, and 22:00 UTC is still the previous UTC day. It had worked only because GitHub usually starts scheduled jobs one to two hours late, after UTC midnight. On 17 October it started at 23:53 UTC, found that UTC day already collected, and skipped. No data was lost (the evening gap filler and the two-day window cover it), but the schedule now runs at 00:30 UTC (08:30 Singapore), after the UTC day begins.

---

## Step 13: Data Preparation DP5, entity resolution for companies (19 Oct 2026)

**What:** Resolved 4,085 company spellings to 3,263 companies (P4).

| Object | What it holds |
|---|---|
| `int_company_aliases` | Every spelling found, its standardised name, and its `company_id` |
| `int_companies` | One row per company: display name, every spelling, ad count, anonymous flag |
| `company_aliases` (seed) | 12 hand-checked merges no rule can make, each with a reason |

**Method, safest pass first:**

1. **Standardise:** lower case; keep letters in any alphabet, digits and "&"; strip legal forms, place words and generic words from the end, repeatedly. Merges were listed at each stage and read: the 50 largest and a random 45 smaller ones, all correct
2. **Compare without spaces:** the company id ignores spaces, so "Rolls Royce" and "RollsRoyce" meet
3. **Alias list:** abbreviations (GovTech), plurals, operating entities (Micron Semiconductor Asia Operations)

**Fuzzy matching was tested and rejected as a merge rule.** With blocking on the first three letters (6,896 pairs instead of about 5.5 million), Jaro-Winkler mixed true and false pairs at every score: "Rolls Royce ~ RollsRoyce" 0.98 and "Singapore Pools ~ Singapore Post" 0.96. Since a false merge is worse than a missed one, fuzzy results are a review list only; the patterns they exposed became exact rules.

**Collapse by stage:**

| Stage | Distinct names |
|---|---|
| As written | 4,085 |
| Lower case | 3,917 |
| Punctuation removed | 3,825 |
| Legal endings removed | 3,525 |
| Place words removed | 3,377 |
| Generic words removed | 3,317 |
| Spaces ignored, more endings, aliases | **3,263** (20% collapse) |

**Deliberately kept apart (hard cases):** Standard Chartered and Standard Aero; Singapore Pools and Singapore Post; Citi and CITIC; Cloudera and Cloudflare; Stripe and Strike; OCBC and OCBC Property Services; Johnson & Johnson's divisions; Samsung's country companies; Deloitte's SR&T and T&T units. Group ownership waits for the official register in step 6.

**Anonymous posters:** 49 ads under 8 spellings ("Confidential", "Private Advertiser", "Client of SolveCube", "*") grouped as one flagged "Anonymous poster", never a lead.

**Effect on reposts (Q28):** the repost check now uses the resolved company. Reposts rose from 799 to **1,212**, with 486 caught only because company spellings were resolved ("RTX" and "RTX Corporation"). Postings: 12,489 from 13,701 ads, so reposts are 8.8% of ads, not 5.8% as measured on raw names. The step 4 figure of 5.6% was an undercount, as recorded at the time.

**Tests added:** each spelling maps to one company; company ids unique; anonymous and real spellings never share a company; every alias points to a real company (error) and still matches a name (warning). **71 pass, 1 warning (6 October), 0 errors.**

**Limitations:** the 3,263 companies are an upper bound, because cautious rules leave some true variants apart. About 100 fuzzy pairs scoring 0.93 or more have not all been reviewed; reviewing them can only add aliases.

**Interview version:**
> "Company names came in 4,085 spellings, and Google alone had five. I resolved them in passes, safest first: standardising capitals, punctuation and legal endings, comparing without spaces, then a small hand-checked alias list for abbreviations like GovTech. I tested fuzzy matching and rejected it as a merge rule, because it scored 'Singapore Pools' and 'Singapore Post' as 96% similar, and wrongly merging two companies is far worse than missing a merge. That gave 3,263 companies, a 20% collapse. The payoff showed straight away: with clean companies, my repost check found 486 more reposts that companies had posted under different account names."

---

## Step 14: Data Preparation DP6, integrating the company register and government purchases (19 Oct 2026)

**What:** The first data from sources other than Adzuna (P5), joined to the companies in the ads.

| Object | What it does |
|---|---|
| `pipeline/download_external.py` | Downloads 28 files from data.gov.sg (27 ACRA, 1 GeBIZ), gzipped, never edited; writes `data/external/downloads.csv` with each file's source date. Files are git-ignored (172 MB); the manifest is committed |
| `macros/standardise_company_name.sql` | The step 5 name cleaner as one shared function, used on ads, ACRA and GeBIZ |
| `bronze_acra_entities`, `bronze_gebiz_awards` | Typed views; "na" becomes null; GeBIZ day-first dates parsed; "Unknown" suppliers become null |
| `int_acra_names` | 2.39 million names (current and former), cleaned once, as a table |
| `int_company_registry_match` | The match ladder, with method, candidate count and confidence |
| `int_tender_awards` | GeBIZ awards linked to companies on the buyer and supplier side, with an IT flag |
| `int_company_profile` | One row per company: hiring, registration, industry, government buying and selling |
| Seeds | `ssic_sections` (industry from the first two digits of SSIC), `job_platforms` (10), `registry_overrides` (1), two more aliases |

**The match ladder, as built:** 0 manual override; 1 exact legal name; 2 cleaned name among live entities, names of four or more characters. Ties are broken by a stated rule and flagged; confidence is high (one candidate), medium (tied, same industry) or low (tied, different industries; industry and size not used).

**How it got there:** the first version reported 76% of ads matched. Reading samples showed it was wrong too often: short cleaned names ("fp"), deregistered entities and former names produced false matches. After tightening, a fresh sample of 40 cleaned-name matches had 38 correct. Then OCBC's profile (five officers, one year old) exposed a brand whose legal name shares no words with it, which led to the override list. Full reasoning in `CLEANING_QUESTIONS.md`, Q35 to Q45.

**Results:**

| Measure | Value |
|---|---|
| Ads from companies matched with high or medium confidence | **62.6%** (8,277 of 13,701) |
| Companies matched with high or medium confidence | 1,933 of 3,247 |
| Low confidence (UEN kept, industry not used) | 176 companies, 8.6% of ads |
| Unmatched | 1,127 companies, 28.8% of ads (largely government, foreign firms, trading names) |
| Ads with a hidden employer | 483 (anonymous posters and 10 job platforms) |
| Government buyers identified through GeBIZ | 30 companies, 29 with IT purchases |
| Companies in the ads that have won government IT contracts | 121 |
| GeBIZ awards linked to a company in the ads | buyer side: matched agencies; supplier side: 2,813 of 18,464 |

**Evidence for the core problem (buyer versus seller), from the 250 labelled ads:** ACRA employment-agency registration: 30 of 37 AGENCY, 0 BUYER. Government IT supplier: 18 of 23 VENDOR, 1 BUYER. The hints come from the official industry classification, defined before the labels were consulted.

**Plan changes:**
- No size band. Officer counts do not track size (a startup with 34 officers, NVIDIA with 30), and auditors are listed for only 834 entities. Company type, years registered and observed hiring volume are kept as facts instead
- GeBIZ cannot yet test whether an ad led to a purchase: its data ends March 2026. That validation waits for the April 2027 update, as phase 3 always planned

**Side effect on step 5:** the macro improvements (leading number codes, "&" and "and") merged more spellings: 3,247 companies instead of 3,263, and 1,258 reposts instead of 1,212.

**Tests added:** 96 pass, 1 warning (6 October), 0 errors. New: registry match unique per company and pointing to real UENs; method and confidence take only allowed values; overrides point to real registrations; seeds have unique keys.

**Licence:** both datasets are under the Singapore Open Data Licence, which allows free use including commercial, with attribution. The public tool shows only companies that posted ads; it never lists the register, which includes sole proprietors named after people.

**Interview version:**
> "My ads told me who was hiring but nothing about them, so I joined in Singapore's company register and five years of government procurement. I turned my name cleaner into one shared macro so both sides were cleaned identically, and matched in a ladder from exact legal name down, recording how each match was made. My first match rate was 76%, but when I read samples, about one match in five was wrong, so I tightened the rules and reported 62.6% I could defend, with a confidence on every match. The payoff was evidence for the core problem: companies the register classes as employment agencies were never labelled buyers, and companies that win government IT contracts were almost always vendors."

---

## Step 15: Data Preparation DP7, the hand labels in the warehouse (19 Oct 2026)

**What:** Loaded the 300 labelled ads (P6) as dbt sources read in place from `labelling/`, so there is one copy.

| Model | Grain | Rows |
|---|---|---|
| `stg_labels` | One row per ad, labeller and set | 400: review 250 (reviewed), holdout 50 each for Abdelrahman (independent), Claude (independent) and gold (adjudicated) |
| `label_agreement` | One row per comparison | Cohen's kappa in SQL, five labels and buyer or not |

**Design:** long format, so a new labeller adds rows rather than columns; `label_kind` separates independent, reviewed and adjudicated evidence; each row carries its stratum and sampling weight.

**Reproduction check (P8), Python figures from September against SQL now:**

| Figure | Published | Warehouse |
|---|---|---|
| Buyers, unweighted | 14.8% | 14.8% |
| **Buyers, weighted (baseline)** | **12.6%** | **12.6%** |
| Raw agreement | 62% | 62.0% |
| Buyer or not agreement | 92% | 92.0% |
| Cohen's kappa, five labels | 0.53 | 0.53 |
| Cohen's kappa, buyer or not | 0.71 | 0.71 |

VENDOR and NOT_SIGNAL now read 17.4% and 46.1% weighted (not the 18.6% and 44.8% first published), because of the five Rule A2 corrections in step 6 of Data Understanding; BUYER did not move.

**Kappa, made visible:** on buyer or not, observed agreement 0.92 against 0.728 expected by chance, because most ads are not buyers; kappa = (0.92 - 0.728) / (1 - 0.728) = 0.71.

**Tests added:** one label per ad, labeller and set; labels and kinds take only allowed values; every labelled ad exists in `stg_job_ads`; kinds never appear outside their set; the baseline and both kappas are pinned to the published values. Changing one buyer label to vendor moved the baseline to 12.51% and would fail the build, so the pinned tests demonstrably bite. **108 pass, 1 warning (6 October), 0 errors.**

**Interview version:**
> "My 300 hand labels were the answer key, but they lived in spreadsheets, so I loaded them as a long-format table with one row per ad per labeller, and recorded what kind of evidence each was: independent blind labels, reviewed labels or adjudicated gold. Treating the gold as a labeller would have made agreement look perfect. Then I recalculated the 12.6% baseline and both kappas in SQL, matched the figures from weeks earlier exactly, and pinned them with tests, checking that relabelling a single ad would fail the build."

---

## Step 16: Data Preparation DP8, the star schema (19 Oct 2026)

**What:** The gold layer (P7): four facts, three dimensions and a market mart, all tables.

| Table | Grain | Rows |
|---|---|---|
| `fact_job_ad` | Unique job ad | 13,701 |
| `bridge_job_ad_term` | Ad and search term | 16,726 |
| `fact_label` | Ad, labeller and set | 400 |
| `fact_tender_award` | Tender and supplier | 18,464 (12,052 tenders) |
| `dim_company` | Real company (3,245), plus an unknown member | 3,246 |
| `dim_date` | Calendar day, April 2021 to today | 2,028 |
| `dim_search_term` | Search term | 38 |
| `mart_market_weekly` | Week and system family, Singapore only | 58 |

**Design decisions:**
- **Role-playing dimension:** `fact_tender_award` joins `dim_company` twice, as buyer and supplier; posting and award dates share `dim_date`
- **Unknown member:** awards whose company never posted an ad point to "Not in job ads" instead of an empty key, so inner joins never drop rows
- **Own key, not the natural one:** `company_key` is the entity-resolution id, because a third of companies have no reliable UEN
- **Degenerate dimension:** `ad_id` and `posting_id` live on the fact with no table of their own
- **Attributes on the fact:** seniority, country and recency are short per-ad values; separate dimensions would add joins and nothing else
- **Changed from the original design:** recency instead of first and last seen; no size band; a posting id for reposts; two company keys on awards; hidden-employer, confidence and role-hint fields on companies

**Proof (P7's definition of done):** `analyses/erp_demand_by_industry.sql` answers, in one query over five tables, which industries in Singapore are hiring for ERP in real postings, excluding known sellers and hidden employers: financial services 236, manufacturing 232, wholesale and retail 227. The largest group is industry unknown (955 postings), reported as it is.

**Found by reading the answer:** "Apple Inc." appeared under Education. "apple" had matched an unrelated local business, the only live entity of that name, so it was rated high confidence: the roughly one-in-twenty error rate measured in step 6, now seen in a real result. Fixed with an alias to Apple South Asia Pte. Ltd., plus one for a stray Micron spelling.

**Lineage:** `dbt docs generate` builds the documentation site with the lineage graph (`transform/target/index.html`, viewable with `dbt docs serve`). 25 models, 6 seeds, 6 sources, 120 tests.

**Tests added:** unique keys on every dimension and fact; every foreign key in every fact tested against its dimension (relationships); gold reconciles row for row with silver; the market mart reconciles with the Singapore-filtered fact. **150 pass, 1 warning (6 October), 0 errors.**

**Interview version:**
> "I built the gold layer as a star schema: facts for job ads, labels and government awards around dimensions for company, date and search term. I declared each grain first, because a tender split among suppliers has a row per supplier, and counting rows would overstate purchasing by half. The company dimension plays two roles on awards, buyer and supplier, and an unknown member means no join can silently drop an award whose company never posted an ad. The proof was a real question in one query, which ERP demand by industry, and reading that answer caught one more wrong company match, Apple filed under education, which I fixed and recorded."

---

## Step 17: Data Preparation DP9, automation and the data product (19 Oct 2026)

**What:** The pipeline now runs itself every morning and evening (P9), and packages a minimal data product.

| Object | What it does |
|---|---|
| `transform` job in `collect.yml` | After collection: pinned install, monthly-cached ACRA and GeBIZ, `dbt build`, export, artifact |
| `models/product/` | `product_postings`, `product_companies`, `product_market_weekly`: the only tables ever exported |
| `assert_product_is_safe` | No description or salary columns; every posting has its Adzuna link and credit; no contact details; no hidden employers |
| `acknowledged_incidents` (seed) | Known, explained incidents the tests no longer warn about (the 6 October gap) |
| `pipeline/export_product.py` | Parquet export (zstd) and a run report on the GitHub summary page; `--write-docs` writes `docs/CLEANING_LOG.md` |

**First run on GitHub (manual trigger, 19 Oct):** success. 163 checks passed, 0 warnings, 0 errors; 13,800 unique ads; product 9,951 postings, 2,839 companies, 58 weekly rows, 409 KB, kept as a private artifact for 90 days.

| Step | Time |
|---|---|
| Collect | 3.3 min |
| Install tools | 19 s |
| ACRA and GeBIZ download, first run of the month only | 8.1 min |
| Build and test the warehouse | 2.1 min (118 s inside dbt) |
| Export and report | 1 s |

About 300 of the 2,000 free Actions minutes a month for a private repository. A full rebuild in two minutes means incremental models are not needed yet.

**Not published yet, by design:** Adzuna's written confirmation of public use is still to be requested, and the buyer classifier does not exist yet. Cloudflare R2 publishing is set up in the dashboard phase.

**Noticed while testing:** the first morning schedule at the new 00:30 UTC time had not started four hours later. GitHub has been starting scheduled runs up to 3.5 hours late (the 10:00 UTC run started at 13:33 and 13:52), so this is likely queueing rather than a fault; to be confirmed over the next mornings. The two-day window covers any delay.

**Interview version:**
> "Finally I made the pipeline run itself. Every morning GitHub Actions collects new ads, rebuilds the whole warehouse from scratch with pinned versions in about two minutes, and runs all the data tests; if any error-level test fails, nothing is exported and I get an email. I removed a warning everyone already knew about by recording it as an acknowledged incident, so a warning now always means something new. The output is a deliberately minimal data product, about 400 kilobytes, with a test proving it contains no raw descriptions or contact details, and it stays private until Adzuna confirms the public use in writing."

---

## Data Preparation complete: targets against results (19 Oct 2026)

| # | Objective | Result | Status |
|---|---|---|---|
| P1 | One clean row per ad | 13,800 unique ads by 19 Oct, deduplicated from more than twice as many copies; uniqueness tested | Met |
| P2 | Every matching term kept, no double counting | Bridge table, 3,446 ads with several terms | Met |
| P3 | Clean, safe text | HTML codes, tracking tag and contact details removed; truncation flagged; tested | Met |
| P4 | One record per real company | 4,085 spellings to 3,257 companies (20% collapse); 62.6% of ads matched to the register with high or medium confidence | Met, with the match rate reported honestly |
| P5 | External data joined in | ACRA register and GeBIZ awards linked on both buyer and supplier side | Met |
| P6 | Labels attached | 400 label rows, kinds kept apart; baseline and kappa reproduced and pinned | Met |
| P7 | Analysis-ready model | Star schema, tested keys, a business question in one query | Met |
| P8 | Every step measured | Cleaning log (21 measured steps), 64 cleaning questions, run report | Met |
| P9 | Stays fresh by itself | Daily automated build and tests, product exported only on success | Met |
| P10 | Reposts counted once | 9.2% of ads are reposts; postings counted separately | Met |
| P11 | Location tagged, nothing excluded | 16 ads based abroad, tagged; market statistics Singapore-only, tested | Met |
| P12 | Dates in Singapore time | Converted; found that timestamps are Adzuna's import times | Met, with a recorded limitation |
| P13 | Useful derived fields | System family, seniority, recency, truncation, markets covered | **Partly**: first and last seen and an active flag cannot be measured with a two-day collection window; a size band has no reliable source (officer counts do not track size). Replaced with recency and factual company fields |
| P14 | Problems caught at the source | API errors, control query, gaps, volume and freshness checks | Met |

**Phase totals:** 25 warehouse models plus 3 product tables, 7 seeds, 6 sources, 128 data tests; 64 cleaning questions answered in `CLEANING_QUESTIONS.md`; learning notes 8 to 14.

**What the phase taught, in one line each:**
- A match rate is not an accuracy: 76% fell to 62.6% once samples were read
- Read real results: Apple under Education was caught by reading an answer, not by a test
- Check surprising numbers: the 63% date shift revealed Adzuna's import times
- Similarity scores do not decide identity: "Singapore Pools" and "Singapore Post" scored 0.96
- Plans change on contact with data, and the changes are recorded, not hidden

**Next phase: Modelling.** The buyer classifier, measured against the 12.6% keyword baseline on the gold labels, using the text and the evidence from the registers.

---

## Step 18: Report images (19 Oct 2026)

**What:** `tools/screenshots.py` captures images of the project's major results for the final report, into `docs/screenshots/`, indexed in its README with the report section each belongs to.

**How, and why that way:** each shot runs something real (dbt, a query on the warehouse, GitHub's API, or dbt's documentation site) and renders the actual output, with its command and a caption; nothing is typed by hand, so every image can be regenerated before the report is written and checked against its source. Images are labelled honestly: "Rendered from real output" for command output in a terminal-style frame, "Screenshot" for web page captures. Pages that need the owner's GitHub login (the Actions run list and run summary) are listed in the README to capture by hand.

**Problems solved on the way:** GitHub's log download redirects to a storage server that rejects GitHub's token, so the redirect is followed without it; a full-project lineage graph with 128 test nodes was unreadable, so it became three focused views (a job ad's path, a company's path, gold to product) selected through the documentation site's own filter, cropped to the graph; wide example columns made text too small and were narrowed.

**Found by reading the images:** company display names still carried job-feed number codes ("4195 Entegris Asia Pte. Ltd."). Fixed in `int_companies` (Q65). The second time in this phase that reading a real output caught what tests did not.

---

## Step 19: Modelling M1, a sealed test set (19 Oct 2026)

**What:** Before building any classifier, a fair way to measure one (`MODELLING_QUESTIONS.md`, Q66 to Q68).

**Why:** the gold set has only 6 buyers in 50 ads, far too few to measure precision, and the 250 review labels were drafted by an AI, which would flatter an AI classifier. So a new set was drawn and sealed, to be labelled blind by Abdelrahman alone and used exactly once.

**How:** `labelling/build_test_set.py` draws 250 keyword-matched postings (never ads already labelled, one per posting) with the original stratified method and seed 20261019, writing `test_key.csv` (sampling record and weights) and `test_ads.json` (what the labeller sees). A private labelling page shows one ad at a time with three answers, Buyer, Not a buyer and Unsure, no AI suggestions, an optional link to the full ad, and saves each answer as it is given; storage was checked by writing, reading and deleting a probe record.

**Choice made by Abdelrahman:** 250 ads, binary labels (option A), about one to one and a half hours, giving precision within roughly 15 points.

**Status:** labelling in progress. Model building waits until the set is complete and sealed.

**Changed the same day:** at Abdelrahman's request the labelling moved from the web page to a Markdown file, `labelling/test_set_to_label.md` (written by `make_test_markdown.py`, read back and validated by `read_test_markdown.py`). Re-reading the labelling guide while writing it showed the page's "open the full ad" link broke the guide's rule to judge only what the classifier will see, so the file has no links (Q69).

**Sealed (19 Oct 2026):** after a fast first pass was discarded (49% Buyer, no Unsure; Q70), Abdelrahman relabelled all 250 carefully: 14 Buyer, 225 Not a buyer, 11 Unsure. Sealed as `labelling/test_labels.csv`. Finding (Q72): only 5.6% are buyers (95% interval about 3% to 9%; 4.4% weighted), against 12.6% from the AI-drafted review labels, so the true keyword baseline is about 1 in 20, not 1 in 8.

---

## Step 20: Modelling M1 complete, official labels (19 Oct 2026)

**What:** Every label the project uses is now Abdelrahman's, given blind.

| Set | Ads | Buyers | Weighted share | Use |
|---|---|---|---|---|
| Training: the original 300 sampled ads, relabelled in October | 300 | 23 | 6.45% | Building models |
| Test: the sealed set drawn in M1 | 250 | 14 | 4.42% | One final comparison |

**How it came about:**
1. The sealed test set's first pass was discarded: answered too fast, 49% buyers and no Unsure (Q70). The careful pass gave 14 buyers, consistent with the guide (Q71)
2. Its buyer share was far below the 12.6% from September. The September review labels had been an AI-assisted first draft (drafted by Claude, accepted unchanged in review), so Abdelrahman relabelled all 300 blind (Q72, Q73)
3. The relabel gave 6.45%, inside the range agreed before he started, so it became the training set (Q74). On the 50 holdout ads, his September and October answers agree on all 50 (kappa 1.00): his judgement is stable
4. The draft's cause: 31 of its 37 buyers carried the same template reason. It judged the company (an end user, not a vendor or agency) and skipped the guide's third step, whether the role itself runs a business system

**Warehouse:** `stg_labels` and `fact_label` gain `label_round`: `final_oct` is official (`is_official`), `draft_sept` is the September history, still reproducible. `label_agreement` adds the retest. New tests pin the official shares (6.45%, 4.42%) and the retest kappa, and check no test ad or posting appears in training. **166 pass, 0 warnings, 0 errors.**

**Restated:** the honest keyword baseline is about one real buyer in 15 to 20 keyword ads (4.4% to 6.5%), not one in eight. The step 6 finding survives on the official labels: of 43 ads from ACRA employment agencies, none is a buyer.

**Modelling plan:** `docs/MODELLING_PLAN.md`, with the rule that each model's design is frozen before scoring.

**Interview version:**
> "Before building a classifier I made sure I could grade it fairly. I sealed a fresh test set and labelled it blind, and it found buyers far less often than my earlier labels had. Those earlier labels had been an AI-assisted first draft that I had reviewed and accepted, so I relabelled all 300 blind. My own answers on the overlap matched my September answers exactly, and the relabel confirmed the draft had overstated buyers by about half: it had judged the company and skipped whether the role itself runs a system. So every label the project now uses is mine and blind, and the honest baseline is one buyer in fifteen to twenty keyword ads."

---

## Step 21: Modelling M2, the keyword baseline and registry rules (19 Oct 2026)

**What:** Rungs 0 and 1 of the ladder, designs frozen in `MODELLING_PLAN.md` and committed before scoring (`b11b1cb`). `transform/models/modelling/rule_predictions.sql` predicts for all 11,628 keyword ads daily; `analysis/evaluate_models.py` scores any rung against the official labels, on the training set by default, and reads the sealed test set only with `--final`.

**Result on the 300 training labels:**

| Model | Flagged | Buyers caught | Precision, weighted | Precision, unweighted (95% range) | Recall, weighted |
|---|---|---|---|---|---|
| Rung 0: keyword baseline | 300 | 23 of 23 | 6.4% | 7.7% (5.2% to 11.2%) | 100% |
| Rung 1: registry and agency rules | 173 | 16 of 23 | 6.5% | 9.2% (5.8% to 14.5%) | 61% |

**Finding (Q75, Q76):** removing sellers barely raises precision, because most non-buyers are not sellers but ordinary companies mentioning a system in passing. Rung 1's removals are 94% right, yet 157 of its 173 remaining leads are such roles. The problem is what the role does, not who posted it: a job for a model that reads the text. Registry signals become features for rungs 2 and 3, not filters.

**Interview version:**
> "I started with the cheapest possible classifier: drop every ad the official registers say comes from a recruiter, an IT vendor or a government IT supplier. Its removals were 94% right, yet precision barely moved, and that told me something about the problem. Most non-buyers aren't sellers at all; they're normal companies whose finance or planning roles mention SAP in passing. No register can see that, only reading the role can, so the registry evidence became an input to a text model rather than a filter."

---

## Step 22: Modelling M3, the own text model (19 Oct 2026)

**What:** Rung 2. `analysis/text_model.py`: TF-IDF of title and description (words and two-word phrases), the registry and agency evidence as features, logistic regression with balanced class weights; regularisation chosen by an inner cross-validation inside each fold (nested cross-validation); 5 folds repeated 10 times on the 300 training labels. Design frozen and committed before scoring. The final model, trained on all 300, is saved for M5 (`analysis/output/`, git-ignored). New pinned tools in `requirements-dev.txt`: scikit-learn 1.5.2, pandas 2.2.3, numpy, scipy.

**Result (cross-validated, training labels):**

| Model | Leads flagged | Precision | Recall | Top 20 |
|---|---|---|---|---|
| Rung 0: keywords | 300 | 7.7% | 100% | |
| Rung 1: registry rules | 173 | 9.2% | 70% | |
| **Rung 2: text model**, same share as rung 1 | 174 | **11.5%** | **87%** | **10 of 20 buyers** |

Average precision 0.54 (random ranking 0.08), varying by plus or minus 0.20 between folds.

**What it learned:** towards buyer "systems", "SAP", "governance", "finance systems", "SuccessFactors"; towards not a buyer a recruitment-agency registration, entry level, "sales", "consultant". **Where it fails:** staffing firms and consultancies writing system-heavy ads; vendors buying for themselves. Removing rung 1's ads first made the top 20 worse (8 buyers instead of 10), so the rules stay as features (Q77 to Q79).

**Interview version:**
> "My second model read the role. With only 23 buyers to learn from I froze the design first and used nested cross-validation, so every ad was scored by a model that had never seen it. Half of its top twenty leads were real buyers, against one in thirteen for keywords, and the words it weighted most were 'systems', 'SAP', 'governance' and 'finance systems', which is my labelling guide in other words. Its mistakes were recruiters writing system-heavy ads, where only the poster gives the game away, and when I tried putting my rules in front of it as a filter, it got worse, so the registry evidence stays an input the model can weigh."

---

## Step 23: Modelling M4, choosing the AI provider (19 Oct 2026)

**What:** Research before building rung 3: which provider can run an AI model over about 400 ads a day, free and permanently, without training on the ads (`AI_PROVIDER_RESEARCH.md`, Q80).

**Result:** Cloudflare Workers AI. Checked about 15 providers using their own terms; rejected Google Gemini's free tier (trains on content, human review), NVIDIA NIM (evaluation only, collects content for training), Hugging Face (no free credits), DeepSeek (paid), OpenRouter (50 a day, logging or training often required), Groq (daily token cap too low; kept as a possible backup), and gateways with rotating pools or identity verification. Also examined the most-starred GitHub "free API" repositories: one is a legitimate directory, one reverse-engineers other services, and key-sharing repositories distribute leaked credentials.

**Set up:** `.cloudflare.env` (git-ignored, verified invisible to git) for the account ID and API token, which Abdelrahman adds himself.

**Interview version:**
> "For the AI classifier I had a hard constraint: everything free, and the job ads couldn't be handed to someone who would train on them. I compared about fifteen providers using their own terms rather than blog posts, and several attractive offers failed on the fine print: one free tier lets humans review your inputs, another is licensed for evaluation only and keeps your data to improve its models. Cloudflare met every requirement, and I worked out from its published per-model costs that our daily volume fits inside the free allowance with room to spare."

**Open decision, logged 19 Oct 2026:** "Buyer Radar" is a working name. The public name should speak to business owners and salespeople about leads and revenue; to be chosen at the launch phase.

---

## Step 24: Modelling M4, the AI model (19 to 22 Oct 2026)

**What:** Rung 3. `analysis/llm_classifier.py` sends each training ad, with prompt version 1 (`analysis/llm_prompt.md`, the labelling guide condensed), to Cloudflare Workers AI and records a JSON answer; results are cached by ad, set-up and prompt version, and a budget guard stops before 9,500 neurons a day. Four set-ups frozen before scoring; the work spread over the free allowance of three days and cost nothing.

| Set-up | Precision | Recall | F1 | Neurons per ad |
|---|---|---|---|---|
| **A: Qwen3 30B, thinking off (chosen)** | 61% (45% to 75%) | 96% | 0.75 | 3.9 |
| B: Gemma 4 26B, thinking off | 56% | 87% | 0.68 | 6.1 |
| C: Qwen3 30B, thinking on | 50% | 100% | 0.67 | 18.6 |
| D: Gemma 4 26B, thinking on | 70% | 91% | 0.79 | 26.5 |

For comparison on the same labels: keywords 7.7% precision; the own text model 11.5% at rung 1's flag rate. Set-up A flags 36 of 300 ads and catches 22 of 23 buyers.

**Findings:** the AI model judges the role well but does not know the poster: 10 of A's 14 false alarms are recruiters or consultancies it did not recognise, the mirror image of the text model's mistakes. Thinking helped one model and hurt the other, always at three to five times the cost. A was chosen by the frozen rule (Q84). **Caveat:** prompt version 1 was partly shaped by studying these training ads, so the training score is likely optimistic; the sealed test decides.

**Interview version:**
> "For the third model I gave an open-source language model my labelling guide as instructions and asked it to judge each ad. On my training labels it caught 22 of 23 buyers while flagging only 36 ads, roughly ten times the precision of keywords, for a fraction of the free daily allowance. I tested four set-ups, two models with reasoning on and off, and reasoning helped one model and hurt the other while always costing three to five times more. The best-scoring set-up didn't fit the free budget and won by less than my pre-agreed margin, so the rule I had written before scoring chose the cheaper one, and I'll find out on the sealed test whether the result holds."

## Step 25: Modelling M5, the final comparison on the sealed test set (22 Oct 2026)

**What:** every rung scored once on the 250 sealed test ads, with the procedure written into `MODELLING_PLAN.md` first. New: `analysis/final_comparison.py` (all rungs side by side; writes `docs/MODEL_COMPARISON.md` and a private error file), a `--final` option in `llm_classifier.py` that runs only the chosen set-up A on the test ads (971 neurons), and a test-set path in the text model's loader. The screenshot tool now gives Edge a fresh profile folder on every capture, after a leftover one stopped it producing images again.

| Rung | Flagged | Buyers caught | Precision (95% range) | Recall | F1 |
|---|---|---|---|---|---|
| 0: keywords | 250 | 14 of 14 | 5.6% (3% to 9%) | 100% | 0.11 |
| 1: registry rules | 146 | 12 of 14 | 8.2% (5% to 14%) | 86% | 0.15 |
| 2: text model, at rung 1's count | 146 | 13 of 14 | 8.9% (5% to 15%) | 93% | 0.16 |
| 2: text model, at rung 3's count | 26 | 6 of 14 | 23.1% (11% to 42%) | 43% | 0.30 |
| **3: AI set-up A** | 26 | 10 of 14 | **38.5% (22% to 57%)** | 71% | **0.50** |

**Why:** a model's score on the data it was built from flatters it. The sealed set, labelled blind before any model existed and touched once, is the only honest measure.

**Findings:** the AI model wins and its gain over keywords is proven (the ranges do not overlap), but its precision fell from 61% on training to 38.5%, as predicted when the prompt was frozen. The error analysis repeats the training pattern: 9 of its 16 false flags come from sellers the registry rules recognise. Combining the two looks better on the test set but was worse on training, so it is not adopted (Q88). AI set-up A goes to M6, with the text model as fallback.

**Alternatives considered:** re-scoring with the rules in front of the AI (rejected: tuning on the exam); reporting the training score as the headline (rejected: optimistic by construction); comparing rung 2 only at its designed threshold (kept, plus a supplementary row at the AI's flag count, decided before scoring, so the two are compared at the same workload).

**Interview version:**
> "The last step of modelling was the final exam: every model scored once on 250 ads I had labelled blind and sealed away before building anything. The AI model won, finding 10 of the 14 buyers while flagging 26 ads, so about 4 in 10 of its leads are real against 1 in 18 for keywords, and the confidence ranges don't overlap. It scored 6 in 10 on training, and I'd written down in advance that this was optimistic because the prompt was shaped on those ads. My error analysis showed half its false alarms were recruiters and vendors my registry rules would catch, but that combination had been worse on training, so adopting it after seeing the test would have been tuning on the exam. I quote the sealed number and keep the idea for fresh labels."

## Step 26: Modelling M6, the AI model in the daily pipeline (22 Oct 2026)

**What:** `pipeline/predict.py` runs after each collection: the frozen text model scores every new keyword ad, and AI set-up A labels new postings, newest first, inside the free allowance. Results go to append-only, committed files in `data/predictions/`. dbt reads them as sources (`_sources_predictions.yml`) into `buyer_predictions`, and the product gains `ai_verdict`, `ai_reason`, `text_model_score` and company counts of AI buyer postings. The workflow builds in two parts: everything except the predictions, then predictions are made and saved, then the predictions and the product are built and tested. A new guard test, `assert_predictions_reproduce_m5`, checks the daily predictions still reproduce the sealed result. The text model file is committed (`pipeline/models/text_model_v1.joblib`); scikit-learn and its dependencies moved into the pinned pipeline requirements; GitHub Actions now uses Python 3.10, like the laptop. The run report gains a verdict table.

**First day:** text scores for all 12,188 keyword ads; AI verdicts for 1,167 new postings before the guard stopped at 9,001 neurons, plus the 550 already scored. Of the 1,703 labelled postings, 168 are BUYER (9.9%, against 10.4% on the sealed set), 238 UNSURE, 1,297 NOT_BUYER; 8,734 wait, about four days. 22 new checks pass.

**Why:** a model only helps a salesperson if it runs on every new ad, every day, at no cost, and provably as tested.

**Alternatives considered:** keeping predictions in the Actions cache (rejected: evicted after a week unused, and then every ad would be paid for again); retraining the text model in CI (rejected: the tested file is used, unchanged); a yes or no threshold for the text model as fallback (rejected, Q91: never tested); a separate scheduled job for the AI (rejected: one pipeline, one place to look).

**Also fixed:** the screenshot tool sometimes found no image because Edge's launcher returns before its headless child has written it; it now waits up to 30 seconds.

**Interview version:**
> "To put the model to work I added one step to the daily pipeline. A text model scores every new ad for free, and the AI labels new postings newest first until the free daily allowance is nearly used, so it never costs money. Every answer is saved to a committed file so nothing is paid for twice, and a test fails the run if the daily predictions ever stop reproducing the sealed-test result. On live postings it flags about 10%, the same rate as on the test, and the known weakness shows up too: some recruiters get called buyers. I left the model frozen and made sure the product shows the registry evidence next to each lead."

## Step 27: Evaluation E1, results against the targets set at the start (22 Oct 2026)

**What:** `docs/EVALUATION.md`, the start of CRISP-DM's Evaluation phase. The four targets written at the start of the project are judged as written: pipeline reliability **met** (43 of 44 scheduled runs, 97.7%, no day lost); classifier precision **missed** (0.385 against 0.85); the hand-checked weekly top 20 and the founder's shortlisting time still **open**. A review of the process records what went well, what went wrong and what I would do differently. The designs for E2 (the blind hand check of the weekly top 20) and E3 (six findings questions) are frozen before any of their data is looked at.

**Why:** a project is judged against the goals set before the results were known. Changing the goal afterwards, or quoting only the improvement, would hide that the main target was missed.

**Findings:** the 0.85 target was set against a 16% baseline from a quick company-type count in the feasibility probe; the blind baseline is 4.4% to 6.5%, and careful human agreement (kappa 0.71) sets a ceiling well below 0.85. The seven-fold improvement is reported beside the miss, never instead of it.

**Alternatives considered:** restating the target as a lift over the baseline (rejected: that would be moving the goalposts; recorded instead as what I would do differently next time); skipping the hand check because the sealed test already measured precision (rejected: the top 20 is what a founder actually uses, and it is ranked, so its precision can differ a lot from the whole list's).

**Interview version:**
> "Before building the dashboard I went back to the targets I'd written on day one. The pipeline target was met, 43 of 44 runs. The main one, 85% precision, was clearly missed at 38.5%, and I report it as missed. When I set it I believed keywords were 16% precise; the blind labels showed 4 to 6%, and two careful people only agreed at kappa 0.71, so 85% was never realistic on 500 characters of text. Next time I'd set targets as an improvement over a baseline measured first. I also froze the design of the next check, a blind hand-check of the weekly top 20, before building the list."

## Step 28: GitHub run images, a run-report fix, a budget incident, and the dashboard plan (22 Oct 2026)

**What:**
- **GitHub images without a login.** The repository is private, so its Actions pages cannot be captured without the owner's login. Images 01 (the run list, now with the record since collection began), 21 (the latest run's jobs and steps, and the data product artifact, read from the zip GitHub keeps) and 22 (the run report) are rendered from GitHub's API, labelled "rendered from real output". The "to capture yourself" list is gone
- **Run report fix.** Building in two parts meant dbt's results file only held the second part, so the report showed 22 checks instead of 185. The workflow now keeps the first part's results, and the report counts both: "148 tests passed, 37 models and seeds built"
- **Budget incident (Q95).** The guard on GitHub could not see the laptop's experiments and let one run go about 2,500 neurons past the free allowance. Fixed by one shared usage count that reads both files and, with permission, Cloudflare's own figure
- **Dashboard plan,** `docs/DASHBOARD_PLAN.md`: five pages, each answering one question for a named reader, the data still to add, and the rule that publishing waits for Adzuna's confirmation

**Why:** the incident is recorded because a budget guard that can be fooled is not a guard; the cost was trivial, the design flaw was not.

**Interview version:**
> "My budget guard had a blind spot: GitHub could only count the AI usage it had recorded itself, not the experiments I'd run on my laptop the same day, so one run went about 2,500 neurons over the free limit, a few cents at most. I fixed it by making one shared usage count that reads every record and asks Cloudflare for the real figure when allowed. I logged it as an incident rather than quietly patching it, because the point of a guard is that you can trust it."

## Step 29: Data for the dashboard (24 Oct 2026)

**What:** the data product gains what the dashboard plan needs, built in dbt and tested like everything else:
- `product_postings`: `first_posted_week` (its Monday), `days_since_last_posted` ("Posted 3 days ago"), `days_advertised`, and `hiring_for` ("posted 3 times over 5 weeks")
- `product_signal_funnel`: the "About this data" funnel by week, each step part of the one before: 13,827 keyword postings, 13,346 from named employers, 8,352 without seller evidence, 395 likely buyers so far (4,709 still waiting for the AI)
- `product_reliability`, from a new seed `published_reliability`: the sealed-test figures as users see them (AI model: 10 confirmed buyers of 26 leads; keyword search: 14 of 250; 6.9 times better)
- A macro, `today_sgt()`, so "today" is Singapore's date whether the build runs on GitHub (UTC) or the laptop; the company 30-day counts now use it too
- Two tests: `assert_dashboard_fields_valid` (weeks, recency, "hiring for", funnel order and totals) and `assert_reliability_matches_published` (the seed against the labels and predictions). The second was checked by putting a wrong figure in the seed: it failed, as it should
- The export now writes five Parquet files. 198 checks pass

**Why:** the dashboard should only display, never calculate. Every number it shows is computed once in the warehouse, tested, and the same everywhere it appears.

**Alternatives considered:** calculating recency and the funnel in Power BI (rejected: untested, and repeated if the dashboard tool ever changes); typing the reliability figures into the dashboard (rejected: a typo there would be invisible; in a seed, a test checks it).

**Interview version:**
> "Before building the dashboard I prepared its data in the warehouse, so the dashboard only displays numbers and never calculates them. Each posting got its week, how long ago it was posted and how long the company has been advertising it, written the way a user reads it, like 'posted 3 times over 5 weeks'. The reliability figures users see came from the published test result, stored once with a test that compares them with the labels; I broke the figure on purpose to check the test catches it."

## Step 30: The look, the name, and the live data route (25 to 29 Oct 2026)

**What:**
- **Look and name** (decisions 4 and 5 in `docs/DASHBOARD_PLAN.md`). Five design directions were drawn as one preview page; Microsoft Fluent, the design language of Power BI itself, was chosen so the embedded report and the website look like one product. The public name is **Hiresight**, "See who is buying, from who is hiring", picked from five names after searching each for companies already using it in sales or leads. The design skills used to draw the directions were copied from the Slotly project into `.claude/skills/`, git-ignored because they are third-party
- **Hosting moved from Cloudflare R2 to Cloudflare Pages.** R2 needs a payment card on file even on its free tier; Pages does not, and serves static files at a public address. The test project was created through Cloudflare's API and deployed with `wrangler@3` (`wrangler@4` tried to reach the Workers endpoints the token cannot use)
- **The live data route, tested with dummy files.** Two five-row files, the same table as CSV and as Parquet, each row stamped with the time it was written, were put on `hiresight-route-test.pages.dev`. In Power BI Desktop, a report with one card per file read them by web address (Web connector for the CSV, Parquet connector for the Parquet), and was published to My workspace with anonymous access. Then, three times, the files were replaced with a new timestamp and Power BI was left to pick them up:

| Test | Files written | How Power BI refreshed | Seen by | Result |
|---|---|---|---|---|
| 1 | 25 Oct, 08:31 UTC | Refresh clicked in the browser, 29 Oct 12:18 and 12:20 UTC | Abdelrahman, signed in | Both completed (29 s and 2 min), both cards right |
| 2 | 29 Oct, 12:25 UTC | Refresh clicked in the browser at 12:33 UTC, Power BI Desktop not used | Abdelrahman, then a fresh browser with no sign-in through Publish to web | Both cards right in both |
| 3 | 29 Oct, 12:34 UTC | **Nobody clicked:** the 21:00 Singapore (13:00 UTC) scheduled refresh | A fresh browser with no sign-in, at 21:25 | Both cards right |

  Image 23 shows the public link before and after test 3

**Why:** the dashboard must update by itself every day, with the laptop off, through free services only. Testing that route with dummy files first means no real data is put online before Adzuna confirms public use, and that a failure is found while it costs nothing.

**What was learned:**
- No gateway is needed: Microsoft's cloud downloads the files from their public address itself, so the laptop plays no part once the report is published
- Parquet works in the cloud refresh as well as on the laptop, so the real export can stay in Parquet (smaller and typed) rather than CSV
- In test 3, a change reached an anonymous visitor within 25 minutes of the scheduled time. Power BI's refresh history shows the scheduled refresh started at 21:01 and ran until 21:17, 15 minutes for five rows, where the clicked refreshes took 3 seconds to 2 minutes, so most of it was probably waiting in the free tier's queue; the public link had the change by 21:25, at most 8 minutes later. That is one observation, not a guarantee: Microsoft does not promise when a scheduled refresh starts or how long it waits, and public pages are cached
- A Pages address is public: anyone who knows it can download the files. For real data, putting the files there is itself a public use, so it waits for Adzuna like Publish to web does

**Alternatives considered:** Cloudflare R2 (rejected: needs a payment card); serving the files from GitHub (rejected: the repository is private, and making it public would publish the raw data); an on-premises gateway on the laptop (rejected: the dashboard would go stale whenever the laptop is off); pushing rows into Power BI through its API (rejected: needs an app registration and a paid licence, and ties the pipeline to one tool, while a file at an address works for any tool, including the Superset fallback).

**Interview version:**
> "Before building the dashboard I tested the route the data will take, with dummy files, so nothing real went online early. GitHub Actions will put the exported files on Cloudflare Pages, which is free and needs no card, and Power BI's cloud reads them by web address on a schedule. I stamped each test file with the time it was written, changed the files three times, and checked the dashboard as an anonymous visitor would; the last change was picked up by the scheduled refresh with nobody touching anything, and was visible to the public within 25 minutes. It also showed that no gateway is needed, so the laptop plays no part, and that Parquet works in the cloud, so the real export stays in Parquet."

## Step 31: Evaluation E2, the weekly top 20 checked by hand (30 Oct 2026)

**What:** the third target written at the start, "at least 80% of the weekly top 20 are genuine buyers", measured exactly as frozen on 22 Oct. `labelling/build_weekly_check.py` built the list a founder would get for the week of 19 to 25 Oct 2026 (AI buyers, one posting per company, ranked by the text model's score, top 20) and mixed it with 20 postings drawn at random from the same week (seed 20261026). Abdelrahman labelled the 40 shuffled ads blind, from the same company, title and description the AI read, with the sealed test set's guide. `analysis/weekly_check.py` then opened the key and scored them; `docs/WEEKLY_CHECK.md` holds every row, image 24 the summary.

**Result:** **18 of the top 20 are buyers (90%, 95% range 70% to 97%): target met.** The random 20 hold 3 buyers (15%, range 5% to 36%). Both misses in the top 20 are sellers, NCS and a consultancy, the AI's known weakness; the registry flags one of them, and also two genuine buyers, which supports showing the warning beside a lead rather than removing the lead.

**Why:** the sealed test measured the AI over every ad (about 4 in 10 of its flags are buyers), but a founder only reads the top of a ranked list. This check measures what the user actually receives.

**Honest limits:** 20 ads give a wide range, and its lower end (70%) is below the 80% target, so this is "met as written", not "proven above 80%". One week, one labeller. The 40 labels stay apart from the sealed test set and change nothing in this evaluation.

**Alternatives considered:** labelling only the 20 (rejected: knowing every ad was the AI's pick invites going easy on them); counting UNSURE as half a buyer (rejected: frozen in advance as not a buyer, and none of the top 20 was unsure anyway); dropping companies the registry marks as sellers before cutting the top 20 (rejected in the design: the list is what the frozen models produce).

**Interview version:**
> "The sealed test said about 4 in 10 of the AI's leads are real, but a founder only reads the top 20 each Monday, so I measured that directly. I built the list exactly as designed in advance, mixed it with 20 random ads from the same week so I couldn't tell which was which, and labelled all 40 blind. 18 of the top 20 were real buyers, against 3 of the random 20, so the 80% target was met. I'm careful how I say it: with 20 ads the range runs from 70% to 97%, so it's met as written, not proven. Both misses were IT firms working for clients, the weakness I already knew about."

## Step 32: Evaluation E3, the findings and recommendations (31 Oct 2026)

**What:** the six questions frozen on 22 Oct, answered in SQL once the AI had labelled every posting. Eight analyses in `transform/analyses/` (`f1_keyword_noise`, `f1_blind_buyer_share`, `f2_buyers_by_industry`, `f2_buyers_by_system`, `f3_new_buyers_per_week`, `f4_government_buyers`, `f5_partner_candidates`, `f6_weekly_demand`); `analysis/findings.py` compiles them with dbt, runs them and writes `docs/FINDINGS.md`. The meaning of each, and six recommendations for a studio founder, are in `docs/EVALUATION.md`, E3. The collector's run log became a dbt source (`collector.runs`, two tests), so F6 can set the weekly counts beside the collection itself. Image 25.

**Main findings:** 39% of Singapore keyword postings come from sellers or hidden employers, and most of the rest mention a system the job uses rather than one being bought (F1). ERP has the most likely buyers; IT service management, supply chain, HR and data platforms the highest rates; CRM and commerce keywords mostly find users (F2). 88 to 193 new likely-buyer companies a week, more than a founder can contact (F3). Every agency hiring for systems also buys IT on GeBIZ (F4). The large integrators hire hardest for the same work: partner candidates (F5). Weekly swings follow Adzuna's board volume, not the market (F6).

**Two problems found while reading the results** (CLEANING_QUESTIONS Q66, Q67):
- The "Consultancy" hint, from ACRA division 70, also covers class 7010, regional head offices (48 companies, including Dyson and NUHS), which can be buyers. Recorded with a proposed fix; not applied, because the registry rules are part of the frozen comparison and the dashboard warning, so the change is a decision for the next version
- Weekly counts swing with the collection: 11 search terms until 3 October, the board nearly doubling in the week of 19 October, and the six-page cap leaving 1,395 ads uncollected that week. F6 therefore shows a board-relative index (100, 87, 107 over the comparable weeks)

**Why:** the evaluation's job is to say what the results mean for the user. Questions frozen in advance stop the findings from being chosen after seeing which ones look good.

**Alternatives considered:** answering in Python (rejected: SQL in `analyses/` uses the same tested tables as the dashboard and is versioned with the models); hand-correcting the partner list (rejected: the misclassification is reported instead, Q66); reading the week of 19 October as a surge in demand (rejected after the run log showed the board itself had nearly doubled).

**Interview version:**
> "For the findings I answered six questions I'd written down before looking, each as a SQL file run against the same tested tables the dashboard reads. The biggest lesson was about noise: 39% of keyword ads come from recruiters, vendors and consultancies, and most of the rest mention a system the person will use, not one being bought. I nearly reported a surge in demand in one week, then checked the collector's own log: Adzuna's whole board had doubled that week, so I added a control series and showed demand relative to it, which was flat. Reading the results also exposed a flaw in my registry rule: one industry code mixes consultancies with regional head offices. I logged it with a proposed fix rather than changing a frozen rule mid-evaluation."

## Step 33: Evaluation E4, limitations and next steps; Evaluation complete (31 Oct 2026)

**What:** `docs/EVALUATION.md`, E4: eleven limitations grouped by whether the project measures the right thing (hiring as a proxy for buying, "buyer" as a judgement, no way to see an ad close), whether the measurement is sound (one labeller, small samples, imperfect registry evidence, the AI's known weakness) and whether it holds beyond these ads and weeks (one source and country, six unevenly measured weeks, dependence on free services, public use pending Adzuna's permission). Then the next steps: Deployment, a version 2 judged only on fresh labels, and phase 3, validation against real outcomes from about January 2027. Evaluation is complete: three targets judged (two met, one missed), the fourth, the founder's shortlisting time, moved to Deployment.

**Why:** a result is only as useful as its stated limits. Grouping them by type shows which can be fixed with more work (sample sizes, the registry rule), which need time (trends, real outcomes) and which come with the data source (one board, 500 characters).

**Alternatives considered:** a flat list of caveats (rejected: harder to see which limitation affects which claim); fixing the cheap ones before closing the phase (rejected: each would change a frozen result; they go to version 2, judged on fresh labels).

**Interview version:**
> "To close the evaluation I wrote down what the project can't tell you, grouped the way researchers think about validity. The biggest one is that hiring is a proxy for buying: an ad shows a company staffing a system project, not that it will hire a studio. Then the measurement limits: one labeller, a test set with 14 buyers, registry evidence that's wrong in both directions sometimes. And the reach: one job board, one country, six weeks. Each limitation has a next step: a version 2 tested only on fresh labels, a repeated weekly check to narrow the range, and from January a check of whether flagged companies actually bought."

## Step 34: The dashboard's build files, and the head-office fix (31 Oct 2026)

**What:**
- **Q66 decided** (delegated by Abdelrahman): a new column `seller_hint`, the registry hint without ACRA class 7010 (head offices), drives the product's seller warning, the funnel and the market mart. The frozen `role_hint` is untouched, so the model comparison and the E3 tables stay reproducible. 50 companies lose a wrong warning, Dyson Operations and NUHS among them
- **The data product grows to eight files:** a system-family bridge (`posting_systems`), the funnel in long form (`funnel_steps`), a status row with the data date and credits (`status`), and two posting fields, `posted_ago` and `lead_rank_in_week`. The lead rank is the E2 list built in SQL; for the week of 19 Oct it gives the same 20 postings in the same order as the hand-checked list. The export writes list columns as text. 209 checks pass (198 before), including new ones on the bridge and the lead list
- **The Power BI files,** option B: `dashboard/hiresight_theme.json` (Fluent colours, Segoe UI, white cards with a soft shadow), `dashboard/power_query.m` (a `DataFolder` parameter and one `GetProductTable` function; seven one-line tables), `dashboard/measures.dax` (14 measures added at once through DAX query view) and `dashboard/BUILD_GUIDE.md`, every click with an answer key. `.pbix` files are git-ignored, since they hold a copy of the data

**Why:** the dashboard should only display. The rank, the recency text, the funnel steps and the "last refreshed" line are computed and tested once in the warehouse; the same function reads the files from the laptop now and from the web later, so going live changes one function and nothing else.

**Alternatives considered:** generating a whole Power BI project (PBIP) by hand (rejected: dozens of interlocking files Power BI could refuse to open, and nothing learnt by assembling it); seven separate file paths in Power Query (rejected: going live would mean editing seven queries); ranking leads in DAX (rejected: untested, and it would have to match E2 by luck rather than by test); changing `role_hint` itself (rejected: it would silently change frozen, published results).

**Interview version:**
> "Before building the dashboard I moved everything it needs into the warehouse: the weekly lead rank, written in SQL and checked to give exactly the 20 leads I'd validated by hand, plus a bridge table so one system-family filter works on every page. Power BI reads the files through one parameter and one function, so switching from my laptop to the live web address later is a one-function change. I also fixed a registry rule that warned users about regional head offices as if they were consultancies, but only in what users see; the frozen rule behind my published model comparison stays as it was."

## Step 35: The dashboard built, its pages written by code; Adzuna's permission; option B (1 Nov 2026)

**What:**
- **The model, by hand** (BUILD_GUIDE steps B to D): seven tables from the data product, two relationships, the measures pasted through DAX query view. Three name problems found on the way: `Status` is a reserved word in DAX and needs quotes, and two measures (`Postings`, `Credits`) clashed with column names, since Power BI compares names without case; renamed `All postings` and `Credit line`
- **The pages, by code:** clicking 47 visuals by hand proved too slow, and the report is saved in Power BI's text format (a project, `.pbip`, where every page and visual is a JSON file and the model is TMDL). `dashboard/build_report.py` writes the five pages; rerunning it after a change replaces them. Power BI must be closed while it runs. Step 34 had rejected generating the project by hand; the difference is that the model was built and checked in Power BI first, and only the pages are generated, starting from a project Power BI itself saved
- **Adzuna's written permission** received and recorded (`docs/ADZUNA_PERMISSION.md`): titles, company names, ad links and AI-derived insights may be shown publicly, with "Powered by Adzuna" displayed prominently and a link back. The credit changed from "Jobs by Adzuna" to "Powered by Adzuna" in the product models and in the safety test; every page shows it top right, linked to adzuna.sg
- **Option B:** the website will carry the navigation and embed one report page per website page, so the report has no sidebar (`DASHBOARD_PLAN.md`, decision 7)
- **Fixes found by checking against the answer key:**
  - The page opened on all weeks, where every lead is someone's #1. A `week_label` column ("Latest week" for the newest week) lets the week filter open on the latest week and stay right as weeks arrive
  - `New this week` read 141 instead of 67 once the filter used the label: its "earlier weeks" step kept the label filter. `REMOVEFILTERS ( Postings[week_label] )` lifts it
  - The lead table paired recruiters with other companies' postings. A table that mixes columns from two tables keeps only rows where its measure has a value, and `Seller warning` looked only at the company. It now returns blank when no posting of that company is in the row, and empty text when there is one but no warning
  - "A cyclic reference" on refresh, twice, from seven tables calling one shared Power Query function in parallel. Each table now has its own one-line query
  - Auto date/time removed (eight hidden date tables), dates shown as "31 Oct 2026", funnel step names shortened so they show whole, automatic chart subtitles off
- **Result:** the leads page matches the answer key for both weeks checked: 19 Oct, 301 companies, 193 new, Micron, Tech Data APAC, Cicor Group; 26 Oct, 141, 67, ST Engineering, Maritime and Port Authority, Land Transport Authority

**Why:** the pages are a product for business owners, so they must match the tested numbers exactly. Writing them as code makes every layout change a reviewed, repeatable edit instead of a set of clicks, and keeps the report in git as text, without the data.

**Alternatives considered:** finishing by hand from the guide (rejected after trying: slow, and every fix means clicking again); dropping Power BI for a website that reads the files directly (option C, kept for later); fixing the cross-join by moving the warning into a column (possible, but the measure fix keeps the design and teaches the rule).

**Seen, not yet acted on:** ST Engineering appears under two names in different weeks ("ST Engineering" with no industry, and SINGAPORE TECHNOLOGIES ENGINEERING LTD), and Land Transport Authority twice ("LTA Land Transport Authority"); the Maritime and Port Authority row carries an LTA job title; Michael Page and Temasek are labelled "Consultancy" from their registry class. Each becomes a cleaning question before any rule changes.

**Interview version:**
> "I built the model by hand so I understood every relationship and measure, then wrote the pages as code: Power BI can save a report as JSON files, so a Python script writes all five pages and I rerun it after every change. Checking against my answer key caught three real bugs. The best one: a table mixing company and posting columns cross-joins them and keeps whichever rows a measure has a value for, so my company-only warning measure was pairing recruiters with other firms' job ads. And when Adzuna gave written permission to go public, I changed the credit to their exact wording in the warehouse and made the safety test enforce it."

## Step 36: Live: the website, the daily publishing, and the stuck pipeline (2 Nov 2026)

**What:**
- **The website** (`site/`), option B: one page with four addresses (`/`, `/market`, `/partners`, `/about`), a Fluent sidebar that becomes a row of tabs on phones, "Powered by Adzuna" linked on every view, and one embedded report page per view. The other report pages load in the background after the first, so switching views is instant. Until the report link existed, each view showed "The live report is on its way" instead of a broken frame
- **Daily publishing:** `pipeline/publish_site.py` assembles the site with the seven data files the report reads (`signal_funnel` stays private) and refuses to publish if any posting lacks the Adzuna credit or its ad link. A last step in GitHub Actions deploys it to Cloudflare Pages after every run, only if every test passed. First deploy 2 Nov 2026: **https://hiresight.pages.dev**. The data files carry `noindex` and a 10-minute cache
- **The report reads the website:** the model's folder parameter became `DataUrl` (`https://hiresight.pages.dev/data/`), and each table reads `Parquet.Document(Web.Contents(DataUrl, [RelativePath = "postings.parquet"]))`. A refresh in Desktop gave the answer key unchanged (26 Oct: 141, 67, ST Engineering first)
- **Published:** Power BI service, My workspace, anonymous web credentials, scheduled refresh at 08:00 and 16:00 Singapore time, Publish to web link in `site/assets/config.js`. Each website view opens its own report page through the link's `pageName` parameter (checked: Market opens on "2 of 4")
- **Two deploy fixes:** Cloudflare's tidy addresses turned the rewrite `/market /index.html 200` into a redirect to the home page; rewriting to `/` instead works. The report frame first left 36px under the page for Power BI's bar, which was too little: its zoom row and page bar take 56 to 72px, so it now leaves 72
- **The stuck pipeline** (found from GitHub's failure email): three runs failed from 1 Nov. Collection succeeded every time, so no Adzuna day was lost, but no predictions or export were saved. Cause: the first run of a month downloads ACRA and GeBIZ again, which rewrites the committed manifest `data/external/downloads.csv`; nothing committed it, so the step that saves predictions could not pull, and the failed job also never saved the download cache, so every later run repeated it. One run also failed on a connection reset from data.gov.sg. Fix: the manifest is committed with the predictions, the pull uses `--autostash`, and the downloader retries dropped connections. The AI labels from the failed runs were lost and are redone within the free daily allowance
- **Run times corrected:** GitHub starts scheduled runs about six hours late; over the last week they began around 14:00 and 00:00 Singapore time, not 08:30 and 18:00. The refresh times were chosen from the real times

**Why:** the end goal is a free, live tool. Every piece of the route is free (GitHub Actions, Cloudflare Pages, Power BI Publish to web), needs no gateway or laptop, and the only data made public is what Adzuna's permission covers.

**Alternatives considered:** Power BI's own navigation inside one embed (option A, rejected in step 35); hosting the data files in the repository (rejected: the repository is private and holds raw ads); a fixed time delay instead of the scheduled refresh (not needed: the service refreshes from a fixed address).

**Limits:** Publish to web makes the report public to anyone with the link, which is intended here; the report's own page arrows still let a visitor move between pages inside the frame; the pipeline fix is proven only when the next run passes.

**Interview version:**
> "Going live meant three moves: GitHub Actions publishes the website and seven data files to Cloudflare Pages after every tested run, Power BI's cloud refreshes from those files twice a day, and the website embeds one report page per view. The interesting part was a failure email the day after the month changed: collection was fine, but the monthly registry download rewrote a committed manifest file, nothing committed it, so the step saving the AI's predictions couldn't pull, and because the job failed, the cache was never saved and every run repeated the same failure. I fixed the cause, not the symptom, and kept a record that no data was lost."

## Step 37: The website treated as a website: UX pass (2 Nov 2026)

**What:** a review of the live site against the ui-ux-pro-max guidelines, then these changes (`site/`):
- **Collapsible sidebar:** a button (and the `[` key) folds it to a 64px rail of icons with tooltips, so navigation stays one click away while the report gets about 185px wider. The choice is remembered; with no saved choice, screens under 1100px start folded. The layout switches in one step instead of animating the width, because every width change makes Power BI redraw the report
- **Icons beside each page name**, one 20px outline set drawn inline, no emoji
- **Power BI's bar hidden:** free Publish to web has no setting to remove Microsoft's page bar and zoom row, so the frame is made 72px taller than the page and its window is cut just above them. Measured first: with more spare room Power BI switches to fitting the page by height and cuts the footer, so the room must be exact. A scrollbar-wide gap Power BI leaves on the right on some systems is hidden by giving the frame Power BI's own page colour (#FAFAFA), rather than stretching the frame, which could crop "Powered by Adzuna" on a Mac. Power BI is credited in plain text on About
- **Full screen inside the site** replaces the link that left for Power BI (it failed in Safari): an overlay that fills the window, plus the browser's own full screen where allowed (not on iPhone). Esc or "Exit full screen" closes it and returns focus to the button. "Open in Power BI" stays as a secondary link
- **Loading, slow and retry states:** "Loading the report..." with a thin moving bar; after 20 seconds, "taking longer than usual" with Try again
- **A page-not-found view** for unknown addresses, instead of silently showing the leads
- **Phones:** tabs 44px tall, body text 16px, no sideways scrolling; `100dvh` so phone browser bars do not cut the sidebar; link preview tags for sharing; no external font request
- **Checked** with Playwright driving Edge on the preview branch: collapse, remembered choice, `[`, full screen, Esc, focus return, page not found, tablet default, phone sizes

**Why:** the users are business owners opening a website, not Power BI users. The report should read as part of the site, and the site should behave like one: remembered preferences, deep links, a back button that works, honest loading states.

**Alternatives considered:** hiding the sidebar completely (rejected: navigation should stay reachable); stretching the frame to cover the scrollbar gap (rejected: system-dependent, could crop the Adzuna credit); a dark theme (rejected: the embedded report is light, and a dark frame around it looks broken).

**Interview version:**
> "I treated the dashboard site as a website, not a frame for Power BI. The sidebar folds to an icon rail and remembers the choice, full screen happens inside the site instead of sending people to Power BI, and loading and error states are honest. The fiddly part was hiding Microsoft's bar on a free embed: I measured how Power BI lays out the page at different frame heights, found that too much spare room makes it shrink the page, and settled on an exact window that cuts just above the bar."

## Step 38: First week live: a false alarm, a thin week, and four company fixes (4 Nov 2026)

**What:**
- **The pipeline proved itself:** three runs passed after step 36's fix (2 and 3 Nov), the first saving the ACRA manifest with 638 AI labels; the website and the Power BI report both moved to data through 3 Nov on their own
- **Volume warning (Q68):** every run warned about 30 Sep, a day that ran 12 searches before the list grew to 39. The test now asks what a failed run would show: fewer terms than the day before, or under a third of the 14 previous days with the same search list. It flags nothing real, and catches two invented bad days
- **Thin week (dashboard decision 9):** the leads title now says "so far in the week of 2 Nov 2026 (2 of 7 days)" while the newest week is filling. In the model files; it reaches the public report when the report is next published from Power BI Desktop
- **Four company questions (Q69 to Q72), checked, then applied on Abdelrahman's decision:**
  - ST Engineering's brand joined its registered parent (an alias, not a registry override, so they are one company)
  - Agencies posted with their Careers@Gov code in front ("LTA Land Transport Authority") join their plain name, and a dangling "of" is dropped, only when the shorter name is itself a company of two words or more
  - Government titles carry the hiring agency's code ("[Lta-Dpo] ..."), and Adzuna listed 56 LTA ads and 15 PUB ads under the Maritime and Port Authority: a seed of codes now decides the employer, Adzuna's name kept beside it. PUB gained its GeBIZ record
  - Michael Page's warning reads "Recruitment agency", Temasek's is removed, in `seller_hint` only
- **A false-merge check that paid off:** before committing, every spelling the new code rule moved was listed. The first version had merged "DXC Technology", "FTI Consulting" and "GE HealthCare" into companies literally called "Technology", "Consulting" and "Healthcare". The two-word condition removed all of them; the 26 remaining moves were read by eye
- **Result:** dbt 218 of 218, no warnings. On the leads page for the week of 26 Oct, the same LTA job no longer fills ranks 2, 3 and 4 under three names

**Why:** the leads list is the product. A duplicate company or a mislabelled agency is the first thing a business owner would notice, and it costs trust in every other row.

**Alternatives considered:** fuzzy matching for the agency names (rejected in step 13 and again here: similar names are not the same company); fixing Adzuna's company names in the raw files (rejected: raw data is immutable; the correction lives in staging, with the original kept); a registry override for ST Engineering (rejected: two companies sharing one UEN).

**Interview version:**
> "In the first week live, I went through what a visitor would see. One government job filled three of the top four leads, because Adzuna had listed it under the wrong agency and two spellings of the right one. The fix was a small table of agency codes, since government job titles start with the hiring agency's code, plus a rule for names with the code in front. The part I'm proudest of is the check before committing: I listed every spelling the rule moved, and found it had merged DXC Technology into a company literally called Technology. One extra condition fixed it, and I kept the mistake in the log."

## Step 39: The public repository, the final report, and the portfolio (29 Nov 2026)

**What:**
- **Two failed runs explained:** on 24 and 25 Nov a dashboard test stopped the run because Cloudflare retired the AI model (Qwen3 30B) on 20 Nov. Since then the AI labels nothing (3,256 postings waiting on 29 Nov) while the text model keeps scoring every ad, so the newest weeks show no AI picks. Recorded as a limitation; replacing the model is the next step
- **Security audit of this private repository:** every file in all 232 commits (4,258 objects) searched for the real values of the Adzuna key, the Cloudflare token and the GitHub token, not just for key shapes. None was ever committed. The only match was the Adzuna App ID inside Adzuna's own ad links (`utm_source`), which is Adzuna's tracking for the link back, not a secret
- **`tools/make_public.py`:** builds the public repository from an allow-list of paths, adds the public README, `.gitignore`, `.gitattributes` and an MIT licence for the code from `tools/public/`, then checks every text file for the secret values, key shapes, any 50 characters of any of 25,431 ad descriptions, private words (kept in a private list) and dashes. It refuses to finish on any hit. First run: only two dashes, in a line of code that removes dashes; now written as escape codes
- **Kept private:** raw ads, the label files and AI answers (they hold ad text), the Adzuna samples, the job-search planning notes, the AI working notes and the practice folder. 299 of 2,675 tracked files are public
- **`docs/REPORT.md`, the final report,** written from the logs: summary, business problem, data, preparation, modelling, evaluation, findings, deployment, limitations and next steps, with every figure from the evaluation documents or today's rebuild (dbt 218 of 218)
- **Public repository `hiresight`,** created with a fresh history so no past commit can carry old data, GitHub Actions switched off there (the workflow needs keys only the private repository has), topics and the live link set
- **Portfolio:** Hiresight added first under Featured Work, in the same format as the other projects, with a row in the "At a glance" table, and a "Latest project" line on the profile page

**Why:** the project's end goal is a public, open-source tool, and a portfolio piece only counts if people can read it. Publishing raw Adzuna data would break the terms the permission rests on, so the public copy has to be provably clean, not clean by care.

**Alternatives considered:** making this repository public after deleting private files (rejected: the history would still hold every raw ad and label); rewriting history with a filter tool (rejected: easy to miss a file, and the private history is worth keeping intact); a deny-list of private files (rejected: one forgotten new file leaks; an allow-list fails safe).

**Interview version:**
> "To publish the project I could not just flip the repository to public: its history holds every raw ad, and Adzuna's terms keep those private. So I wrote a script that builds a separate public repository from an allow-list of files and then scans the result for the real values of my keys and for any 50 characters copied from any of 25,000 ad descriptions. It refuses to finish if it finds anything. Before that I searched every object in all 232 commits for the keys themselves; none had ever been committed."
