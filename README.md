# 🎯 Hiresight

**Finding the companies that are about to buy business software, from public job ads, and filtering out the noise that makes most "buying signals" useless.**

🔗 **Live: [hiresight.pages.dev](https://hiresight.pages.dev)** · 📄 **[Final report](docs/REPORT.md)** · *Powered by [Adzuna](https://www.adzuna.sg)*

`Python` · `SQL` · `dbt` · `DuckDB` · `scikit-learn` · `LLM classification` · `GitHub Actions` · `Cloudflare Pages` · `Power BI`

![The live website: market demand by system, week by week](docs/screenshots/26_live_site_market.png)

---

## ⚡ Key results

| | |
|---|---|
| **4.4% to 6.5%** | of job ads that mention a business system come from a company actually buying one. Keyword search alone is about 1 buyer in 18 (550 blind hand labels) |
| **38.5%** | precision of the AI classifier on a sealed test set, used once: about **7 times** the keyword baseline. The target was 85%, **missed**, with the reasons [in the report](docs/REPORT.md#why-the-precision-target-was-missed) |
| **18 of 20** | of the weekly ranked top 20 were genuine buyers, checked blind (target 80%, **met**); a random 20 from the same week held 3 |
| **95.0%** | of 120 scheduled daily pipeline runs succeeded, with no data lost (target 95%, **met**) |
| **Free** | to run: every service on a free tier, inside its limits by design |

*At 29 Nov 2026: 32,947 unique ads collected daily since 21 Sep 2026, grouped into 29,326 postings from 5,664 companies; 218 automated checks on every build.*

---

## 🎯 The problem

For a small software studio, building is no longer the hard part. **Finding the companies that need a new system right now is.** Companies announce that need in public: an ad for an *"ERP Transformation Lead"* means a project has budget. Sales teams buy this as **hiring intent data**, and the category's best-known weakness is noise: about half of its users complain of too many false positives.

**The question:** *which companies are genuinely in the market for a business system this week, and what should a small studio do about it?*

**Who it's for:** the founder or business development lead of a small studio, deciding every Monday who to contact.

---

## 🛠️ How it works

```
Adzuna API (38 search terms) ─┐
ACRA company register ────────┼─► bronze ─► silver ─► gold ─► product ─► website + Power BI
GeBIZ government purchases ───┘   raw,       cleaned,   star      7 public   refreshed
                                  typed      resolved   schema    files      twice a day
            └──────────── GitHub Actions: collect, build, 218 tests, classify, publish ────────────┘
```

1. **Collect** (`collector/`): every Singapore ad matching 38 system terms, daily, with a two-day overlap so a missed run loses nothing. Raw responses are never edited.
2. **Clean and resolve** (`transform/`, dbt on DuckDB): deduplicate, group reposts, strip HTML and contact details, then resolve 4,000+ company spellings and match them to Singapore's company register (2.39 million names) and government purchase records.
3. **Classify** (`pipeline/`, `analysis/`): four models compared on a sealed test set, from keywords to register rules to a TF-IDF text model to an LLM following the written labelling guide. The LLM picks the buyers; the text model ranks them.
4. **Publish** (`site/`, `dashboard/`): a small data product with no ad descriptions or salaries, a website on Cloudflare Pages, and a Power BI report that refreshes from it in the cloud, with its pages written by code.

![The leads page in Power BI: the week checked by hand, 19 Oct 2026](docs/screenshots/power_bi/b16_leads_19_oct_matches_answer_key.png)

---

## 🔍 What makes it trustworthy

- **Blind labels and a sealed test.** Every official label is my own, given blind. The 250-ad test set was locked before any model was built and used once; model designs were frozen before scoring.
- **Honest numbers.** The headline AI figure is the sealed result (38.5%), not the flattering training result (61%). Missed targets are reported as missed.
- **Cleaning from questions.** More than 90 cleaning and modelling decisions, each written as a question and checked against the data before anything changed, including the ones answered "no" ([cleaning](docs/CLEANING_QUESTIONS.md), [modelling](docs/MODELLING_QUESTIONS.md)).
- **Tests that stop publication.** 218 data tests run on every build. If one fails, nothing is published, so a wrong number never reaches the site.
- **Data used within its terms.** Adzuna's written permission covers public display, with credit and a link back on every row; ACRA and GeBIZ data are under the Singapore Open Data Licence. No scraping.

---

## 📊 Findings

1. **Most of the keyword signal is noise.** 39% of keyword postings come from vendors, recruiters, consultancies or hidden employers; most of the rest mention a system because the job *uses* it.
2. **Specialise where buyers are, not where keywords are.** ERP has the most likely buyers; IT service management, supply chain, HR and payroll, and data platforms have the highest rates; CRM and e-commerce keywords mostly find users.
3. **Agencies hiring for systems really do buy IT**: every agency with flagged postings has IT contracts in the government's award records.
4. **Weekly swings are mostly the job board, not the market**, so demand is shown relative to board volume.

Full findings and recommendations for a studio founder: [report, section 7](docs/REPORT.md#7-findings-and-recommendations).

---

## ⚠️ Limitations

- **Hiring is a proxy for buying**, judged from 500 characters of ad text; **one labeller**; **small samples** (14 buyers in the test set), so ranges are wide.
- **One source, one country**: Adzuna's Singapore board. Market figures are Singapore only.
- **Free services change.** Cloudflare retired the AI model on 20 Nov 2026; the text model keeps scoring every ad, and a replacement model is next. Details in [report, section 9](docs/REPORT.md#9-limitations).

---

## 📁 Repository

| Path | What |
|---|---|
| [`docs/REPORT.md`](docs/REPORT.md) | **The final report**: start here |
| `collector/` | Daily Adzuna collector |
| `transform/` | dbt project: models, tests, seeds and the SQL behind each finding (`analyses/`) |
| `pipeline/` | Daily predictions, the data product export, the website build |
| `analysis/` | Model training and comparison, profiling, findings |
| `labelling/` | The labelling guide and the scripts that drew the samples |
| `dashboard/` | Power BI project (semantic model, measures, pages written by `build_report.py`) |
| `site/` | The website |
| `docs/` | Build log, decisions, evaluation, findings, learning notes, screenshots |
| `.github/workflows/` | The daily pipeline |

**Not in this repository, by design:** the raw Adzuna ads, the labelled ads and the AI's answers, which contain ad text that Adzuna's terms keep private. They live in a private working repository; this one is built from it by [`tools/make_public.py`](tools/make_public.py), which copies an allow-list of files and refuses to finish if it finds a key, ad text or anything else that must stay private. So the pipeline here is readable, but it needs your own Adzuna and Cloudflare keys to run.

### Run it

```bash
python -m venv .venv && .venv/Scripts/pip install -r requirements.txt   # Python 3.10
# put ADZUNA_APP_ID and ADZUNA_APP_KEY in .adzuna.env
python collector/collect.py
.venv/Scripts/python pipeline/download_external.py
.venv/Scripts/dbt build --project-dir transform --profiles-dir transform
```

---

**Author:** Abdelrahman Abu Reidy · [Portfolio](https://github.com/AbdelrahmanAbuReidy/Portfolio) · [LinkedIn](https://www.linkedin.com/in/abdelrahman-abureidy-53856b2a8/)

*Job data: Powered by [Adzuna](https://www.adzuna.sg). ACRA and GeBIZ data from [data.gov.sg](https://data.gov.sg), Singapore Open Data Licence.*
