# Data Source Feasibility Check

**Tested:** 21 September 2026. Every endpoint below was actually called, not read about.

---

## Verdict table

| Source | Status | Key needed | Live? | Verdict |
|---|---|---|---|---|
| **data.gov.my Data Catalogue API** | ✅ Working | No | Yes | **Use it.** 275 datasets, clean JSON |
| **PriceCatcher (retail prices)** | ✅ Working | No | **Updated daily** | **The find.** See below |
| **OpenDOSM** | ✅ Working | No | Monthly | Official statistics, CPI back to 1980 |
| **FPX daily payments** (`trnsc_daily_fpx`) | ✅ Working | No | **Yesterday's data** | Real daily economic pulse |
| Weather forecast API | ✅ Working | No | Yes | Useful as a demand covariate |
| GTFS realtime (transport) | ✅ Working | No | Yes | Genuine realtime feed |
| GitHub API | ✅ Working | No | Yes | Fine for tech signals |
| **MyProcurement** (gov tenders) | ❌ **Down** | No | Unknown | Times out from outside Malaysia **and** from inside it (tested by Abdelrahman, ERR_TIMED_OUT). The site is down, not geo-blocked. Retry later, do not plan on it |
| ePerolehan | ❌ HTTP 403 | Yes (supplier acct) | n/a | Blocked |
| **Adzuna job API** | ✅ **Working for Singapore** | Yes (free) | Yes | No Malaysia, but Singapore passes the data check. See the probe section at the end |
| Jooble API | ❌ Cloudflare 403 | Yes | n/a | Blocked to automation |
| LinkedIn job postings | ⚠️ Manual only | No | Yes | Works by hand. Running it daily on a schedule breaks their terms and will get blocked |
| MDEC grant recipient lists | ❌ Not found | n/a | n/a | Programmes are published, recipients are not |

---

## The find: PriceCatcher

Malaysian government retail price collection. Free, no key, no terms problem.

**Confirmed by direct download and inspection:**

```
pricecatcher_2026-08.parquet     1,933,285 rows   (one month)
  columns: date, premise_code, item_code, price
  date range 2026-08-01 to 2026-08-30  (daily granularity)
  2,140 premises reporting, 342 items priced, prices RM0.02 to RM1,899

lookup_premise.parquet           3,916 premises
  columns: premise_code, premise, address, premise_type, state, district
  180 Hypermarket · 885 Supermarket · 917 Pasar Mini · 620 Kedai Runcit
  338 Pasar Basah · plus restaurants
  17 states, 178 districts

lookup_item.parquet              797 items
  columns: item_code, item, unit, item_group, item_category
  categories: LAUK, MINUMAN, SAYUR-SAYURAN, BAHAN LAUT, MINYAK DAN LEMAK, DAGING
```

**It is already a star schema.** One fact table, two conformed dimensions. That is the exact shape Abdelrahman built by hand for Fusion Bikes.

**History and freshness:**

- Continuous monthly files from **2022-01 through 2026-09**, roughly 57 months
- At about 1.9M rows per month that is **over 100 million rows** available
- The current month file (`2026-09`) was **last modified 20 Sep 2026 12:00 GMT**, one day before this check, and is partial at 1.26MB against a full month's 2.2MB

That last point is the important one. **The file grows daily.** A pipeline scheduled each morning genuinely picks up new data. This is live data from a legitimately open source, with no key and no terms-of-service risk.

**Endpoints:**

```
https://storage.data.gov.my/pricecatcher/pricecatcher_YYYY-MM.parquet
https://storage.data.gov.my/pricecatcher/lookup_premise.parquet
https://storage.data.gov.my/pricecatcher/lookup_item.parquet
https://api.data.gov.my/data-catalogue/?id=<dataset_id>&limit=N
```

---

## Other data.gov.my datasets worth knowing about

Picked from the 275 for business relevance.

| Dataset ID | What it is | Cadence |
|---|---|---|
| `trnsc_daily_fpx`, `trnsc_daily_jompay`, `trnsc_daily_directdebit` | E-payment volume and value, split B2B/B2C | **Daily** |
| `exchangerates_daily_0900` and 3 other times | FX rates | **Daily** |
| `ridership_ktmb_daily`, `ridership_od_rapidrail_daily` | Public transport ridership | **Daily** |
| `lfs_month`, `lfs_month_youth`, `lfs_qtr_state` | Labour force, unemployment | Monthly |
| `cpi_headline`, `cpi_state`, `cpi_5d` | Inflation, down to 5-digit item level | Monthly |
| `iowrt_2d`, `iowrt_3d` | Index of Wholesale and Retail Trade | Monthly |
| `ipi_1d` to `ipi_5d` | Industrial Production Index | Monthly |
| `ppi_*`, `sppi_*` | Producer and services producer prices | Monthly |
| `hh_income_district`, `hh_expenditure_parlimen` | Household income and spend by district | Periodic |
| `gdp_district_real_supply`, `gdp_state_real_supply` | GDP by district and state | Annual |
| `registration_transactions_car` | Vehicle registrations | Periodic |
| `government_apps_downloads`, `government_apps_reviews` | Digital service adoption | Periodic |

`hh_income_district` matters: it lets price findings be joined to local purchasing power, which turns a price observation into an affordability finding.

---

## What this means for the project decision

**The "find software buyers" project has a data problem.** The signals it needs, job postings and procurement activity at scale, have no clean automatable source in Malaysia:

- Adzuna does not cover Malaysia
- Jooble and ePerolehan block automation
- LinkedIn works by hand but not on a schedule, and not legitimately
- MyProcurement is the one that could rescue it, and it will not open from outside Malaysia

**Update:** MyProcurement failed inside Malaysia too, so the Malaysian version is closed. The project was then retested on **Adzuna Singapore** and passes. See the probe section below.

**Meanwhile PriceCatcher supports a different project that is confirmed on every axis:** open, live, large, Malaysian, already dimensionally modelled, and pointed at a real commercial problem.

---

## Adzuna Singapore probe (21 Sep 2026, 10 API calls used)

Registered as a personal research user. Free tier: 25 calls/min, 250/day, 1,000/week, 2,500/month, 50 ads per call. Attribution to Adzuna required wherever data is published.

**Scale:** 56,809 live Singapore ads. Buying-signal keyword matches in the last 30 days: ERP 605, CRM 783, Salesforce 435, SAP 958, digital transformation 1,225 (these overlap).

**Fields per ad:** id, title, description, company, category, location, created, contract type and time, salary (with a predicted flag), redirect URL. No company size, no company industry.

### Q1. How much text comes back?

Descriptions are capped at **500 characters** and almost always truncated (197 of 200). Title plus 500 characters is enough to judge intent in most cases, but tight.

### Q2. What share are recruitment agencies?

**7%** of a general sample of 200, **14%** of the signal sample. Not dominant. Passes.

### Q3. Who actually posts the buying-signal ads? (the surprise)

244 unique signal ads, labelled by company:

| Poster | Ads | Share |
|---|---|---|
| **Software vendors and consultancies** (SAP, Salesforce, PwC, Infosys, ABeam, Base Camp Digital, Yonyou...) | 132 | **54%** |
| Recruitment agencies | 33 | 14% |
| End-user companies | 79 | 32% |
| **End-user companies hiring for a system or transformation role** | **40** | **16%** |

**Over half the "buying signal" ads come from the sellers, not the buyers.** Vendors hire implementers to deliver software to other companies. A keyword-based target list would be mostly competitors.

Examples of genuine buyer signals found: Frasers Property (Director, ERP Transformation, SAP S/4HANA), MOH Holdings (ERP Transformation Lead), Keppel (ERP Systems Lead, Dynamics 365), DHL Express (WMS and ERP Implementations Lead), Ajinomoto (ERP and Digital Transformation Lead), Glico (SAP and Systems Lead), 4Fingers (Power Platform and NetSuite), Green Link Digital Bank (Chief, Business Applications).

### Data quality issues found

- Same company under several names: Salesforce appears as 6 variants, PwC 5, Yonyou 3, Micron 3, VF Corporation and Vans for one job. Entity resolution is required.
- The same ad appears across several keyword queries. Deduplicate by ad id.

### Verdict: passes, with one design consequence

The data is sufficient, legal and live. But the project's core cannot be keyword matching, which would be about 16% precise. **It needs a classifier that separates vendor, agency and buyer, then judges whether the role signals a system purchase.** Measured against the keyword baseline, that becomes the project's central, quantifiable result.

Remaining limitations: no company size (a small studio cannot sell to MOH Holdings), no ground truth on who actually bought, 500-character text cap.

---

## Tackling the limitations (checked 21 Sep 2026)

### Sources tested

| Source | Result | Licence | Use |
|---|---|---|---|
| **GeBIZ awards** (data.gov.sg `d_acde1106003906a75c3fa052592f2fcb`) | ✅ Working, no key | Singapore Open Data Licence | Ground truth: what government agencies actually bought, from whom, for how much. ~18k awards since FY2021, fields: tender_no, tender_description, agency, award_date, status, supplier_name, awarded_amt |
| **ACRA entities** (data.gov.sg `d_3f960c10fed6145404ca7b821f263b87`) | ✅ Working, no key | Singapore Open Data Licence | Company register: UEN, legal name, entity type, status, registration date, address. The wider ACRA collection is reported to carry SSIC industry codes (to confirm) |
| **MyCareersFuture API** | ⚠️ Technically excellent, **not permitted** | Terms forbid storing content "in a retrieval system" without written SWDA permission | Full descriptions (median 2,387 chars), UEN, SSIC industry, applicant counts. **Only usable with written permission.** Samples pulled during this check were deleted |
| LinkedIn via Apify or similar | ❌ Not for the live pipeline | LinkedIn User Agreement prohibits scraping | See discussion |

### Per limitation

**No company size: partly solvable.** Build an estimated size band (enterprise / mid / small) from: ACRA entity type and company age, hiring volume per company over 90 days, size hints extracted from ad text by the LLM, and a listed-company flag. Label it as an estimate with a confidence, never as headcount. Requires fuzzy matching Adzuna company names to ACRA legal names (entity resolution).

**No proof of purchase: partly solvable.** GeBIZ gives real outcomes for the public sector slice. Government bodies already appear in the signal sample (MINDEF, LTA, MSF, Tan Tock Seng Hospital, BCA, SUSS, Public Service Division). Private sector stays on the follow-on hiring proxy. Timing caveat: Adzuna only returns currently live ads, so signal-then-award validation needs the pipeline running for 3 to 6 months. A concurrent check is possible now: agencies with recent ICT awards should be hiring implementation roles.

**500-character cap: mitigable.** Full text exists legitimately only via MyCareersFuture with SWDA's written permission, which is worth requesting for research use. Otherwise, measure the damage: record in the labelled set whether each ad is decidable from title plus 500 characters, and report the rate.

---

## Other sources reviewed (21 Sep 2026)

From PredictLeads' list of company-enrichment MCP servers and the DataPartners intent data statistics:

| Source | What it offers | Verdict |
|---|---|---|
| **PredictLeads** | 279M job openings since 2018 (~10M active), technology detections, news, funding, 195 countries | **Not a replacement.** 100 free requests once, then paid. Possible later use: benchmark a few of our top companies against their job-openings data |
| Crustdata | Company enrichment, people search, job listings | Paid; no free tier stated |
| Apollo.io | People and contact enrichment | Personal contact data, out of scope by design |
| Clay | Orchestration across paid providers | Not a data source itself |
| HubSpot, Zapier, Snowflake | CRM records, automation, own warehouse | Not external data sources |

**Decision:** stay with Adzuna, ACRA and GeBIZ.

**Useful statistic for the cleaning rules:** 47% of intent records become stale within 14 days of capture (The Starr Conspiracy benchmarks, via DataPartners). This supports excluding stale ads from "current" signals.

**MyCareersFuture permission:** SWDA publishes no email for data requests. The official channel is its feedback portal, https://service-portal.swda.gov.sg/s/feedback (MyCareersFuture phone: 6883 5885). Request drafted 21 Sep 2026. The project does not depend on the answer.
