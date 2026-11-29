# Hiresight: final report

**Finding the companies that are about to buy business software, from public job ads, and measuring how much of the usual "buying signal" is noise.**

Abdelrahman Abu Reidy · Report written 29 Nov 2026 · Live at **[hiresight.pages.dev](https://hiresight.pages.dev)** · *Powered by [Adzuna](https://www.adzuna.sg)*

This report is written at the end of the project from the records kept during it: the build log, the cleaning and modelling questions, the evaluation and the findings. Every number links back to a script, a test or a document in this repository. Where a result missed its target, it is reported as a miss.

---

## Contents

1. [Summary](#1-summary)
2. [The business problem](#2-the-business-problem)
3. [The data](#3-the-data)
4. [Data preparation](#4-data-preparation)
5. [Modelling](#5-modelling)
6. [Evaluation](#6-evaluation)
7. [Findings and recommendations](#7-findings-and-recommendations)
8. [Deployment](#8-deployment)
9. [Limitations](#9-limitations)
10. [What I would do differently, and what comes next](#10-what-i-would-do-differently-and-what-comes-next)
11. [Sources and credits](#11-sources-and-credits)

---

## 1. Summary

A small software studio's hardest problem is not building systems; it is finding the companies that need one *now*. Companies announce that need in public: a job ad for an "ERP Transformation Lead" means a project has budget. Sales teams buy this as **hiring intent data**, and the category's best-known weakness is noise.

Hiresight collects every Singapore job ad that mentions a business system (38 search terms, daily since 21 Sep 2026), cleans it, resolves who posted it against Singapore's company register, and ranks the likely buyers each week on a public website.

| Result | Value |
|---|---|
| **Keyword ads that come from a real buyer** | **4.4% to 6.5%**, on 550 blind hand labels. Keyword search alone is about 1 buyer in 18 |
| **AI model precision, sealed test set** | **38.5%** (95% range 22% to 57%), recall 71%. About seven times the keyword baseline. The target was 85%: **missed**, with the reasons in section 6 |
| **Weekly top 20, checked blind** | **18 of 20 genuine buyers** (90%, range 70% to 97%), target 80%: **met**. A random 20 from the same week: 3 |
| **Daily pipeline** | **114 of 120 scheduled runs succeeded (95.0%)**, target 95%: **met**, no data lost |
| **Live product** | Website and embedded Power BI report, refreshed twice a day, at zero cost |

Scale on 29 Nov 2026: 32,947 unique ads, 29,326 postings once reposts are grouped, 5,664 companies, 63.1% of ads matched to the company register with high or medium confidence, and 218 automated checks on every build.

---

## 2. The business problem

**The user:** the founder or business development lead of a small software studio, deciding every Monday who to contact and what to offer.

**The question:** *which companies are genuinely in the market for a business system this week, and what should a small studio do about it?*

**Why it is hard:** most job ads that mention a system are not from a company buying one. They are from vendors selling it, consultancies implementing it for clients, recruiters hiding the real employer, or roles that only *use* the system. Forrester reports that about half of companies using intent data complain of too many false positives. The project's real contribution is measuring that noise on real data and building around it.

**Method:** CRISP-DM, in three phases that each work on their own: the analyst version (cleaning, rules, dashboard), the classifier measured against it, and validation against real purchases once enough time has passed.

**Targets, written before any data was labelled** (judged as written in section 6):

| Target | Goal |
|---|---|
| Genuine buyers in the weekly top 20, checked by hand | at least 80% |
| Classifier precision on the buyer class | at least 0.85 |
| Time for a founder to shortlist 10 qualified targets | under 10 minutes |
| Successful daily pipeline runs | at least 95% |

---

## 3. The data

| Source | What it gives | Terms |
|---|---|---|
| **Adzuna API**, Singapore board | Job ads: title, company, location, date and the first 500 characters of the description | Written permission for public display received 1 Nov 2026 (`docs/ADZUNA_PERMISSION.md`), with "Powered by Adzuna" and a link back. Ad descriptions and salaries are never published |
| **ACRA company register**, data.gov.sg | Legal names, former names, registration dates, industry codes (2.39 million names) | Singapore Open Data Licence |
| **GeBIZ government procurement awards**, data.gov.sg | What agencies bought, from whom, for how much | Singapore Open Data Licence |

**Sources rejected, and why** (`docs/DATA_SOURCE_FEASIBILITY.md`): Malaysia, the original target market, has no legitimate automated job data source. LinkedIn scraping, directly or through scraping services, breaks LinkedIn's terms. MyCareersFuture gives full descriptions, but its terms forbid storing them, so the test samples were deleted.

**Collection** (`collector/collect.py`, GitHub Actions): 38 search terms in 12 system families, each searched daily with a two-day overlap so a missed run loses nothing. Raw responses are stored gzipped and never edited. About 45 to 70 API calls a day against a 2,500 monthly allowance.

**What profiling found** (`docs/DATA_PROFILE.md`): a 49% duplicate rate (expected from the overlap), salary missing on about half the ads, contract type on 84%, so nothing depends on those fields. Adzuna's timestamps turned out to be its import times, not the employer's posting times, which is recorded as a limitation.

---

## 4. Data preparation

A **dbt** project on **DuckDB**, in three layers: bronze (raw, typed), silver (cleaned and resolved) and gold (a star schema), plus a small product layer that is the only thing published.

| Step | What was done | Result |
|---|---|---|
| Deduplication | One row per ad, across overlapping searches and runs | More than twice as many copies collapsed to unique ads; uniqueness tested |
| Reposts | The same job posted again, grouped into one posting | 9.2% of ads are reposts |
| Text cleaning | HTML codes, tracking tags and personal contact details removed; truncation flagged | Tested on every build |
| Entity resolution | Company spellings standardised in stages (case, punctuation, legal endings, place and generic words, hand-checked aliases) | 4,085 spellings to about 3,260 companies at 19 Oct (a 20% collapse) |
| Register matching | A match ladder against 2.39 million ACRA names, with method, candidate count and confidence | 63.1% of ads from companies matched with high or medium confidence |
| Government purchases | GeBIZ awards linked on both buyer and supplier side, with an IT flag | Shows which agencies buy IT and which companies sell it to government |
| Labels | Hand labels loaded with their kind (official blind, draft, test) kept apart | The baseline is reproduced and pinned by a test |

Every cleaning rule began as a written question, checked against the data before anything changed, including the ones answered "no": more than 90 cleaning and modelling questions are recorded in `docs/CLEANING_QUESTIONS.md` and `docs/MODELLING_QUESTIONS.md`, and each measured step is in `docs/CLEANING_LOG.md`.

**Lessons the phase taught:**
- **A match rate is not an accuracy.** The register match looked like 76% until samples were read by eye; it is 62.6% after removing wrong matches.
- **Similarity scores do not decide identity.** "Singapore Pools" and "Singapore Post" scored 0.96. Merges are made by rules and checked aliases, never by a score alone.
- **Read real results.** Apple appeared under "Education" because of a wrong register match; a test did not catch it, reading the output did.

Later, live use found more of the same kind: the Land Transport Authority's ads were listed under the Maritime and Port Authority, so one job filled three of the top four leads. Government job titles start with the agency's code, so a small table of codes now decides the employer, and Adzuna's original name is kept beside it (questions Q69 to Q72).

---

## 5. Modelling

### The labels

All official labels are **Abdelrahman's, given blind**: 300 training ads relabelled in October and a **sealed test set of 250 postings**, drawn and locked before any model was built and used exactly once. Asked again on the same 50 ads a month apart, his answers agreed on all 50 (kappa 1.00).

The September round was an AI-assisted first draft. It overstated buyers (12.6% against 6.45% blind) because a template shortcut had been applied. It is kept in the record as a draft and was replaced by the blind labels; it is never counted as human labels.

### Four rungs, each frozen before scoring

| Rung | Model | Flagged | Buyers caught | Precision (95% range) | Recall |
|---|---|---|---|---|---|
| 0 | Keyword baseline | 250 | 14 of 14 | 5.6% (3% to 9%) | 100% |
| 1 | Registry and agency rules | 146 | 12 of 14 | 8.2% (5% to 14%) | 86% |
| 2 | Own text model (TF-IDF and logistic regression) | 146 | 13 of 14 | 8.9% (5% to 15%) | 93% |
| 3 | **AI model** (Qwen3 30B on Cloudflare Workers AI, prompt version 1) | 26 | 10 of 14 | **38.5% (22% to 57%)** | 71% |

*Sealed test set, 250 ads, 14 buyers. Full table: `docs/MODEL_COMPARISON.md`.*

The AI model reads the 500-character ad with a prompt condensed from the written labelling guide (`analysis/llm_prompt.md`). It beat the keyword baseline with confidence ranges that do not overlap. It was 61% precise on the training labels; the sealed figure is the one quoted, because the prompt had been written partly from the training ads.

In the daily pipeline, the AI labels new postings within the free daily allowance (a budget guard stops it before the limit), and the text model scores every ad as a fallback and ranks the AI's picks.

---

## 6. Evaluation

| Target | Goal | Result | Status |
|---|---|---|---|
| Daily pipeline runs | at least 95% | 114 of 120 scheduled runs, 23 Sep to 29 Nov 2026 (95.0%). No failure lost data: the two-day window recovers missed days, and a test checks that no day is uncovered | **Met** |
| Classifier precision | at least 0.85 | 0.385 on the sealed test (22% to 57%) | **Missed** |
| Weekly top 20 genuine buyers | at least 80% | 18 of 20 (70% to 97%), week of 19 Oct 2026, blind | **Met** |
| Founder shortlists 10 targets | under 10 minutes | Not yet run | **Open** |

### Why the precision target was missed

1. **The target was set against the wrong baseline.** It was written when keywords looked 16% precise, from a quick count before the labelling guide existed. Judged blind, the baseline is 4.4% to 6.5%, so the problem was about three times harder than the target assumed.
2. **There is a ceiling below 0.85.** Two careful labellers agreed at kappa 0.71 on the September draft, and Adzuna gives only 500 characters. No model should be expected to agree with one labeller more than careful people agree with each other.
3. **The model cannot see who the poster is.** 9 of its 16 false flags came from recruiters, vendors and consultancies that the register rules already recognise. Combining the two is the leading idea for a version 2.

What the result is worth: from about 1 buyer in 18 to about 4 in 10. It is reported as a miss against the target, with this context beside it, never instead of it.

### The weekly top 20 (the product, checked as a founder would get it)

The design was frozen before any list was built: postings first posted in one week, kept if the AI says buyer, one per company, ranked by the text model, top 20. They were mixed with 20 random postings from the same week and labelled blind. **18 of the top 20 were buyers; 3 of the random 20 were.** Both misses were sellers (an IT services firm and a consultancy), the AI's known weakness. The range is wide (70% to 97%), and it is one week and one labeller, so it is read as encouraging, not proven.

---

## 7. Findings and recommendations

Questions frozen 22 Oct 2026 and answered in SQL (`transform/analyses/`, tables in `docs/FINDINGS.md`). Buyer counts are AI-flagged, not confirmed. Market figures are Singapore only.

1. **Most of the keyword signal is noise, from two sources.** 39% of keyword postings come from posters the registers mark as sellers or who hide their name: IT vendors 15.0%, recruitment agencies 11.8%, consultancies 5.7%, government IT suppliers 3.6%, hidden employers 3.2%. The larger source is the role itself: most ads mention a system because the job uses it.
2. **System families differ more than industries.** ERP has the most likely buyers by count (588 postings from 315 companies); IT service management (19.1%), supply chain (17.4%), HR and payroll (16.8%) and data and analytics (16.1%) have the highest rates. CRM is large but only 4.7% flagged, because its ads are mostly sales and marketing roles that use it.
3. **A founder gets more leads than can be contacted.** In the three comparable weeks, 146, 88 and 193 companies had their first AI-flagged posting. The limit is checking time, which is why the ranked top 20 is the product rather than the full list.
4. **Agencies hiring for systems do buy IT on GeBIZ.** All 15 agencies with flagged postings have IT contracts in the awards, for example the Maritime and Port Authority (30) and the Land Transport Authority (25). For a studio, they are reached through tenders.
5. **The firms hiring hardest for system work are large integrators** (Accenture, NCS, ABeam, Capgemini, FPT): partners or subcontracting routes, not buyers.
6. **Weekly swings are mostly the board, not the market.** Adzuna's whole board nearly doubled in one week and fell back. Demand is shown relative to board volume, and three comparable weeks cannot show a trend.

**For the studio founder:**
1. Work from the weekly top 20, and open each ad before reaching out; skip leads with the seller warning unless the ad describes the company's own system.
2. Specialise where buyers are, not where keywords are: ERP (14 of the top 20 titles named SAP or SuccessFactors), IT service management, HR and payroll, supply chain and data platforms.
3. Look first at finance, manufacturing and education, where the share of likely buyers is highest among the larger industries.
4. Approach the large integrators as partners.
5. Watch GeBIZ for the agencies hiring for systems rather than contacting them directly.
6. Do not read a busy week as a trend.

---

## 8. Deployment

```
Adzuna API ─┐                                   ┌─► Cloudflare Pages: website + 7 public data files
ACRA, GeBIZ ┼─► GitHub Actions, twice a day ────┤
            │   collect → dbt build and 218     └─► Power BI service refresh (08:00, 16:00 SGT)
            │   tests → predict → export                 └─► report embedded in the website
```

- **Automation:** GitHub Actions collects, rebuilds the warehouse, runs every test, labels new postings, exports the data product and publishes the website. A failed test stops publication, so wrong data never reaches the site.
- **The data product** (`transform/models/product/`): seven small files with no descriptions or salaries, an Adzuna link and credit on every row, guarded by a safety test (`assert_product_is_safe`).
- **The website** (`site/`): plain HTML, CSS and JavaScript on Cloudflare Pages. It carries the navigation and embeds one Power BI page per section, so the report needs no sidebar of its own. It has a collapsible sidebar, a full-screen mode, and loading and retry states.
- **The report** (`dashboard/`): a Power BI project whose semantic model reads the public data files over the web, so the free cloud refresh works without a gateway. The pages are written by code (`dashboard/build_report.py`), so they can be rebuilt and reviewed like any other code.
- **Cost:** zero. Every service runs on a free tier, inside its limits by design.

Live use found real problems quickly, and each was handled the same way as during the build: noticed, written as a question, checked, fixed and logged (build log steps 36 to 38). The first run of a new month rewrote the download manifest and stopped the pipeline for two days, until the save step was changed to pull before pushing.

---

## 9. Limitations

**Does it measure the right thing?**
- **Hiring is a proxy for buying.** An ad shows a company staffing a system project, not that it will buy from an outside studio.
- **"Buyer" is a judgement** made from 500 characters, following a written guide.
- **An open ad is not a live need.** Each ad is seen only in its first two days, so the site shows how long ago it was posted instead.

**Is the measurement sound?**
- **One labeller.** Every official label is Abdelrahman's alone. Blind labelling removes bias towards the model, not one person's reading of the guide.
- **Small samples.** The sealed test holds 14 buyers and the top-20 check is one week, so both ranges are wide.
- **The register evidence is imperfect both ways.** Some head offices and government suppliers that also buy are marked as sellers; some sellers the register does not know are missed. The warning is shown beside a lead, not used to remove it.

**Does it hold beyond these ads and weeks?**
- **One source, one country.** Companies that do not advertise on Adzuna's Singapore board are invisible. Market figures describe Singapore only; individual leads can be anywhere.
- **About ten weeks of history**, measured unevenly at the start: only 11 search terms until 3 October, and a six-page cap on the busiest week.
- **Free services change. This happened:** Cloudflare retired the AI model on 20 Nov 2026. Since then the text model has kept scoring every ad, but new postings have not been AI-labelled (3,256 waiting on 29 Nov), so the newest weeks show no AI picks. Two daily runs failed on 24 and 25 Nov when a dashboard test caught the gap. Replacing the model means a new prompt version on another model, checked on training labels only, with the published figures kept as version 1's.

---

## 10. What I would do differently, and what comes next

**Differently:**
- Set targets as improvements on a measured baseline ("five times keyword precision"), after the baseline is labelled blind, not as absolute numbers fixed in advance.
- Label more buyers for the test set: drawing more from the search terms that yield buyers, with weights, would narrow the ranges at the same cost.
- Put the register evidence in front of the AI from the start, since it covers exactly what the model cannot see.
- Alert loudly when a step produces nothing. The AI's retirement showed up as a test failure four days later; it should be an alert the same day.

**Next:**
1. **Replace the retired AI model** (prompt version 2 on a current free model, checked on training labels only), then process the waiting postings.
2. **The founder's shortlisting test**, the last open target: a founder shortlists 10 targets from a week they have not seen, timed.
3. **Version 2 of the classifier**, judged only on fresh labels: register evidence in the prompt, and a repeated top-20 check every few weeks to narrow the range.
4. **Phase 3, validation against outcomes** (from January 2027): once leads have aged three months, check whether flagged companies went on to buy, through GeBIZ awards, follow-on implementation hiring and announcements. The design will be frozen before any outcome is looked at.

---

## 11. Sources and credits

- **Job data:** [Powered by Adzuna](https://www.adzuna.sg), used with written permission for public display.
- **ACRA register and GeBIZ awards:** [data.gov.sg](https://data.gov.sg), Singapore Open Data Licence.
- **Intent data market:** Forrester on intent data false positives; MarketsandMarkets on the market's size (`docs/PROJECT_EVALUATION.md`).
- **Tools:** Python, SQL, dbt, DuckDB, scikit-learn, Cloudflare Workers AI, GitHub Actions, Cloudflare Pages, Power BI.

**Where to read more in this repository:**

| Document | What it holds |
|---|---|
| `docs/BUILD_LOG.md` | Every step: what, why, alternatives considered |
| `docs/CLEANING_QUESTIONS.md`, `docs/MODELLING_QUESTIONS.md` | Every decision written as a question |
| `docs/EVALUATION.md`, `docs/FINDINGS.md`, `docs/MODEL_COMPARISON.md` | The full evaluation |
| `docs/LEARNING_LOG.md` | The techniques used, explained in plain English |
| `docs/screenshots/` | Images rendered from real output at each milestone |
