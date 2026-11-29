# Data Preparation Plan

**CRISP-DM phase 3.** Turn the raw data we now understand into clean, joined, tested tables ready for analysis.

Data Understanding told us exactly what is wrong with the data. Preparation fixes those specific problems, and nothing more.

---

## 1. Objectives

| # | Objective | Fixes this, found in Data Understanding | Done when |
|---|---|---|---|
| **P1** | One clean row per ad | 49% duplicate rows from the overlapping collection window | Row count equals distinct ad ids; a test enforces it |
| **P2** | Each ad keeps every search term that matched it, without double counting | 28% of ads match more than one term | A separate ad-to-term table; per-term counts reconcile with the profile |
| **P3** | Clean, safe text | HTML fragments, truncation markers, recruiters' emails and phone numbers in ad text | No HTML tags or contact details remain; a test checks for them |
| **P4** | One record per real company | 1,817 name variants, including cases text matching cannot fix (OCBC vs OCBC Bank) | Variants clustered, matched to the official ACRA register where possible, match rate measured and reported |
| **P5** | External data joined in | Company type and age unknown; no record of who actually bought | ACRA and GeBIZ loaded and linked by company |
| **P6** | Labels attached | The 300 labelled ads sit in CSV files outside any model | Labels joined to the ads they describe, independent and adjudicated sets kept separate |
| **P7** | An analysis-ready model | Nothing is yet shaped for questions like "which sectors are buying ERP this month" | A star schema with tested keys |
| **P8** | Every step measured | Cleaning is usually invisible | A cleaning log: each step, why, and rows affected |
| **P9** | Stays fresh by itself | The collector adds data every day | Transformations rerun automatically after every collection |
| **P10** | Reposts counted once | A company often reposts the same role under a new ad id, which deduplication by id cannot catch, so demand would be overstated | Ads from the same company with the same normalised title within 30 days grouped as one posting; repost rate measured |
| **P11** | Location tagged, nothing excluded | Some ads are for roles abroad (a French internship, "Bangkok based" roles). These are still buying signals: software and AI systems can be delivered to a company in any country, so a buyer in Bangkok is a valid lead | Every ad tagged with a job location country, derived from the location field and phrases such as "Bangkok based". No ad excluded for its location |
| **P12** | Dates in local time | Adzuna timestamps are UTC, so an ad posted at 7am Singapore time lands on the previous day | Every date converted to Singapore time before grouping by day |
| **P13** | Useful derived fields | Raw ads carry no notion of system family, seniority, whether an ad is still live, or company size | System family, seniority band, first and last seen dates, an active flag, a truncation flag, and an estimated company size band |
| **P14** | Problems caught at the source | Adzuna could change its format, or a collection day could silently return nothing | Source checks: expected fields present, no collection gap, daily volume within a normal range |

**These five were added on 13 Oct 2026** after reviewing the first nine against CRISP-DM's Data Preparation tasks and common industry practice.

### Coverage against CRISP-DM's five Data Preparation tasks

| CRISP-DM task | Meaning | Covered by |
|---|---|---|
| Select data | Decide what is in scope | P11 (scope is global, location is tagged rather than filtered) |
| Clean data | Fix errors, duplicates and noise | P1, P3, P10, P12 |
| Construct data | Derive new fields | P2, P13 |
| Integrate data | Join sources together | P4, P5, P6 |
| Format data | Shape it for the next step | P7, P9 |
| (Industry addition) Quality assurance | Tests, monitoring, measured steps | P8, P14 |

## 2. Architecture

```
   COLLECT (done)              PREPARE (this phase)                          ANALYSE (later)
 ┌────────────────┐   ┌──────────────────────────────────────────────┐   ┌──────────────────┐
 │ Adzuna API     │   │  BRONZE          SILVER            GOLD       │   │ Dashboard        │
 │ (daily, GitHub │──▶│  raw files  ──▶  cleaned,     ──▶  star       │──▶│ Analysis notebook│
 │  Actions)      │   │  as received     deduplicated,     schema     │   │ Weekly brief     │
 │ ACRA register  │   │  (never edited)  standardised      (facts +   │   └──────────────────┘
 │ GeBIZ awards   │   │                  companies         dimensions)│
 └────────────────┘   └──────────────────────────────────────────────┘
                              all SQL, version controlled, tested
```

This is the **medallion architecture**, the standard way modern data teams layer a warehouse, and the exact phrase used in the TIME dotCom job description in our Malaysian sample ("medallion architecture, bronze, silver and gold layers").

| Layer | Holds | In this project |
|---|---|---|
| **Bronze** | Data exactly as it arrived | `data/raw/`, already built |
| **Silver** | Cleaned, deduplicated, standardised, one row per real thing | Ads, companies, terms, labels |
| **Gold** | Shaped for questions: facts and dimensions | The star schema the dashboard reads |

## 3. The gold model

```
                       dim_date
                          │
 dim_company ──── fact_job_ad ──── dim_search_term
     │                 │        (via bridge_ad_term,
     │            fact_label      because one ad can
     │                            match many terms)
 fact_tender_award
   (GeBIZ)
```

Rendered diagram (GitHub draws this automatically):

```mermaid
erDiagram
    fact_job_ad ||--o{ bridge_ad_term : "matched"
    dim_search_term ||--o{ bridge_ad_term : "term"
    dim_company ||--o{ fact_job_ad : "posted"
    dim_date ||--o{ fact_job_ad : "posted on"
    fact_job_ad ||--o| fact_label : "labelled as"
    dim_company ||--o{ fact_tender_award : "won or bought"

    fact_job_ad {
        bigint ad_id PK
        int company_key FK
        date posted_date FK
        text title
        text description_clean
        date first_seen
        date last_seen
        text adzuna_url
    }
    dim_company {
        int company_key PK
        text company_name
        text uen
        text entity_type
        date registered_on
        text size_band
    }
    dim_search_term {
        text term PK
        text system_family
    }
    bridge_ad_term {
        bigint ad_id FK
        text term FK
    }
    dim_date {
        date date_key PK
        int week
        int month
        text weekday
    }
    fact_label {
        bigint ad_id FK
        text label
        text labeller
        text label_set
    }
    fact_tender_award {
        text tender_no PK
        int company_key FK
        text agency
        decimal awarded_amount
        date award_date
    }
```

| Table | Grain, meaning one row per |
|---|---|
| `fact_job_ad` | Unique job ad |
| `bridge_ad_term` | Ad and search term pair |
| `fact_label` | Labelled ad, with labeller and set |
| `fact_tender_award` | Government contract award |
| `dim_company` | Resolved company, with ACRA details where matched |
| `dim_search_term` | Search term and its system family (ERP, CRM, HR, data...) |
| `dim_date` | Calendar day |

**Why a star schema and not an OLAP cube.** The concept is identical to the SSAS cube built for the Fusion Bikes project: facts surrounded by dimensions. What changed is the implementation. Cubes pre-calculated aggregations because storage and computation were expensive. Modern columnar warehouses answer those queries directly from star-schema tables in milliseconds, and BI tools such as Power BI build their own model on top. So the skill carries over completely; the separate cube server does not.

## 4. Tools, and why each one

| Tool | Role | Why this rather than something else |
|---|---|---|
| **DuckDB** | The warehouse | Runs locally as a single file, free with no expiry, very fast on this volume, and reads our gzipped JSON files directly with no loading code |
| **dbt** | The transformations, written as SQL files | Industry standard for the T in ELT, and named in 5 of the 21 Malaysian JDs, concentrated in the better roles. Gives version control, dependency order, documentation and data tests |
| **SQL** | Almost all the logic | What analysts are hired for: 90% of the Malaysian JDs |
| **Python** | Only what SQL is bad at: fuzzy company matching, downloading ACRA and GeBIZ | Kept to the minimum, so the pipeline reads as an analyst's work |
| **Jupyter** | Exploration, checking results, and later the analysis story | Not for the pipeline itself (see below) |
| **GitHub Actions** | Runs the transformations after each collection | Already scheduling collection |

**Why not BigQuery.** BigQuery is Google's paid cloud warehouse, with a free allowance. Its free sandbox deletes tables after 60 days unless billing is enabled, it is not open source, and it would tie a free public tool to a paid Google account. DuckDB is open source (MIT licence), costs nothing, and can also run **inside a web browser** (DuckDB-WASM), which is what makes a free live website possible. BigQuery is therefore dropped from this project.

**Why the pipeline is not a notebook.** Notebooks are excellent for exploring and explaining, and poor for pipelines:

- Cells can run in any order, so the result depends on what someone happened to click
- Hidden state survives between cells, so a notebook can work on one machine and fail on another
- They are hard to review in version control, hard to test, and awkward to schedule

So the industry pattern is: **transformations in version-controlled SQL with tests, notebooks for exploration and for telling the story.** This project uses both, each for its own job, which is itself worth showing.

## 5. How "live" works after this phase

Data Preparation never calls the API. The collector already does that every morning into the bronze layer. Preparation reads from bronze.

After each collection the transformations run again, so the gold tables are always as fresh as the last collection. One workflow, two steps: collect, then transform.

**Full rebuild first, incremental later.** At around 10,000 ads a full rebuild takes seconds, so every run rebuilds everything from bronze. That is simpler and impossible to get out of sync. **Incremental processing**, where only new days are processed, is added only when volume makes a full rebuild slow. Adding it earlier would be complexity with no benefit.

## 6. Order of work

Each step is built, run, and its result shown before moving on.

| Step | Work | Main output |
|---|---|---|
| **DP1** | Set up DuckDB and dbt, pinned versions, project skeleton in `transform/` | `requirements.txt`, `dbt debug` passing |
| **DP2** | Bronze: expose every raw file to SQL as one table; source checks for missing fields, collection gaps and abnormal volume (P14) | `bronze_ads` view, source tests |
| **DP3** | Silver, ads: flatten, deduplicate by id, convert to Singapore time (P12), clean text, remove contact details, tag each ad's job location country (P11), record every matched term | `stg_job_ads`, `bridge_ad_term` |
| **DP4** | Silver, reposts and derived fields: group reposts (P10); derive system family, seniority, markets named in the title, recency (P13). *Changed 18 Oct: the planned first/last seen dates and active flag were replaced by recency, because the collector only fetches ads in their first two days and so never sees whether an ad is still open. The truncation flag was built in DP3.* | Repost rate measured, enriched ads |
| **DP5** | Silver, companies: normalise names and cluster variants | Collapse rate measured, hard cases listed |
| **DP6** | Integrate: download ACRA and GeBIZ, match companies to the register, estimate a size band (P13). *Changed 19 Oct: no size band, because ACRA officer counts do not track company size and auditors are listed for only 834 entities; company type, years registered and hiring volume are kept as facts instead. GeBIZ ends March 2026, so it identifies buyers and sellers now and tests ads against purchases only after its April 2027 update.* | **Match rate**, unmatched list for review |
| **DP7** | Labels: load the labelled sets with their provenance, independent and adjudicated kept apart | `fact_label` |
| **DP8** | Gold: build the star schema. *Built 19 Oct with changes from the design in section 3: recency instead of first and last seen, no size band, a posting id for reposts, buyer and supplier keys on awards (a role-playing dimension), an unknown company member, and a Singapore-only market mart. See BUILD_LOG step 16.* | Facts and dimensions, a business question answered in one query |
| **DP9** | Tests, documentation and the cleaning log; then automate and export the public data product | All tests passing, lineage graph, row counts per step, morning job running end to end |

## 7. Documentation this phase will produce

- `BUILD_LOG.md` entries for each step
- Learning notes, expected: **the modern data pipeline** (ELT, medallion, dbt, tests), **entity resolution** (company matching), and **star schemas**
- A cleaning log with row counts, which becomes a section of the final write-up

## 8. Decisions taken in this plan

| Decision | Alternatives | Reason |
|---|---|---|
| DuckDB as the warehouse | BigQuery now; PostgreSQL | Free, no expiry, zero setup, reads raw files directly; BigQuery later via the same dbt models |
| dbt for transformations | Pandas scripts; a notebook | Industry standard, testable, documented, version controlled |
| Star schema | OLAP cube; one wide table | Modern equivalent of the cube; a wide table hides the many-to-many ad-to-term relationship |
| Notebooks for exploration only | Notebook as pipeline | Order-dependence, hidden state, hard to test and schedule |
| Medallion layering | Cleaning in one step | Each layer is inspectable, and bronze stays untouched |

---

## 9. Built to go live (added 8 Oct 2026)

**The end goal is a free, open-source, live web tool** that business owners and business developers can use, not only a portfolio analysis. Every choice in this phase is made so the same pipeline later feeds that website, at no cost.

### The full flow once live

```
06:00  GitHub Actions wakes up
  1. COLLECT    call Adzuna, save raw files                (bronze)       done
  2. TRANSFORM  dbt runs the SQL cleaning steps in DuckDB  (silver, gold)  this phase
  3. TEST       data tests run; on failure, stop and email, publish nothing
  4. PUBLISH    export a small public dataset (Parquet)
  5. DEPLOY     the static website rebuilds with the new file
Users open the site: their browser loads the file and queries it with DuckDB-WASM. No server, no database bill.
```

### Free stack

| Job | Tool | Cost and licence |
|---|---|---|
| Scheduling and compute | GitHub Actions | Free: unlimited minutes for public repositories, 2,000 a month for private |
| Warehouse | DuckDB | Free, open source (MIT) |
| Transformations | dbt Core with the dbt-duckdb adapter | Free, open source (Apache 2.0). The paid dbt Cloud is not needed |
| Website | Static site, framework decided later (Next.js static export or Evidence.dev) | Free hosting on GitHub Pages or Cloudflare Pages |
| Querying in the browser | DuckDB-WASM | Free, open source |

### Constraints this creates, decided now

1. **Code and data are separated.** The code becomes a public, open-source repository. Raw Adzuna data stays private, because Adzuna's terms do not allow republishing it. The website only receives the published output.
2. **The published output is a deliberate "data product".** Company-level results, with every ad shown carrying the required "Jobs by Adzuna" attribution and a link to the original ad, as Adzuna's API terms require. No recruiter contact details, no full raw text.
3. **Adzuna is asked before public launch.** The registration is personal research. A public tool used by businesses is a different use, so written confirmation is requested before going live.
4. **The website never calls Adzuna.** Thousands of visitors cannot share a 250-call daily allowance. Visitors read the pre-built file; only the scheduled job talks to the API.
5. **Classification must be free to run every day.** Any model used later has to cost nothing or close to nothing at about 300 ads a day, which favours rules, a small open model, or a free API tier. Decided in the Modelling phase.
6. **Output format is Parquet**, a compact columnar file that both DuckDB and DuckDB-WASM read directly.

---

## 10. Classification approach (decided 8 Oct 2026)

**An LLM through a free API is the primary classifier**, because connecting a data pipeline to a controlled LLM is the skill that links the analyst, AI engineer and software engineer sides of the project.

It is still **measured against two cheaper alternatives** on the gold set, and the comparison is documented, because choosing the cheapest option that meets the target is itself a business skill:

| Option | What it is | Role in the system |
|---|---|---|
| Rules | Company-name patterns, phrases such as "our client", known vendor lists | Baseline, and part of the fallback |
| Own model | TF-IDF and logistic regression trained on the labelled set | Fallback when the LLM is unavailable |
| LLM, free tier | Open or hosted model through an API, structured output, versioned prompt | Primary classifier |

**Design rules for running an LLM for free, permanently:**

1. **Classify each ad once.** New ads only, after deduplication, so daily calls stay far below the raw volume.
2. **Cache every result**, keyed by ad id and prompt version.
3. **Degrade gracefully.** When the free limit is reached or the API fails, fall back to the own model and mark those rows, so the system keeps running.
4. **Provider-agnostic wrapper**, so the model can be swapped without touching the pipeline.
5. **Structured output** validated against a fixed schema; malformed answers are retried, then sent to the fallback.
6. **Evaluated, not trusted.** Precision and recall on the gold set for every prompt version, as in the earlier labelling work.
7. **Terms checked** before use: free tiers sometimes allow the provider to train on inputs. Job ads are public, but this is verified per provider.

Provider chosen in the Modelling phase, after checking current free limits.

---

## 11. Hosting and dashboard decisions (13 Oct 2026)

### One platform: Cloudflare, free tier

| Need | Cloudflare service | Free allowance |
|---|---|---|
| The website | Pages | 500 builds a month |
| The published data file | R2 storage | 10 GB, unlimited bandwidth with no egress fees |
| Server-side functions (Check an Ad calling the LLM) | Workers | 100,000 requests a day |
| A database, only if user features are added later | D1 | 5 GB, 5 million rows read a day |

Supabase is not needed. **No database is needed at launch**: the Radar and Market Trends only read the published Parquet file in R2, which visitors' browsers query with DuckDB-WASM. D1 is held in reserve for features that store user data, such as saved lists.

### Dashboard tool: decided by one test

Power BI can be embedded in a public website for free through **Publish to web**, from My Workspace on a free licence. Viewers need no account, and a free licence allows scheduled refresh up to 8 times a day. It can refresh from the published file in R2 through a public URL, with no gateway.

It only works if all of the following hold:

1. A **work or school** Microsoft account (personal email addresses cannot use the Power BI service)
2. The organisation's administrator has **enabled Publish to web**, which many universities disable
3. The account **will last**, since an embedded report disappears if the account is closed
4. The report and its data are acceptable as **fully public**, which they are, since the published data product is public anyway

**Decision rule:**

- Publish to web works on an account that will last → **Power BI**, embedded, refreshing from R2. No server needed
- It does not → **Apache Superset** on an Oracle Cloud Always Free server, embedded with guest tokens

Either way the data path is the same: GitHub Actions publishes to R2, and the dashboard reads from R2. So this choice does not affect Data Preparation and can be made at any point before Deployment.

### Test result (13 Oct 2026)

Tested with the APU student account, using an imported-data report (a live-connection report would have failed for an unrelated reason, since Publish to web does not support live connections to Analysis Services).

| Condition | Result |
|---|---|
| 1. Work or school account | ✅ The APU account signs in to the Power BI service and can upload reports |
| 2. Publish to web enabled | ✅ The tenant allows it; an embed code was created |
| 3. Account will last | ✅ APU confirmed graduate accounts are retained, not deleted |
| 4. Data acceptable as public | ✅ By design |

The published link opened in a private browser window with no sign-in, and the report was fully interactive: cross-filtering by clicking a bar updated every card. **Decision: Power BI is the dashboard tool**, all four conditions met. Apache Superset is the fallback if the account ever becomes unavailable. The test embed code was deleted after the test.

**Rule added by this test:** Publish to web exposes *the entire semantic model*, not only what the charts display. Only the public data product may ever be loaded into the Power BI model: company-level results, Adzuna-credited ads with links, no contact details, no raw text.

---

## 12. Project layout after this phase

```
buyer-radar/
├── data/raw/          bronze: raw files, never edited
├── data/external/     ACRA register and GeBIZ awards, downloaded
├── transform/         the dbt project: the recipes, not the data
│   ├── models/
│   │   ├── bronze/    one view exposing every raw file
│   │   ├── silver/    cleaning, deduplication, companies
│   │   └── gold/      the star schema
│   ├── tests/         custom checks
│   └── dbt_project.yml
├── pipeline/          the Python steps SQL is poor at: company matching, downloads
└── warehouse.duckdb   the actual data, rebuilt every run, never committed
```

The folder is called `transform/` rather than `warehouse/` on purpose. The dbt project holds **instructions**. The warehouse is the **data** those instructions build, which lives in `warehouse.duckdb`.

---

## 13. Scope: buyers anywhere, data from one market (decided 13 Oct 2026)

**The product looks for buyers in any country.** Software, digitalisation and AI systems can be delivered remotely, so a company hiring for an ERP lead in Bangkok is as valid a lead as one in Singapore. Adzuna Singapore is the data source because it is the free, licensed source available, not because the product is limited to Singapore.

**What this changes:** location is a **field to filter on**, not a reason to exclude. The Radar shows every buyer found, with its location.

**The honest limit that remains:** the data only contains ads that appear on Adzuna's **Singapore** board. So:

- **Listing a buyer is valid anywhere.** If a Bangkok company appears, it is a real signal about that company.
- **Market statistics are only valid for Singapore.** The data says nothing reliable about Thailand's market as a whole, because only a tiny, unrepresentative slice of Thai ads ever appears on a Singapore board. Market Trends must be labelled as Singapore-market trends.

### How it is implemented

| Step | Rule |
|---|---|
| DP3, silver | **Nothing is removed.** Every ad gets a `job_country` field and an `is_singapore` flag |
| DP8, gold | Two separate outputs read from the same ads |
| Radar output | **All countries.** Every buyer lead, with its location |
| Market Trends output | **Singapore only.** Filtered on `is_singapore`, so no other country ever appears in a market statistic |
| DP9, tests | A test fails the build if any non-Singapore row reaches the Market Trends output |

Non-Singapore ads therefore stay in the data and in the Radar, and are simply never counted in market statistics.

Adding more country boards from Adzuna's 19 supported countries is a natural future extension, quota permitting. That would give real market statistics for those countries too.
