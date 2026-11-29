# Buyer Radar: Is This a Good Data Analyst Project?

**Researched:** 21 September 2026
**Question:** Is this real data analyst work, would a hiring manager be impressed, is it relevant in 2026, and does it already exist?

---

## 1. Does this already exist? Yes, as a paid product category

"Hiring as a buying signal" is an established part of the B2B sales intelligence market.

| Product | What it does |
|---|---|
| [PredictLeads](https://predictleads.com/blog/hiring-as-a-buying-signal/) | Job openings as one of seven buying signals, via API, from $40/month |
| [TheirStack](https://theirstack.com/en) | Finds companies by technologies named in 243M job postings, 33k technologies tracked |
| [Databar](https://databar.ai/blog/article/hiring-signals-sales-triggers-find-buyers) | Hiring signals as sales triggers |
| Apollo, ZoomInfo, Bombora | Broader intent data platforms with hiring and job-change signals |
| [Apify "Hiring Intent Lead Scraper"](https://apify.com/samstorm/hiring-intent-lead-scraper) | Scrapes job boards and scores a 1-10 buying signal with an LLM |

**What this means:** the idea is not new as a product, and the project must never claim it is. That is good news rather than bad: companies already pay for exactly this, so the business value is proven, not argued.

## 2. Is the problem real in 2026? Yes, and the pain is signal quality

- B2B intent data tools market: about **US$4.5 billion in 2026**, growing roughly **16% a year** ([MarketsandMarkets](https://www.marketsandmarkets.com/AI-sales/intent-data-for-b2b-sales), [Spherical Insights](https://www.sphericalinsights.com/reports/b2b-buyer-intent-data-tool-market), [Mordor via Salesmotion](https://salesmotion.io/blog/intent-data-software))
- **91%** of B2B marketers use intent data, but only **24%** report exceptional ROI ([DataPartners](https://www.datapartners.com/intent-data-statistics/))
- Forrester's Q1 2025 Intent Data Wave: **50% of companies using intent data report too many false positives** ([Lead411](https://www.lead411.com/blog/why-most-b2b-intent-data-is-wrong-and-what-actually-predicts-buying-intent-in-2026/), [COSEOM](https://www.coseom.com/5-common-false-positives-in-b2b-intent-data-and-how-to-avoid-them/))

**Our own probe measured this exact problem:** 54% of Singapore "buying signal" ads came from vendors and consultancies, 14% from agencies, only 16% were genuine buyers. PredictLeads' own guide names the same culprits: *"Remove staffing agencies, recruiting firms, IT-services shops, job boards, and aggregators upfront."*

So the project sits on the single most complained-about weakness of a US$4.5B market, and quantifies it on real data.

## 3. Is it common as a portfolio project? No

A GitHub search found a few related pieces: an LLM [purchase-intent classifier notebook](https://github.com/parakeet89/purchase-intent-classifier) for inbound leads, a [job-posting specificity scorer](https://github.com/kargut/job-posting-specificity), and generic lead-scoring case studies. None found combined a live pipeline, joined company data, a measured precision against a baseline, ground-truth validation and a business recommendation. (This is a search result, not proof that nothing similar exists.)

**One real risk:** job posting data is itself a very common portfolio dataset, because of "data job market" projects, including Abdelrahman's own `Python_Data_Analytics_Project`. A reviewer skimming may pattern-match "job postings, seen it". The title and first line must say **B2B buyer targeting**, never "job postings analysis".

## 4. Is it data analyst work? Yes, if framed as GTM analytics

There is a named analyst specialty for exactly this: **GTM (go-to-market) or revenue operations analyst**. Real 2026 job ads describe it:

- *"TAM, segmentation, and propensity-to-buy analyses to guide leadership on where to deploy the next dollar of sales investment"* ([Toast](https://careers.toasttab.com/jobs/senior-analyst-retail-revops-gtm-analytics-territory-design))
- *"territory and account prioritization models using sales performance, volume potential, market characteristics, business attributes"*
- Titles: Senior GTM Data Analyst ([Wiz](https://job-boards.greenhouse.io/wizinc/jobs/4682244006)), GTM Data Analyst ([Intercom](https://www.builtinchicago.org/job/senior-gtm-data-analyst/9199504))
- In the Malaysian set already analysed: Standard Chartered "GTM Data Analytics", OCBC "Sales Performance & Sales Incentive Analyst", Publicis "Senior Data Analyst" (campaign and audience)

**The warning from hiring advice:** *"If the job descriptions you're targeting keep mentioning Power BI, SQL, and retail KPIs, don't build a Python machine learning project"* ([Noetify](https://www.noetify.app/blog/data-analyst-portfolio-projects-that-get-interviews)). Hiring managers want a business question, messy real data, **documented cleaning (60-70% of real analyst work)**, written findings and recommendations ([Careery](https://careery.pro/blog/data-analyst-careers/data-analyst-portfolio-projects)).

Role boundaries, for honesty about what each part is ([dbt Labs](https://www.getdbt.com/blog/analytics-engineer-vs-data-analyst-vs-data-engineer)):

| Part of the project | Whose job it normally is |
|---|---|
| Pulling APIs on a schedule, loading raw data | Data engineer |
| Cleaning, modelling in SQL/dbt, tests | Analytics engineer, and increasingly analysts |
| Classifier | Data scientist / AI engineer |
| Question, metrics, SQL analysis, dashboard, findings, recommendations | **Data analyst** |

**The design rule that follows:** the analyst layer must be the centre of gravity and must ship first. The pipeline and the classifier support it; they are not the story.

## 5. The analyst workflow, step by step

| # | Step | What happens here | Tools | Analyst skill shown |
|---|---|---|---|---|
| 1 | Business understanding | Define the user (founder or sales lead), the weekly decision, success metrics (precision of the target list) | Writing | Framing a question |
| 2 | Extract and load (the E and L of ELT) | Daily Adzuna pull; monthly ACRA and GeBIZ loads into a warehouse | Python, GitHub Actions, BigQuery | Working with APIs and real sources |
| 3 | **Data cleaning** | Remove duplicate ads across queries and reposts, strip HTML, normalise company names ("Starhub Ltd" vs "STARHUB LTD."), drop stale ads, handle missing salary, match companies to the ACRA register | SQL, Python | **The biggest block of work, and the most valued** |
| 4 | Transform and model (the T) | Star schema: fact_job_ad, fact_signal, fact_tender_award, dim_company, dim_date, dim_signal_type; tests for nulls, uniqueness, accepted values | SQL, dbt | Dimensional modelling, data quality |
| 5 | Labelling and classification | Hand-label ~300 ads as buyer / vendor / agency; keyword rule as baseline; classifier measured against it | Python, LLM | Measurement, not guesswork |
| 6 | **Analysis** | Signal quality breakdown; which sectors invest in which systems; weekly trends; company scoring; validation against GeBIZ awards and follow-on hiring | **SQL**: CTEs, window functions, joins | **Core analyst work** |
| 7 | **Visualisation** | Dashboard: target list, market view, methodology and signal quality | Looker Studio, Power BI or Tableau | **Core analyst work** |
| 8 | **Insights and recommendations** | Weekly brief: who to contact and why; which system types and sectors to specialise in; which consultancies are over capacity and could subcontract | Writing | **What gets you hired** |
| 9 | Documentation | README: question, data, cleaning log, method, findings, recommendations, limitations | Markdown | Communication |
| 10 | Automation and monitoring | Daily refresh, data quality checks, "last refreshed" timestamp | GitHub Actions | Reliability |

Coverage of the Malaysian JD tool demand: SQL (90% of postings), Python (67%), a BI tool (62%), cloud warehouse (33%), dbt (24%), data quality (named in 10 of 21), metric definitions (5 of 21), AI in the analyst role (38%).

## 6. Verdict, as a hiring manager would see it

**Would impress:** a real business question with money attached, in a live market; real messy multi-source data; a measured result against a baseline; ground truth where it exists; a live URL; honest limitations; and a finding that matches what Forrester and PredictLeads report, discovered independently on Singapore data.

**Would worry about:** a README that opens with the LLM and the pipeline; not enough visible SQL; no dashboard a non-technical manager can use; scope so large it never finishes; claiming the idea is new.

**How to build it so the first list wins:** ship the analyst version first (clean data, SQL model, rule-based classification from company names and, if the wider ACRA collection carries them as reported, industry codes, then dashboard and findings) and add the LLM classifier second, measured against the rules. Lead the README with the business problem and the findings.
