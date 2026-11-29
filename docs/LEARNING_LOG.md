# Learning Log

Plain-English explanations of the techniques used in this project, written as each stage was built.

[BUILD_LOG.md](BUILD_LOG.md) records **what** was done and why. This file explains **how it works**, for anyone who wants to understand the methods rather than just the results. Sections are numbered to match the build log steps.

| Note | Covers | Build log steps |
|---|---|---|
| [1. Collecting data from an API](#1-collecting-data-from-an-api) | APIs, scheduling, rate limits, raw storage | Steps 1 and 2 |
| [2. Profiling data before you trust it](#2-profiling-data-before-you-trust-it) | Duplication, completeness, cardinality, entity resolution | Step 3 |
| [3. Sampling and labelling](#3-sampling-and-labelling) | Stratified sampling, weighting, margin of error, ground truth | Step 4 |
| [4. The method: what each CRISP-DM phase means here](#4-the-method-what-each-crisp-dm-phase-means-here) | Business Understanding, Data Understanding, iteration | Steps 0 to 7 |
| [5. How dbt builds a pipeline out of SQL files](#5-how-dbt-builds-a-pipeline-out-of-sql-files) | dbt, models, ref and source, DAG, materialisation, tests | Data Preparation |
| [6. The whole pipeline, end to end, in code](#6-the-whole-pipeline-end-to-end-in-code) | YAML workflow, collector, DuckDB reading files, dbt, export | Steps 1 onward |
| [7. The star schema: facts, dimensions and how they connect](#7-the-star-schema-facts-dimensions-and-how-they-connect) | Facts, dimensions, grain, keys, bridge tables, query flow | Data Preparation step 8 |

---

## 1. Collecting data from an API

### The situation

Imagine a newsstand that only ever sells today's newspaper. You cannot buy last week's. If you do not turn up today, that day is gone forever.

The Adzuna job board API works like that. It returns job ads that are live right now and will not return old ones. That single fact shaped the whole first stage of this project: **collection had to start before any analysis, and it had to keep running by itself.**

### What an API is

An API (Application Programming Interface) is a doorway for programs to request data. A website returns a page designed for a human to read. An API returns pure data designed for a program to process.

### One request, taken apart

A real request from this project:

```
https://api.adzuna.com/v1/api/jobs/sg/search/1?app_id=XXX&app_key=YYY&what=ERP&results_per_page=50&max_days_old=2&sort_by=date
```

| Piece | Name | Meaning |
|---|---|---|
| `https://api.adzuna.com/v1/api/jobs` | base URL | The address of the service |
| `/sg/search/1` | endpoint and path | Search Singapore jobs, page 1 |
| `?` | start of the query string | Everything after it is options |
| `app_id`, `app_key` | authentication, API key | Proves who is asking, and lets the provider count usage |
| `what=ERP` | parameter | The search word |
| `results_per_page=50` | parameter | How many ads to return |
| `max_days_old=2` | parameter | Only ads posted in the last two days |
| `sort_by=date` | parameter | Newest first |

The reply comes back as JSON, a text format built for programs:

```json
{
  "count": 86,
  "results": [
    { "id": "5213...", "title": "ERP Transformation Lead",
      "company": { "display_name": "Frasers Property" },
      "created": "2026-10-03T09:12:00Z" }
  ]
}
```

`count` is how many ads matched in total. `results` is the list returned. Each ad is a **record** (a row) and each item inside it is a **field** (a column).

### The five problems, and how each was solved

#### 1. The data disappears

Miss a day and it is gone. The answer is a **scheduler**: a GitHub Actions workflow runs the collector every morning at 06:00 Singapore time, on GitHub's servers, so no laptop needs to be switched on.

The timetable is written in **cron** syntax, an old scheduling standard:

```
0 22 * * *
```

Read right to left: every day, every month, every weekday, at hour 22, minute 0 in UTC, which is 06:00 in Singapore.

#### 2. Only 50 ads come back at a time

If 350 ads match, the first request returns 50 and the rest sit on later pages. The answer is **pagination**: request page 1, then page 2, and stop when a page returns fewer than 50, which means the end has been reached.

```python
for page in range(1, max_pages + 1):
    data = fetch(page, ...)
    if len(batch) < PER_PAGE:
        break          # last page reached
```

#### 3. There is a limit on how much you can ask

| Limit | Allowance | Name |
|---|---|---|
| 25 per minute | short burst | rate limit |
| 250 per day | daily | rate limit |
| 2,500 per month | monthly | quota |

Exceeding these gets you blocked, so the collector deliberately slows itself down. That is called **throttling**, and it is done four ways here:

- **Pause between requests.** Three seconds after every call, which caps the rate at about 20 per minute, safely under 25.
- **Cap pages per search term**, so one noisy word cannot drain the allowance.
- **A ceiling per run.**
- **A monthly guard.** Before starting, the collector reads its own log, adds up what the month has already cost, and lowers its own budget to fit:

```python
used = calls_used_this_month(now)
CALL_BUDGET = min(CALL_BUDGET, MONTHLY_CAP - used)
```

The principle worth taking from this: **a system that runs unattended should understand its own constraints**, rather than relying on a person to watch it.

#### 4. Things fail

A job running at 6am with nobody watching will eventually meet a dropped connection or a busy server. Three defences:

- **Retries with exponential backoff.** On failure, try again after 30 seconds, then 60. Waiting longer each time matters, because hammering a struggling server makes the problem worse.
- **Retry only the right failures.** Retry "server is busy" responses (HTTP 429, 500, 502, 503, 504). Do not retry "your key is wrong" (401), because that will never succeed.
- **Log every run.** Each run appends a line per search term to `data/runs.csv`: date, term, pages fetched, ads saved, and any error. This is **monitoring**: the health of the pipeline can be checked without opening a single data file.

#### 5. The same ad arrives many times

The collector asks for the last **two** days of ads, every day, so each ad is captured more than once. That is deliberate. If a run fails on Tuesday, Wednesday's two-day window still picks up Tuesday's ads. **The overlap is insurance against a missed run.**

The duplicates are removed later using the unique `id` that Adzuna gives every ad. That is **deduplication**, and the id is the **unique identifier**, or in database terms the **primary key**. In this project, 9,188 collected rows reduced to 4,667 unique ads.

### How the data is stored, and why

**The raw data is never changed.** Everything is saved exactly as it arrived, with nothing cleaned, renamed or dropped. This is the **raw layer** or **landing zone**, and leaving it untouched is called keeping it **immutable**.

The reason is practical. Cleaning rules improve as a project goes on. If data is cleaned before saving, the older data is already damaged and cannot be recovered. Because the raw layer is untouched, the entire history can be reprocessed whenever the rules improve. It also provides an **audit trail**: it is always possible to show exactly what the source said.

**Folders by date**, such as `data/raw/2026/10/04/erp.json.gz`, is **partitioning**. Fetching one day's data does not require opening every file ever collected.

**Compression.** The `.gz` extension means gzip. Job ads are text, and text compresses by roughly ten to one, so collection costs about 230 KB a day instead of over 2 MB.

**A control sample.** Each day the collector also takes 100 ads with no search word at all. These are not signals, they are a **baseline**. They make it possible to say later that system-related ads were a certain share of the whole market, and whether that share rose or fell. A number with nothing to compare it against is not an insight.

### ETL and ELT

Two terms that appear in most data job adverts:

- **ETL** means Extract, Transform, Load: fetch the data, clean it, then store it.
- **ELT** means Extract, Load, Transform: fetch the data, store it raw, clean it afterwards.

This project uses **ELT**. Storage is cheap, and keeping the raw data allows the cleaning to be redone whenever it improves. ETL discards whatever you did not think you needed at the time.

### Keeping credentials safe

An API key is a password. If it appears in the code, anyone who can read the repository can spend your allowance.

- The key lives in a file that git is told to ignore, so it cannot be committed by accident.
- On GitHub it is held as an **encrypted secret**, encrypted before it was uploaded.
- The program reads it from an **environment variable**, a value handed to a program when it starts, rather than one written inside it.
- Error messages never print the request address, because the address contains the key.

### In one paragraph

> The API only returns ads that are live today, so there is no history to download. The first thing built was therefore not the analysis but a collector. It runs on a schedule in the cloud every morning, handles pagination, throttles itself to stay inside the rate limits and the monthly quota, retries with backoff when requests fail, and stores the raw responses untouched so that everything can be reprocessed whenever the cleaning rules improve. It ran unattended for two weeks without a failure and collected about 4,700 unique ads across 1,600 companies.

### Glossary

| Term | Plain meaning |
|---|---|
| API | A doorway for programs to request data |
| Endpoint | The specific address being requested |
| Parameter | An option passed with the request |
| Query string | The part of a web address after `?` that carries the options |
| JSON | A text format for structured data |
| Record, field | A row, a column |
| Pagination | Fetching results page by page |
| Rate limit | Maximum requests per minute or day |
| Quota | Maximum requests per month |
| Throttling | Deliberately slowing down to stay within limits |
| Retry, exponential backoff | Trying again after failure, waiting longer each time |
| HTTP status code | A number describing how a request went: 200 fine, 401 bad key, 429 too fast, 500 server error |
| Scheduler, cron | A tool that runs something on a timetable |
| GitHub Actions | A service that runs code on a schedule in the cloud |
| Environment variable | A value given to a program at startup, used for credentials |
| Secret | A credential stored encrypted, never written into code |
| Raw layer, landing zone | Storage holding untouched source data |
| Immutable | Never modified after being written |
| Partitioning | Splitting data into folders, usually by date |
| Deduplication | Removing repeated records |
| Unique identifier, primary key | The field that identifies one record |
| Baseline, control sample | Something to compare against, so numbers carry meaning |
| ETL, ELT | Clean then store, or store then clean |
| Logging, monitoring | Recording what ran, so health can be checked |
| Idempotent | Running it twice does no harm |

---

## 2. Profiling data before you trust it

### Why this step exists

The instinct after collecting data is to start analysing. Profiling first is what separates a reliable analysis from one that quietly reports wrong numbers.

**Data profiling** means measuring the shape and condition of a dataset before using it: how much there is, how much is duplicated, which fields are missing, how values vary. In CRISP-DM it is the "verify data quality" task, and hiring managers describe the same work as "ensure data integrity" or "monitor data quality".

### What to measure, and what each thing reveals

| Measure | Question it answers | Why it matters |
|---|---|---|
| **Row count against unique count** | How much duplication is there? | Counting duplicates inflates every result |
| **Completeness** | What share of rows have a value in each field? | A field that is half empty cannot carry an analysis |
| **Cardinality** | How many distinct values does a field have? | 1,817 company names across 4,220 ads says most companies appear once |
| **Distribution** | Are values spread evenly or concentrated? | A handful of posters dominating changes how you sample |
| **Overlap** | Do records appear in more than one group? | Here, 28% of ads matched several search terms, so per-term counts double count |
| **Coverage** | Does the data span the period you think? | Gaps mean a broken pipeline, not a quiet market |

### Two ideas worth carrying to any project

**Expected duplication is not a defect.** This project duplicates on purpose: each day it asks for a two-day window so a failed run loses nothing. The result is a 49% duplicate rate. That is the cost of the insurance, and it is only a problem if nobody removes the duplicates before counting. Knowing *why* a number looks wrong is as valuable as the number.

**Normalisation only takes you part way.** Tidying text, lowercasing and stripping company suffixes such as "Pte Ltd" collapsed 244 name variants here. But it cannot know that OCBC and OCBC Bank are the same company, or that GovTech Singapore and Government Technology Agency are. Matching records that refer to the same real-world thing is called **entity resolution**, and it usually needs an external reference list, in this case Singapore's official company register.

### Doing it as a script, not by eye

The profile is a program that writes a report, not a set of commands typed once. That gives three things:

- **Reproducibility.** Run it again next month and compare.
- **An audit trail.** The report is written down, not remembered.
- **Monitoring.** If completeness drops or volume collapses, the next profile shows it.

This is the same reason analysts put cleaning rules into version-controlled SQL rather than editing a spreadsheet by hand. **Work you cannot repeat is work you cannot trust.**

### Glossary

| Term | Plain meaning |
|---|---|
| Data profiling | Measuring the condition of a dataset before using it |
| Completeness | Share of records that actually have a value in a field |
| Cardinality | Number of distinct values in a field |
| Distribution | How values are spread across records |
| Entity resolution | Deciding that two different records describe the same real thing |
| Normalisation | Standardising text so it can be compared |
| Reproducibility | Being able to run the same work again and get the same result |

---

## 3. Sampling and labelling

### Why a sample at all

There were 4,220 ads to judge and no appetite for judging all of them. A **sample** is a smaller group used to learn about the whole. The question is which smaller group.

Taking the first 300, or the ones that look interesting, is the common mistake. Then the result describes the chooser rather than the data. That is **selection bias**.

### Random, stratified, and the trade-off

**Simple random sampling** gives every ad the same chance of selection. It keeps the real proportions, but the big groups swamp it. "Digital transformation" is 812 of 4,220, so roughly a fifth of the sample, while a term with one ad would almost never appear.

**Stratified sampling** splits the data into groups first, called **strata**, then draws from each. Here each search term is a stratum, so Workday and procurement ads appear even though they are rare.

The cost is that the sample no longer mirrors the real mix. Small groups are over-represented on purpose. That is corrected by **weighting**: each sampled ad carries the number of real ads it stands for.

| Term | Real ads | Sampled | Weight |
|---|---|---|---|
| digital transformation | 812 | 30 | each stands for 27 |
| peppol | 1 | 1 | each stands for 1 |

#### Weighting, worked through

A weight is not an average. It answers one question: **how many real records does each record I checked stand for?**

```
weight = records in that group / records I checked from that group
```

A basket holds 1,000 fruits: 800 apples and 200 oranges. The question is what share is rotten. Checking 20 of each finds 2 rotten apples (10%) and 10 rotten oranges (50%).

The naive answer is 12 rotten out of 40, so 30%. It is wrong, because the sample held equal numbers while the basket is four-fifths apples, and oranges are rottener.

Weighting corrects it. Each apple stands for 800/20 = 40, each orange for 200/20 = 10.

| | Rotten found | Weight | Represents |
|---|---|---|---|
| Apples | 2 | 40 | 80 rotten |
| Oranges | 10 | 10 | 100 rotten |
| Total | | | 180 of 1,000 = **18%** |

18% is the truth, and it is what weighting recovers from a sample that deliberately over-represented one group.

To estimate the real picture, multiply each sampled ad by its weight instead of counting it once. In this project the unweighted BUYER share was 14.8% and the weighted share 12.6%. The gap exists because rare terms, which were over-sampled, contain more buyers than the common ones.

**Square-root allocation** was used to decide how many to draw from each stratum: a compromise between equal shares, which over-weights tiny groups, and proportional shares, which lets the largest group dominate.

### How big a sample

Sampling always carries uncertainty, expressed as a **margin of error**. A rough rule for a percentage is 1 divided by the square root of the sample size.

| Sample size | Rough margin of error |
|---|---|
| 100 | 10 percentage points |
| 300 | 6 points |
| 1,000 | 3 points |

300 was chosen because the question is whether the buyer share is around 15% or around 80%. A 6 point margin answers that comfortably. Tripling the work to reach 3 points would not change a single decision. **Knowing when a measurement is precise enough is itself a skill.**

### Reproducibility

Random selection used a fixed **random seed**, a starting number recorded in the code. Anyone can draw the identical sample again. Random, but repeatable.

The sample was also **shuffled** so that ads from one search term do not arrive in a block. Labelling 80 similar ads in a row invites pattern-matching rather than reading.

### What labelling is

A **label** is the correct answer recorded by a human. A set of records with correct answers is **ground truth**, and it is what any automated method is measured against. Without it there is no way to say whether a system is right, only that it produced something.

### Why the rules are written down first

Judgement drifts. Without written definitions, the first fifty ads and the last fifty get judged slightly differently, and the answer key quietly contradicts itself. A **labelling guide** fixes the definitions, the order of decisions, and the awkward cases before labelling starts.

Two rules in this project's guide do most of the work:

- **Judge only what is shown.** The classifier will only ever see the title, company and truncated description, so the answer key must be built from the same information. Looking the company up would create an answer key the system could never match.
- **UNCLEAR is a valid answer.** 93% of descriptions are truncated. A forced guess looks like knowledge and corrupts every measurement made against it.

### Measuring whether the labels are trustworthy

- **Intra-rater agreement**: re-label a subset later and check how often you agree with yourself. Low agreement means the guide is too vague.
- **Inter-rater agreement**: how often two people agree on the same records, usually scored with **Cohen's kappa**, which discounts agreement that would happen by luck.

This project measured it for real. Two people labelled the same 50 ads independently against the same guide:

| Measure | Result |
|---|---|
| Raw agreement across five labels | 62% |
| Cohen's kappa | 0.53, moderate |
| Agreement where both committed | 86% |
| Agreement on the only decision that matters, buyer or not | 92%, kappa 0.71 |

Two lessons came out of it. **First, a headline agreement figure can mislead.** Most of the disagreement was not conflict but abstention: one labeller wrote UNCLEAR where the other committed. **Second, measure agreement on the decision the product actually makes.** Arguments about whether an ad was a vendor or simply irrelevant changed nothing, because both are non-buyers.

The gap in abstentions was itself the most useful output: one labeller found 30% of ads unreadable from a truncated description, the other almost none. That number bounds what any automated method can achieve on the same input, which is worth more than a comfortable score.

### The contamination trap

If an automated method writes the answer key and the same kind of method is then scored against it, the test only proves the method agrees with itself. The result looks excellent and means nothing.

The defence used here is a **blind holdout**: 50 of the 300 ads were set aside, never pre-labelled, and labelled independently. The reviewed 250 can be used for development, and the untouched 50 give an honest final test.

### Glossary

| Term | Plain meaning |
|---|---|
| Sample | A smaller group used to learn about the whole |
| Selection bias | Choosing records in a way that skews the answer |
| Simple random sampling | Every record has an equal chance |
| Stratified sampling | Split into groups first, then draw from each |
| Stratum | One of those groups |
| Weighting | Counting each sampled record as the number it represents |
| Square-root allocation | A middle path between equal and proportional group sizes |
| Margin of error | How far a sample result may sit from the truth |
| Random seed | A recorded starting number that makes randomness repeatable |
| Ground truth | The human-verified correct answers |
| Labelling guide | Written rules fixing how records are judged |
| Intra-rater agreement | Agreement with yourself over time |
| Inter-rater agreement | Agreement between two people |
| Cohen's kappa | Agreement score adjusted for chance |
| Blind holdout | Records kept aside and judged independently, for an honest final test |

---

## 4. The method: what each CRISP-DM phase means here

### The idea in one line

CRISP-DM (Cross-Industry Standard Process for Data Mining) is six questions asked in order, where the answers to later ones often send you back to earlier ones.

| Phase | The question it answers |
|---|---|
| 1. Business Understanding | What problem are we solving, for whom, and how will we know it worked? |
| 2. Data Understanding | What data exists, can we legally get it, and can we trust what it says? |
| 3. Data Preparation | How do we turn raw data into something clean enough to analyse? |
| 4. Modelling | What method answers the question? |
| 5. Evaluation | Does it actually work, measured honestly? |
| 6. Deployment | How does the answer reach the person who needs it? |

The first two are the ones most often rushed, and the ones that decide whether the rest is worth doing.

### Business Understanding: the world, before the data

**General meaning.** Deciding what the project is *for*, before touching any data: the problem, who has it, what decision they make, what "better" means, and what is out of bounds.

**In this project:**

| Element | What it was here |
|---|---|
| The problem | Small software studios cannot tell which companies are in the market for a system right now, so their outreach is untimed and mostly wasted |
| The user | The founder or business development lead of a small studio |
| The decision | Every week: who to contact, what to offer them |
| Why it matters | Hiring intent data is a paid category worth about US$4.5 billion, and its best-known weakness is false positives |
| Success criteria | A weekly top-20 list that is at least 80% genuine buyers, against a measured keyword baseline |
| Constraints | Free data only, a 2,500 call monthly API quota, a single analyst, no personal data, no scraping against terms |
| Out of scope | Contacting companies, Malaysian coverage, commercial use |

**The test of whether it was done properly:** could someone else read it and know exactly what to build and how to judge it? If the answer is "it depends", Business Understanding is not finished.

### Data Understanding: the data, before trusting it

**General meaning.** Finding out what data can answer the question, getting it, and checking what it actually contains before building on it. CRISP-DM splits it into four tasks: collect, describe, explore, and verify quality.

**In this project:**

| Task | What it was here |
|---|---|
| Collect | Tested every candidate source, chose Adzuna Singapore plus two government datasets, built a daily collector because the API keeps no history |
| Describe | Fields available, volumes, which fields are mostly empty, how descriptions are truncated |
| Explore | Which search terms carry signal, who posts the ads, what share of the market is system-related |
| Verify quality | A profiling script measuring duplication, completeness and company-name variation, then a labelled sample measuring how much of the signal is real |

**The test of whether it was done properly:** do you know, in numbers, what is wrong with your data before you start fixing it? Here: 49% duplication, 28% multi-term overlap, 93% truncation, companies under many names, and only 12.6% of keyword matches being genuine buyers.

### The difference, in one sentence

**Business Understanding decides what you want. Data Understanding finds out what you can actually have.** The first is about the world, the second about the data.

### Why the order is not strictly one way

Data Understanding kept rewriting Business Understanding, which is how the method is meant to work:

- No legitimate Malaysian source existed, so the scope moved to **Singapore**
- The first labelled ads showed the main noise was irrelevant ads rather than competitors, so a fifth label, **NOT_SIGNAL**, was added to the definition of the problem
- The measured 12.6% gave the success criterion its baseline. Without it, "80% genuine buyers" would have had nothing to beat

### A boundary case worth knowing

Labelling is usually filed under **Data Preparation**, because it constructs the target that a model later learns. Here it was done during Data Understanding, because its first job was to *measure the data's quality*, not to train anything. The same 300 labels now carry into the later phases as training and test data. Phases describe purposes, not filing cabinets: the same piece of work can serve more than one.

### Glossary

| Term | Plain meaning |
|---|---|
| CRISP-DM | A six-phase process for analytics projects, starting from the business problem |
| Business Understanding | Defining the problem, user, decision, success criteria and constraints |
| Data Understanding | Finding, collecting, describing and verifying the data before relying on it |
| Success criteria | Measurable targets set in advance, so the result can be judged rather than argued |
| Baseline | The performance of the simplest approach, which any improvement must beat |
| Scope | What the project will and will not cover |
| Iterative | Later findings are allowed to change earlier decisions |

---

## 5. How dbt builds a pipeline out of SQL files

### What dbt is

**dbt** stands for *data build tool*. The free, open-source version is **dbt Core**. It takes a folder of SQL files, works out the order they must run in, sends each one to a database to build a table, then tests the results. It is the "T" in ELT.

dbt stores no data and does no calculation itself. It hands SQL to a database, which does the work. In this project that database is **DuckDB**, reached through an **adapter** called `dbt-duckdb`.

| Restaurant | This project |
|---|---|
| The kitchen, where cooking happens | DuckDB |
| The head chef with the recipe book, who decides the order and tastes every dish | dbt |
| The language the chef uses with this particular kitchen | The dbt-duckdb adapter |

Swap the adapter and the same recipes cook in another kitchen: BigQuery, Snowflake, PostgreSQL. That portability is a large part of why dbt became an industry standard.

### One file, one model

Each SQL file is a **model**, and each model becomes one table or view. The file holds only a `SELECT`. dbt writes the `CREATE TABLE ... AS` around it.

Models are not only the final star schema tables. The cleaning steps in silver are models too, and so are intermediate steps that exist only to feed later ones.

### `ref()` and `source()`: how files point at each other

A model never names another table directly. It uses one of two functions:

| Function | Points at | Example |
|---|---|---|
| `{{ source('adzuna', 'raw_ads') }}` | Raw input that dbt did **not** build: our files in `data/raw/` | The first silver model |
| `{{ ref('stg_job_ads') }}` | Another **model**, built by dbt | Everything after that |

Three tiny files show the idea:

```sql
-- models/silver/stg_job_ads.sql
select * from {{ source('adzuna', 'raw_ads') }}      -- reads raw files

-- models/silver/stg_companies.sql
select distinct company_name from {{ ref('stg_job_ads') }}

-- models/gold/dim_company.sql
select * from {{ ref('stg_companies') }}
```

### The DAG: the order is worked out, never written down

Before running anything, dbt reads every file and collects every `ref()` and `source()`. From those it draws a map of what depends on what, called a **DAG**, a *directed acyclic graph*:

- **Directed**: each arrow points one way, from what is needed to what needs it
- **Acyclic**: nothing can loop back on itself, so there is always a valid order

```
raw_ads (source) ──▶ stg_job_ads ──▶ stg_companies ──▶ dim_company
```

dbt then runs the models in an order that respects every arrow. **Models that do not depend on each other run at the same time**, on separate threads, so it is not strictly one by one. A **lineage graph** is simply this DAG drawn as a picture.

### Materialisation: view or table

Each model chooses how it is stored, called its **materialisation**:

| Materialisation | What it is | Good for |
|---|---|---|
| **View** | A saved query, recalculated every time it is read | Light cleaning steps that are cheap to recompute |
| **Table** | The result stored on disk | Final tables that are read often, such as the star schema |
| **Incremental** | A table that only adds new rows on each run | Large data where a full rebuild is slow. Not needed here yet |

### Tests

Tests live in small YAML files beside the models:

```yaml
models:
  - name: stg_job_ads
    columns:
      - name: ad_id
        tests: [unique, not_null]
```

| Built-in test | Checks |
|---|---|
| `unique` | No value appears twice |
| `not_null` | No blanks |
| `accepted_values` | Only allowed values appear, for example the five labels |
| `relationships` | Every key points at a row that exists in another table |

Custom tests are just SQL that should return zero rows. Any row returned is a failure.

### The commands

| Command | Does |
|---|---|
| `dbt build` | Builds every model in DAG order and runs each model's tests straight after it. A failed test skips everything downstream, so bad data cannot flow on |
| `dbt run` / `dbt test` | The same two halves, run separately |
| `dbt docs generate` | Writes a documentation site, including the lineage graph |

### Glossary

| Term | Plain meaning |
|---|---|
| dbt | Data build tool: runs SQL models in dependency order and tests them |
| dbt Core | The free, open-source version of dbt |
| Adapter | The plug that lets dbt talk to a particular database |
| Model | One SQL file that becomes one table or view |
| `ref()` | Points a model at another model |
| `source()` | Points a model at raw input dbt did not build |
| DAG | Directed acyclic graph: the map of dependencies between models |
| Lineage graph | The DAG drawn as a picture |
| Materialisation | Whether a model is stored as a view, a table or an incremental table |
| Thread | A parallel worker; independent models build at the same time |

---

## 6. The whole pipeline, end to end, in code

How each stage hands over to the next, with the code that does it. Stages 1 and 2 exist; stages 3 to 6 are the shape of what Data Preparation builds.

### Stage 1: GitHub Actions wakes up (YAML, already written)

GitHub Actions is not magic on GitHub's side: it follows a file in the repository, `.github/workflows/collect.yml`, written in **YAML**, a format for configuration. GitHub reads it and does what it says.

```yaml
on:
  schedule:
    - cron: "0 22 * * *"        # when: 06:00 Singapore time
jobs:
  collect:
    runs-on: ubuntu-latest       # rent a fresh Linux computer
    steps:
      - uses: actions/checkout@v4                    # copy the repository onto it
      - uses: actions/setup-python@v5                # install Python
      - run: python collector/collect.py             # run the collector
      - run: git add data && git commit ... && git push   # save new files back
```

### Stage 2: Extract and Load (Python, already written)

`collector/collect.py` calls the API and writes each response, untouched and compressed, to a file per search term per day:

```python
with gzip.open(day_dir / f"{name}.json.gz", "wt", encoding="utf-8") as f:
    json.dump(out, f)          # out = {"query": ..., "fetched_at": ..., "results": [ad, ad, ...]}
```

Result: `data/raw/2026/10/13/erp.json.gz`, 39 files a day. Each file is **one JSON object holding a list** of ads. Because each run asks for two days, the same ad lands in several files. The workflow then commits the files into the repository, which is where they live permanently.

### Stage 3: DuckDB reads the files where they sit (SQL, to be written)

The files are **not copied into DuckDB first**. DuckDB can read JSON files directly from disk, so the first model is a **view** over them.

**"From disk" means the disk of whichever computer DuckDB is running on.** DuckDB does not reach into GitHub over the internet. On GitHub's runner, the `actions/checkout` step has already copied the whole repository, raw files included, onto that computer's disk, and DuckDB reads them there. On a laptop it reads the local copy after a `git pull`.

**Who does what:** dbt never touches the data, JSON or otherwise. It decides which SQL to run and in what order, then hands each query to DuckDB as text. DuckDB is the engine that does the work: its SQL includes functions such as `read_json` that understand the raw files, and it executes every query and stores the resulting tables.

```sql
-- transform/models/bronze/bronze_ads.sql
select
    f.query                   as search_term,
    f.fetched_at,
    ad.id                     as ad_id,
    ad.title,
    ad.company.display_name   as company_name,
    ad.description,
    ad.created                as created_utc
from {{ source('adzuna', 'raw_files') }} as f,
     unnest(f.results)        as t(ad)
```

`source('adzuna', 'raw_files')` is declared once in a YAML file as "every `.json.gz` under `data/raw/`". **`unnest`** turns each file's list of ads into rows: one file holding 64 ads becomes 64 rows.

dbt is told which database file to use in `profiles.yml`:

```yaml
buyer_radar:
  outputs:
    dev:
      type: duckdb
      path: warehouse.duckdb
```

### Stage 4: dbt builds silver and gold (SQL, to be written)

Every later model reads earlier ones with `ref()` and becomes a table inside `warehouse.duckdb`:

```sql
-- transform/models/silver/stg_job_ads.sql
select * from (
    select *, row_number() over (partition by ad_id order by fetched_at) as copy_number
    from {{ ref('bronze_ads') }}
)
where copy_number = 1          -- the duplicates from overlapping runs disappear here
```

One command builds everything in dependency order, testing each model as it goes:

```
dbt build
```

### Stage 5: Python for what SQL is poor at (to be written)

Fuzzy company matching and downloading the government datasets run as Python before dbt, and write files dbt reads as sources.

### Stage 6: the morning job, once finished

The same workflow file gains four steps after collection:

```yaml
      - run: pip install -r requirements.txt               # duckdb, dbt-duckdb
      - run: python pipeline/match_companies.py            # stage 5
      - run: dbt build --project-dir transform             # stages 3 and 4, tests included
      - run: python pipeline/export.py                     # write the public data file
```

If any test fails, `dbt build` stops, the job fails, GitHub emails, and nothing is exported.

`warehouse.duckdb` is created on GitHub's computer during the run, used for the export, and **discarded when the computer shuts down**. It is never committed, because it can always be rebuilt from the raw files and the SQL.

### The handover, in one table

| Stage | Language | Reads | Writes |
|---|---|---|---|
| 1 Schedule | YAML | the clock | starts the job |
| 2 Extract and load | Python | Adzuna API | `data/raw/YYYY/MM/DD/*.json.gz` |
| 3 Bronze | SQL | the raw files, directly | a view |
| 4 Silver and gold | SQL | earlier models, via `ref()` | tables in `warehouse.duckdb` |
| 5 Matching, downloads | Python | names, government sites | files for dbt |
| 6 Export | Python | gold tables | the public data file |

### Glossary

| Term | Plain meaning |
|---|---|
| YAML | A simple text format for configuration files |
| Workflow | A YAML file telling GitHub Actions what to run and when |
| Runner | The temporary computer GitHub rents out for one job |
| View | A saved query that reads its source each time |
| `unnest` | Turns a list inside one row into many rows |
| `profiles.yml` | Tells dbt which database to connect to |

---

## 7. The star schema: facts, dimensions and how they connect

### The problem it solves

Analytics questions almost always have the same shape: **count or sum something, filtered and grouped by descriptions.** "How many ERP ads did large companies post last month?" counts ads, filters by system and month, groups by company size.

Two obvious designs both fail:

| Design | Problem |
|---|---|
| **One wide table**, every fact and description on every row | Company details repeat on every ad; a company renamed in one place but not another gives contradictory answers; an ad matching three search terms must appear three times |
| **Many small normalised tables**, the way an application database stores data | Correct, but answering one question needs a long chain of joins, which is slow to write and easy to get wrong |

A **star schema** is the middle path designed for analysis: one table of events in the centre, one table per way of describing them around it.

### Fact tables: things that happened

A **fact table** records **events or measurements**. Each row is one occurrence.

- It has **many rows**, growing every day
- Its columns are mostly **keys** pointing at dimensions, plus **measures**: numbers you add up or count
- It has a declared **grain**: exactly what one row represents

| Fact table | Grain, one row per | Measures |
|---|---|---|
| `fact_job_ad` | Unique job ad | Count of ads, days live |
| `fact_tender_award` | Government contract award | Awarded amount |
| `fact_label` | Label given to an ad by one labeller | Count, agreement |

**Declaring the grain is the most important decision in the design.** If two people disagree about what one row means, every count they produce will differ.

### Dimension tables: the context that describes them

A **dimension table** describes **who, what, when and where**.

- **Fewer rows**, changing slowly
- Mostly **descriptive text**, used to filter and group
- Each row has a **primary key**, a column that uniquely identifies it

| Dimension | Answers | Example columns |
|---|---|---|
| `dim_company` | Who posted it | name, registration number, entity type, size band |
| `dim_date` | When | date, week, month, weekday |
| `dim_search_term` | About what | term, system family |

### Keys: how the tables hold hands

| Key | Meaning | Example |
|---|---|---|
| **Primary key** | Uniquely identifies a row in its own table | `company_key` in `dim_company` |
| **Foreign key** | A column in one table holding another table's primary key | `company_key` in `fact_job_ad` |
| **Natural key** | An identifier from the real world | Singapore's company registration number (UEN) |
| **Surrogate key** | A number invented by the warehouse | `company_key` = 1, 2, 3... |

Surrogate keys are used because natural keys are unreliable here: many companies in the data will have no registration number matched, and some names map to several entities.

### Relationships

Almost every link in a star schema is **one-to-many**: one company has many ads, one date has many ads. The "one" side is the dimension, the "many" side is the fact. Drawn out, the dimensions sit around the fact like the points of a star, which is where the name comes from.

### Bridge tables: when the relationship is many-to-many

One ad can match several search terms, and one search term matches many ads. That is **many-to-many**, which a single foreign key cannot express. A **bridge table** sits between them with one row per pairing:

```
fact_job_ad ──< bridge_ad_term >── dim_search_term
```

Without it, an ad matching ERP and SAP would either appear twice in the fact table, doubling counts, or lose one of its terms.

### One ad across the tables

"ERP Transformation Lead at Frasers Property", posted on 3 October and matching ERP and SAP:

**fact_job_ad**

| ad_id | company_key | posted_date | title |
|---|---|---|---|
| 5872 | 41 | 2026-10-03 | ERP Transformation Lead |

**dim_company**

| company_key | company_name | entity_type | size_band |
|---|---|---|---|
| 41 | Frasers Property | Public company | Enterprise |

**bridge_ad_term**

| ad_id | term |
|---|---|
| 5872 | erp |
| 5872 | sap |

**dim_search_term**

| term | system_family |
|---|---|
| erp | ERP |
| sap | ERP |

**dim_date**

| date | week | month |
|---|---|---|
| 2026-10-03 | 40 | October |

The company's details are stored **once**, in `dim_company`. Every Frasers ad simply points at row 41.

### How a query flows

Start at the fact, join out to the dimensions you need, filter and group on the dimensions, count or sum on the fact:

```sql
select
    c.size_band,
    count(distinct f.ad_id)        as erp_ads           -- measure, from the fact
from fact_job_ad      f
join dim_company      c on c.company_key = f.company_key  -- who
join dim_date         d on d.date        = f.posted_date  -- when
join bridge_ad_term   b on b.ad_id       = f.ad_id        -- about what
join dim_search_term  t on t.term        = b.term
where t.system_family = 'ERP'                             -- filter on dimensions
  and d.month = 'October'
group by c.size_band;                                     -- group on a dimension
```

`count(distinct f.ad_id)` matters: because of the bridge, an ad matching both ERP and SAP appears twice after the join, and `distinct` counts it once.

### Star versus snowflake

In a **snowflake schema**, dimensions are split further, for example `dim_company` pointing at a separate `dim_industry`. It saves a little storage and costs extra joins. Star schemas are the default for analysis because they are simpler to query, and BI tools such as Power BI are built around them.

### Glossary

| Term | Plain meaning |
|---|---|
| Star schema | A fact table in the centre, joined to dimension tables around it |
| Fact table | Records events; many rows; keys and measures |
| Dimension table | Describes the who, what, when and where; used to filter and group |
| Grain | What exactly one row of a fact table represents |
| Measure | A number in a fact table that is counted or summed |
| Primary key | Uniquely identifies a row in its own table |
| Foreign key | A column holding another table's primary key |
| Surrogate key | A key invented by the warehouse, rather than taken from the real world |
| Natural key | An identifier from the real world, such as a registration number |
| One-to-many | One dimension row relates to many fact rows |
| Many-to-many | Many rows relate to many rows on both sides |
| Bridge table | A table with one row per pairing, used for many-to-many |
| Snowflake schema | A star schema with dimensions split into further tables |

---

## 8. Data quality tests: making the pipeline check itself

### The problem it solves

A pipeline that runs every morning will eventually break quietly: the API changes, a run dies halfway, a field goes missing. The dangerous failures are not crashes but **wrong numbers that look normal**. A dashboard showing half the usual ads looks just as convincing as a correct one. Data quality tests are checks that run with every build and stop it, or raise a flag, when the data is wrong.

### How a dbt test works

**A test is a query that looks for bad rows.** If it returns no rows, the test passes. If it returns any, each row is a problem it found. For example, "find files that recorded an API error":

```sql
select source_file, api_error
from {{ ref('bronze_raw_files') }}
where api_error is not null
```

There are two kinds:

| Kind | Written as | Example |
|---|---|---|
| **Generic test** | One word in a YAML file, reusable on any column | `unique`, `not_null`, `accepted_values`, `relationships` |
| **Singular test** | A SQL file in `tests/`, for a rule specific to this project | `assert_no_uncovered_days.sql` |

`dbt build` runs each model, then its tests, before building anything that depends on it. If a test fails, the models downstream are **skipped**, so bad data cannot flow into the dashboard.

### Severity: error or warning

Not every problem should stop the pipeline. A test can be set to `severity = 'warn'`: it reports the problem but lets the build continue. The skill is choosing which is which:

- **Error** when the output would be wrong: ads really lost, an API error, missing ids
- **Warning** when something is unusual but the data is still right: a missed run that the next run rescued, a quiet day

Too many errors and people learn to ignore failures; too few and bad data gets published.

### Freshness

A different kind of check: **is new data still arriving?** dbt's source freshness looks at the newest `fetched_at` timestamp and warns if it is older than 30 hours, errors if older than 3 days. It catches the failure no other test can: the collector stopping completely, where nothing new is wrong because nothing new exists.

### What the tests found here

- The gap test found **6 October**, the day GitHub shut the runner down. It was then refined, because the two-day collection window had already recovered that day's ads: one missing day became a warning, two in a row an error
- Freshness warned on its first run because the laptop had not downloaded the latest collection. A true warning about the copy being checked, not about the collector

### Glossary

| Term | Plain meaning |
|---|---|
| Data quality test | A check that runs with every build and fails on wrong data |
| Generic test | A reusable test applied to a column by name in YAML |
| Singular test | A one-off SQL query in `tests/` that returns the bad rows |
| Severity | Whether a failing test stops the build (error) or only reports (warn) |
| Source freshness | A check that new raw data is still arriving |
| Downstream | Models that depend on this one, directly or indirectly |
| Bronze layer | The first layer: raw data exposed to SQL, typed and traced, not cleaned |

---

## 9. Cleaning text data: deduplication, time zones and regular expressions

### Deduplication with a window function

When the same record arrives several times, keep one copy, chosen by a clear rule. The standard SQL pattern:

```sql
select *
from bronze_ads
qualify row_number() over (partition by ad_id order by fetched_at, search_term) = 1
```

- `partition by ad_id`: put all copies of the same ad in one group
- `order by fetched_at, search_term`: sort each group, earliest first
- `row_number()`: number the rows in each group 1, 2, 3
- `qualify ... = 1`: keep row 1. `qualify` filters on a window function, the way `where` filters on a normal column

The second sort column is a **tie-breaker**. Without it, two copies collected in the same second could swap places between runs, and the result would change for no reason. A query that gives the same answer every time is **deterministic**.

**Save what you are about to throw away.** The copies being removed carried information: which search terms found the ad. That was saved into a bridge table first.

### Time zones

Computers store times in **UTC**, the world reference time. People live in local time. Singapore is UTC+8, so 23:00 UTC on 12 October is 07:00 on 13 October in Singapore. Grouping UTC times by day puts every early-morning ad on the previous day.

```sql
created_raw::timestamptz at time zone 'Asia/Singapore'
```

- `timestamptz` is a moment in absolute time
- `at time zone 'Asia/Singapore'` shows that moment as a Singapore clock reading

Always name the zone explicitly. A conversion that relies on the computer's own setting gives different answers on a laptop in Kuala Lumpur and a server in the United States.

**Check surprising numbers.** The conversion moved 63% of ads to the next day. Looking at the hours showed most ads are stamped between midnight and 2am, when Adzuna imports in bulk. So the timestamp is when Adzuna found the ad, not when the employer posted it. A cleaning step can reveal what a field really means.

### Regular expressions

A **regular expression** (regex) is a pattern for finding text. The pieces used here:

| Piece | Means | Example |
|---|---|---|
| `\d` | Any digit | `\d{4}` matches 2026 |
| `{2,}` | Two or more of the previous | `[A-Za-z]{2,}` matches `sg`, `com` |
| `[A-Za-z0-9._%+-]` | Any one of these characters | Letters, digits and `. _ % + -` |
| `+` | One or more | `\s+` is one or more spaces |
| `\s` | Any space, tab or line break | |
| `\b` | A word boundary | `\bindia\b` matches "India" but not "Indian" |
| `?` | Optional | `(\+65 )?` allows an optional country code |
| `$` | End of the text | `Ljbffr$` only at the very end |
| `\|` | Or | `based in\|located in` |

The email pattern `[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}` reads: some name characters, an `@`, a domain, a dot, and at least two letters.

Three DuckDB functions use them: `regexp_matches` (does it match?), `regexp_extract` (give me the matching part), `regexp_replace` (swap the match for something else; `'g'` means every match, not just the first).

### Precision over recall when tagging

A loose country rule tagged 185 ads; checking 40 by hand showed most were wrong. "Account Executive - Vietnam" is a job covering Vietnam, not based there. A strict rule tagged 16, all correct on inspection. Tagging fewer, correctly, is better than tagging many wrongly, because a wrong tag silently corrupts every statistic built on it. The way to know which rule is right is to **read the hits**.

### Glossary

| Term | Plain meaning |
|---|---|
| Deduplication | Keeping one copy of each record |
| Deterministic | Gives the same result every time it runs |
| Tie-breaker | A second sort column that decides between equal rows |
| `qualify` | Filters rows on the result of a window function |
| UTC | The world reference time; Singapore is UTC+8 |
| Regular expression | A text pattern used to find, extract or replace |
| CTE | A named step inside one query, written `with name as (...)` |
| Seed | A small hand-made CSV that dbt loads as a table |
| Audit flag | A yes/no column recording that a cleaning rule changed this row |

---

## 10. Fuzzy matching and rule-based classification

### Why exact matching is not enough

Computers compare text exactly: "Senior Engineer" and "Senior  Engineer" (two spaces) are different strings. Real data is full of near-duplicates: the same job reposted with one line changed, the same company spelled two ways. **Fuzzy matching** measures *how* similar two texts are, from 0 (nothing alike) to 1 (identical), and a cut-off decides what counts as "the same".

### Three ways to measure similarity

| Measure | How it works | Good for | Weakness found here |
|---|---|---|---|
| **Edit distance** (Levenshtein) | The fewest single-character changes to turn one text into the other | Typos, short strings such as names | A line added at the top of a cut-off text shifts everything, so many characters "change" |
| **Jaro-Winkler** | Characters in common, with extra weight for a shared beginning | Short names | Long texts sharing an opening always score high: two different jobs scored 0.90 |
| **Word overlap** (Jaccard) | Words in both texts ÷ words in either | Longer texts where order and position shift | Ignores word order |

Jaccard similarity, worked example:
- Ad A words: {erp, lead, sap, singapore}
- Ad B words: {erp, lead, sap, migration}
- Shared: {erp, lead, sap} = 3. In either: {erp, lead, sap, singapore, migration} = 5
- Similarity = 3 ÷ 5 = 0.6

**The lesson: choose the measure by testing it on cases you have judged yourself.** Each measure here was tried on pairs already labelled "repost" or "different job" by reading them, and the one that separated them cleanly was chosen. The cut-off of 0.7 sits in the gap between the two groups.

### Comparing a row with the previous one: `lag()`

```sql
lag(description_words) over (partition by company_key, title_key order by posted_date)
```

Within each group of same-company, same-title ads, sorted by date, `lag()` fetches the value from the row before. That turns "compare each ad with the previous one" into a single column.

### Gaps and islands: turning flags into groups

After flagging each ad as a repost or not, the ads must be grouped into postings. The trick:

| Ad | Repost? | Starts a new posting? | Running total = posting number |
|---|---|---|---|
| 22 Sep | no | 1 | 1 |
| 1 Oct | yes | 0 | 1 |
| 6 Oct | yes | 0 | 1 |
| 20 Nov | no (over 30 days) | 1 | 2 |

```sql
sum(case when is_repost then 0 else 1 end) over (... order by posted_date rows between unbounded preceding and current row)
```

A running total of "starts a new posting" gives every ad in the same run the same number. Runs are the "islands", breaks between them the "gaps". The same pattern finds streaks, sessions and continuous periods in any data.

### Rule-based classification, and measuring it

Seniority was assigned by rules: if the title contains "head" or "director", Leadership; else if "manager", Manager; and so on. Two things make rules trustworthy:

1. **Order matters.** The first rule that matches wins, so "Senior Manager" must be checked for "manager" before "senior". "Assistant to the CEO" needs its own rule before "CEO" is checked
2. **Read a random sample of the output.** Forty titles were checked by eye, finding three kinds of mistake. Without the check, they would have gone unnoticed into every chart

Rules are transparent and easy to fix, but they only know the words they were given. Anything outside them lands in "Not stated" (9.4% here), and that share is reported rather than hidden.

### Glossary

| Term | Plain meaning |
|---|---|
| Fuzzy matching | Measuring how similar two texts are, instead of only exact equality |
| Edit distance (Levenshtein) | The fewest character changes to turn one text into another |
| Jaro-Winkler | A similarity score favouring texts that begin the same way |
| Jaccard similarity | Shared items ÷ all distinct items, for comparing sets such as words |
| Threshold (cut-off) | The score above which two things count as the same |
| `lag()` | A window function returning the previous row's value |
| Gaps and islands | Grouping consecutive rows into runs with a running total of "new run" flags |
| Rule-based classification | Assigning categories with hand-written if-then rules |
| Lower bound | The true value is at least this; here, reposts under a different company spelling are not yet caught |

---

## 11. Entity resolution: one record per real-world thing

### The problem

The same real-world thing is often written many ways: "Google", "Google LLC", "GOOGLE ASIA PACIFIC PTE. LTD.". To a database those are three different values, so every count by company is wrong: Google is split into small pieces, and a big buyer looks like several small ones. **Entity resolution** is deciding which records refer to the same real thing. It is also called record linkage, deduplication or matching, and it appears wherever data comes from people typing: customers, suppliers, patients, companies.

### The three steps

| Step | Question | Here |
|---|---|---|
| **Standardise** | Can I make equal things look equal? | Lower case, remove punctuation, strip "Pte. Ltd.", "Singapore", "Group" |
| **Match** | Which remaining pairs might be the same? | Compare without spaces; fuzzy scores as a review list |
| **Cluster** | Which records form one entity? | One `company_id` per company; a hand-checked alias list for the rest |

### Blocking: making comparison affordable

Comparing every name with every other grows with the square of the count: 3,300 names make about 5.5 million pairs. **Blocking** only compares records that share something cheap to check, here the first three letters. That gave 6,896 pairs. The cost: two spellings of one company that start differently ("GovTech" and "Government Technology Agency") are never compared, which is why a hand-made alias list is still needed.

### The two kinds of mistake

| Mistake | Example | Harm |
|---|---|---|
| **False merge** (precision error) | Standard Chartered merged with Standard Aero | Wrong facts about both companies, silently, in every report |
| **Missed merge** (recall error) | "Micron" and "Micron Technology" left apart | One company's ads split in two; visible, fixable later |

Which is worse depends on the use. For a list of sales leads, a false merge sends a salesperson to the wrong company, so this project favours **precision**: when in doubt, keep apart. The price is stated openly: the company count is an upper bound.

### When a similarity score cannot decide

Fuzzy matching gives a score, and it is tempting to pick a cut-off. Here, true and false pairs were mixed at every score: "Rolls Royce ~ RollsRoyce" 0.98 (same) and "Singapore Pools ~ Singapore Post" 0.96 (a lottery and the postal service). A score measures how similar the **letters** are, not whether two names refer to the **same company**. When no cut-off separates them, use the score to find candidates, look for patterns that exact rules can fix, and record the rest by hand with a reason.

### Alias tables

A hand-made list of "this name means that company" is normal practice. In companies it is part of **master data management**, and the agreed single version of each entity is called the **golden record**. Good alias tables record **why** each entry exists, so a reviewer can check the judgement, and are tested: every alias must point to something that exists.

### Measuring the result

- **Collapse rate:** 4,085 spellings to 3,263 companies, 20%
- **Read the merges:** the largest merges and a random sample of small ones, by eye
- **Downstream effect:** with resolved companies, 486 more reposts were found, posted under different spellings of the same company

### Glossary

| Term | Plain meaning |
|---|---|
| Entity resolution | Working out which records refer to the same real-world thing |
| Standardisation | Rewriting values into one consistent form before comparing |
| Blocking | Comparing only records that share a cheap key, to avoid comparing every pair |
| False merge | Treating two different things as one (a precision error) |
| Missed merge | Leaving two records of one thing apart (a recall error) |
| Collapse rate | How much the number of distinct values shrinks after resolution |
| Alias table | A hand-made list mapping variant names to one entity |
| Golden record | The single agreed version of an entity |
| Upper bound | The true value is at most this; some variants remain unmerged |

---

## 12. Data integration: joining sources that were never designed to fit

### The problem

Each source answers part of the question. The ads say who is hiring for which system. The company register says what each company is. Procurement records say who actually bought and sold. The value is in combining them, but they share no common key: the ads have no company number, only a name typed by someone.

### Natural keys and matching keys

A **natural key** is an identifier from the real world, such as Singapore's UEN for a company. When two sources share one, joining is exact. When they do not, the join needs a **matching key** built from what they do share, here the cleaned company name. Every match on a built key is a judgement, so it needs:

- **A method:** how was this match made?
- **A confidence:** how far can it be trusted?
- **A check:** read a sample to see whether it is right

### Match ladders

Try the most certain rule first and fall back to weaker ones, recording which rule succeeded:

| Rung | Rule | Example |
|---|---|---|
| 0 | Manual override, checked by hand | OCBC is registered as Oversea-Chinese Banking Corporation Limited |
| 1 | Exact legal name | "CAPGEMINI SINGAPORE PTE. LTD." |
| 2 | Cleaned name, live entities only | "Google" and "GOOGLE ASIA PACIFIC PTE. LTD." both clean to "google" |

Each company takes only its best rung. Keeping the method lets every later number be split by how trustworthy its matches were.

### A match rate is not an accuracy

The first version matched 76% of ads, which looked good. Reading samples showed about one in five name matches was wrong. **Match rate measures how many records found a partner; it says nothing about whether the partner is right.** The final 62.6% is lower and better, because its precision was checked. Always report both: how much matched, and how often the matches are correct.

### Clean both sides with the same code

If the ads were cleaned by one function and the register by a copy, a fix to one would silently break matches. A **dbt macro** is a reusable piece of SQL written once and called anywhere:

```sql
{{ standardise_company_name('entity_name') }}
```

The principle is called DRY, "don't repeat yourself", and for matching it is not just tidiness: it is correctness.

### Ties and confidence

When several registered entities share a cleaned name, a rule picks one, but the choice may be wrong. Here, whether the tied entities share an industry decided the confidence. Low-confidence matches keep their candidate, but the facts that depend on choosing correctly (industry, age) are not used. **A field that is sometimes wrong and never flagged is worse than a field that is sometimes empty.**

### Know what a source covers before trusting it

Two assumptions from earlier planning failed on contact with the data: the register does not include government bodies, and the procurement data ends six months before the first ad. Both were found by querying the data, not by reading its description. The fix used one source to cover another's gap: government bodies were identified from the procurement records, where they appear as buyers.

### Glossary

| Term | Plain meaning |
|---|---|
| Data integration | Combining data from separate sources into one view |
| Natural key | A real-world identifier, such as a company registration number |
| Matching key | A key built to join sources that share no identifier |
| Match ladder | Rules tried from most to least certain, recording which one matched |
| Match rate | The share of records that found a partner, right or wrong |
| Match precision | The share of matches that are correct, found by checking samples |
| Macro | A reusable piece of SQL in dbt, written once and used anywhere |
| DRY | "Don't repeat yourself": one definition of each rule |
| Override list | Hand-checked matches for cases no rule can make |
| Coverage | Which records and which period a source actually contains |

---

## 13. Star schema in practice: roles, unknowns and keys that live on the fact

Learning note 7 explained facts, dimensions, grain and bridges. Building the real thing needed four more ideas.

### Role-playing dimensions

One dimension can be joined to a fact more than once, each time in a different role. A government award has a **buyer** and a **supplier**, and both are companies:

```sql
from fact_tender_award a
join dim_company buyer    on buyer.company_key    = a.buyer_company_key
join dim_company supplier on supplier.company_key = a.supplier_company_key
```

The same table, given two names in the query. Dates do the same: an ad's posting date and an award's date both point to `dim_date`. Keeping one company table, rather than separate buyer and supplier tables, means a company's details live in one place even when it buys in one fact and sells in another.

### The unknown member

A fact sometimes refers to something the dimension does not contain: most suppliers in the awards never posted a job ad. Leaving the key empty is dangerous, because an inner join drops every row whose key finds no match, silently. The standard answer is one special dimension row, here "Not in job ads", and every such fact points to it. Every fact row then always finds its dimension, and a test can prove it.

### Degenerate dimensions

Some keys belong on the fact but have nothing to describe: `ad_id` and `posting_id`. They have no dimension table; they live on the fact itself, and are used to count (`count(distinct posting_id)`) and to reach the bridge and the labels. That is a **degenerate dimension**.

### Attribute on the fact, or a dimension of its own?

Seniority has six values. A `dim_seniority` table would add a join and nothing else. Short descriptions that belong to one fact row stay on the fact; a dimension earns its place when it carries several attributes, is shared between facts, or changes on its own (companies, dates).

### Grain mistakes are the expensive ones

The awards file has 18,464 rows but 12,052 tenders, because a tender split among suppliers has a row per supplier. `count(*)` would overstate purchasing by about half, and nothing would look broken. Writing the grain into each table's description, and counting the right key, is the defence.

### Proving the model

A star schema is finished when it answers a real question simply, and when its numbers agree with the layer below. Here: one query of five tables answered ERP demand by industry; tests checked every gold table against its silver source and every foreign key against its dimension. Reading the answer also mattered: "Apple Inc." under Education exposed a wrong match that no test had caught.

### Glossary

| Term | Plain meaning |
|---|---|
| Role-playing dimension | One dimension joined to a fact more than once, in different roles |
| Unknown member | A dimension row standing for "not known", so facts never have empty keys |
| Degenerate dimension | A key kept on the fact with no dimension table, such as an ad id |
| Mart | A small table shaped for one purpose, such as weekly market demand |
| Reconciliation | Checking that totals agree between layers |
| Lineage | The map of which tables each table is built from |
| Analysis (dbt) | A saved question: SQL dbt compiles but does not build as a table |

---

## 14. Running a data pipeline by itself: automation, test gates and alarm fatigue

### From "works on my laptop" to "runs every morning"

A pipeline that only runs when someone types a command is a project; one that runs on a schedule, checks itself and stops itself when something is wrong is a product. The usual name, borrowed from software, is **CI/CD**: continuous integration (every change is built and tested automatically) and continuous delivery (anything that passes is released automatically).

Here, every morning:

```
collect  →  install pinned tools  →  build the warehouse  →  run every test  →  export  →  keep
                                                                  │
                                                     any error: stop, export nothing, email
```

### The test gate

The key idea is that **publishing depends on the tests passing**. `dbt build` returns an error code if any error-level test fails, and the workflow skips every later step. Bad data does not reach the product; the owner gets an email instead. This is why tests were written from step 2 onwards: without them, automation would publish mistakes faster.

### Reproducible environments

The laptop and GitHub's machine must build identical results. Three things make that true:
- **Pinned versions** (`requirements.txt`): the same dbt and DuckDB everywhere
- **Rebuild from raw**: the warehouse is never patched, always rebuilt, so it cannot drift
- **Explicit time zones and paths**: no rule depends on the computer it runs on (steps 2 and 3)

The first run on GitHub passed the same 163 checks as the laptop, which is the evidence.

### Caching

The company register is 172 MB and changes monthly. Downloading it every morning would waste time and be impolite to the provider. A **cache** keyed by the month keeps it between runs: the first run of each month downloads, every other run reuses.

### Alarm fatigue

A warning that appears every day and is always explained away teaches everyone to ignore warnings, and then the real one is missed. The fix is not to delete the check but to **acknowledge** the known case, with a written explanation, so the check stays sharp. The first build after acknowledging the 6 October gap had zero warnings; from now on, a warning always means something new.

### A data product, not a data dump

What leaves the pipeline is designed like any product: who uses it, what they need, and what must never be in it. Here it is three small files, about 400 KB, with no raw descriptions, no salary and no personal details, and a test that fails if any of those ever appear. Privacy and licence compliance are enforced by the build, not by remembering.

### Glossary

| Term | Plain meaning |
|---|---|
| CI/CD | Building, testing and releasing automatically on every change or schedule |
| Workflow | GitHub's list of jobs and steps to run, written in YAML |
| Test gate | A rule that later steps run only if the tests pass |
| Artifact | A file a workflow run keeps, downloadable from the run's page |
| Cache | Saved files reused between runs to avoid repeating slow work |
| Pinned version | An exact version number, so every machine installs the same software |
| Alarm fatigue | Ignoring alerts because they are usually unimportant |
| Data product | A deliberately designed dataset for a specific audience |

---

## 15. Label quality: why who labels, and how, decides what you can measure

### Labels are measurements too

Every model in this project is judged against hand labels, so the labels set the ceiling on what can be claimed. If the labels are wrong in a consistent direction, every number built on them is wrong in that direction, and nothing in the data warns you. Labels need the same scrutiny as any other data.

### Three ways labels go wrong here

**Anchoring.** When you read someone else's answer before forming your own, you check whether it sounds reasonable rather than working it out. Reviewing 250 drafted labels, every one was accepted; labelling the same ads blind changed 22 of the 37 buyers. The fix is blind labelling: no suggested answer, no earlier label, nothing to anchor on.

**A confident shortcut.** The drafted labels applied one rule consistently: an end-user company plus a keyword meant "buyer". It skipped the guide's third step, whether the role itself runs a business system. Consistency made the error look trustworthy: 31 of 37 buyers had the same written reason. A shortcut applied consistently is still a shortcut.

**Speed.** A fast first pass at the test set marked 49% of ads as buyers and none as unsure; the careful pass marked 5.6% and 4.4%. Rushing pushes judgements towards the easy answer.

### Grading an AI with an AI

If a classifier is an AI model and its answer key was drafted by another AI, the test partly measures whether two AIs share habits. Both may make the same mistake and agree on it, so the classifier looks better than it is. Independent human labels avoid that.

### How to tell labels are trustworthy

| Check | What it measures | Here |
|---|---|---|
| **Inter-rater agreement** | Do two people, labelling blind, agree? | 92% on buyer or not, kappa 0.71 (September) |
| **Test-retest reliability** | Does one person agree with themselves later? | 50 of 50 the same after a month, kappa 1.00 |
| **Plausibility** | Does the share of each label make sense against other samples? | 49% buyers in a fast pass was implausible; 4.4% and 6.5% agree with each other |
| **Rule audit** | Do the labels follow the written guide? | System-titled "not a buyer" answers were staffing firms and consultancies, as the guide says |

### Rules that keep a test set honest

- **Decide the decision rule before seeing the result.** The relabel's acceptance range (3.4% to 9.2%) was written down before labelling began
- **Seal it.** The test set is used once, for all models together; nothing is tuned on it
- **Keep history, mark what is official.** The draft round stays in the record, labelled as a draft; it is not deleted and not presented as something it was not

### Glossary

| Term | Plain meaning |
|---|---|
| Blind labelling | Labelling without seeing anyone else's answer |
| Anchoring | Being pulled towards an answer you saw first |
| Inter-rater agreement | How often two labellers give the same answer |
| Test-retest reliability | How often one labeller gives the same answer again later |
| Answer key | The labels a model is graded against |
| Sealed test set | Labelled data kept untouched until one final evaluation |
| Label provenance | Who made each label and how; recorded so results can be interpreted |

---

## 16. A first text classifier: TF-IDF, logistic regression and honest cross-validation

### Turning text into numbers: TF-IDF

A model cannot read words, so each ad becomes a list of numbers, one per word or two-word phrase in the vocabulary. **TF-IDF** gives each word a score that is high when the word appears in this ad (term frequency) and rare across all ads (inverse document frequency). "The" scores near zero everywhere; "SuccessFactors" scores high in the few ads that mention it. Title and description are scored separately, because a word in the title says more about the role.

### Learning weights: logistic regression

**Logistic regression** learns one weight per feature. An ad's score is the sum of its features times their weights, squeezed into a probability between 0 and 1. A positive weight pushes towards "buyer", a negative one away. Because the weights can be read, the model can be explained: here "systems" (+4.6) and "SAP" (+4.2) push towards buyer, a recruitment-agency registration (-2.4) away. That makes it a good first model: cheap, fast and transparent.

**Class imbalance.** With 23 buyers in 300, a model that always says "not a buyer" is 92% accurate and useless. **Balanced class weights** make each buyer count as much as about twelve non-buyers during learning.

**Regularisation** (the setting C) stops the model trusting any one word too much. It is the main defence against memorising a small training set.

### Overfitting and cross-validation

A model scored on the ads it learned from looks brilliant and tells you nothing. **Cross-validation** splits the 300 into 5 parts, trains on 4 and scores the fifth, five times, so every ad is scored by a model that never saw it. Repeating with 10 different splits steadies the result.

**Nested cross-validation** goes one step further. Choosing C by whichever value scores best on the same folds used for reporting is a quiet form of cheating. So C is chosen by a second, inner cross-validation inside each training part only, and the outer folds stay untouched for scoring.

### Measuring a ranking

| Measure | Meaning | Here |
|---|---|---|
| **Precision at k** | Of the top k ads, how many are buyers | Top 20: 50% |
| **Average precision** | Precision averaged down the whole ranking; a random ranking scores the base rate | 0.54 against 0.08 |
| **Recall** | Of all buyers, how many the model flags | 87% at rung 1's flag rate |

For a salesperson, precision at the top matters most: the first page of leads should be real.

### The garden of forking paths

Try enough variants on the same small data and one will look good by chance. The defences used here: freeze the design before scoring; test a new idea once, label it exploratory and record it whatever the result (rules in front of the model made it worse); and keep the sealed test set for one final comparison.

### Glossary

| Term | Plain meaning |
|---|---|
| TF-IDF | A word's score: frequent in this ad, rare across ads |
| Feature | One number describing an ad, such as a word's score or a flag |
| Logistic regression | A model that adds up weighted features into a probability |
| Class imbalance | One answer much rarer than the other, here buyers |
| Regularisation | A penalty that stops a model relying on any one feature too much |
| Overfitting | Learning the training examples rather than the pattern |
| Cross-validation | Scoring each ad with a model trained without it |
| Nested cross-validation | Choosing settings inside each training part, so the scoring stays clean |
| Average precision | How well a ranking puts buyers near the top, averaged over the whole list |
| Garden of forking paths | Trying many variants until one looks good by chance |

---

## 17. Choosing an AI provider: cost, volume and the fine print

### The question is never just "is it free?"

A provider is only usable if it passes several tests at once. Here, four:

| Test | Question | Why it matters |
|---|---|---|
| **Cost** | Free permanently, or a trial that ends? | Trial credits run out; the pipeline runs every day |
| **Volume** | Does the free allowance cover the daily workload? | A limit of 50 requests a day is useless for 400 ads |
| **Data use** | Does the provider train on, keep or let people read what you send? | The content may belong to someone else, here Adzuna |
| **Permitted use** | Do the terms allow ongoing use, or only evaluation? | "Evaluation only" forbids exactly what a pipeline does |

### Work out volume from published prices

Providers publish a cost per model per million tokens. Multiply by your workload to see whether it fits:

> 400 ads a day × (1,500 tokens in × input rate + 50 tokens out × output rate) = units a day

On Cloudflare, Qwen3 30B costs about 8.5 neurons per ad, so 400 ads use about 3,400 of the 10,000 free neurons. Llama 3.3 70B costs about 50 per ad, which would exceed the allowance. The same arithmetic shows a paid option's real monthly cost: DeepSeek at our volume is about $3 to $6.

### Read the terms, not the summaries

Blog posts and lists disagreed with each other on almost every free limit. The deciding facts came from each provider's own terms, and several attractive offers failed there:

- A free tier that uses your content to improve its products and allows human review
- Generous free models licensed "for internal testing and evaluation purposes, not in production", which also keep your content to train their models
- A daily token cap hidden behind a generous-sounding request limit

### Red flags with "free API keys"

| Offer | What it usually is |
|---|---|
| A list of providers' free tiers | Legitimate: you create your own key |
| Free access through a project that uses other websites | Reverse-engineering; breaks terms, breaks without warning |
| Keys shared in a repository or post | Someone else's leaked or stolen credentials; using them is unauthorised access |

### Plan for the free tier running out

Free tiers change. The design here assumes they will: the model version is pinned, each ad is classified once and cached, and if the allowance runs out the ad falls back to the project's own model and is marked. The system degrades gracefully instead of stopping or starting to charge.

### Glossary

| Term | Plain meaning |
|---|---|
| Free tier | A permanent no-cost allowance, as opposed to trial credits that run out |
| Rate limit | The most requests (or tokens) allowed per minute, hour or day |
| Token | A piece of a word; AI services count and charge text in tokens |
| Neuron | Cloudflare's unit for metering AI usage; 10,000 a day are free |
| Data use terms | What a provider may do with what you send: keep it, train on it, let people read it |
| Graceful degradation | Falling back to a simpler method when a service is unavailable, instead of failing |

---

## 18. Using a language model as a classifier, and judging it fairly

### The prompt is the model

A large language model is not trained on our labels. Its "model" for this task is the **prompt**: the instructions it is given on every call. Here the prompt is the labelling guide condensed, followed by one ad, with an instruction to answer in a fixed JSON shape. Changing the prompt changes the classifier, so the prompt is versioned like code (`analysis/llm_prompt.md`, version 1) and every answer is stored with the version that produced it.

### Making it repeatable

- **Temperature 0:** the model picks its most likely answer instead of varying it
- **A fixed answer shape:** `{"label": ..., "reason": ...}`, checked on every reply; an invalid reply is retried once, then counted as Unsure
- **A pinned model version**, so the classifier cannot change underneath the results
- **A cache** keyed by ad, set-up and prompt version: no ad is ever paid for twice, and the results can be re-scored at any time

### Reasoning ("thinking") is a setting, not a free upgrade

Some models write hidden reasoning before answering. It costs output tokens, so here three to five times more per ad, and it did not reliably help: it lifted Gemma's F1 from 0.68 to 0.79 but lowered Qwen's from 0.75 to 0.67, because Qwen argued itself into calling more ordinary roles buyers. Long reasoning also ran out of room before the answer 12 times. Whether reasoning helps depends on the model and the task; measure it.

### Cost is part of the score

A classifier that runs every day must fit its budget. Each set-up's cost was measured per ad (in Cloudflare's neurons) and the choice rule made cost explicit: the best F1 wins, unless another is within 0.05 and cheaper, and anything that cannot fit the daily free allowance is ineligible. The highest scorer was ruled out on both counts.

### When the prompt has seen the data

Prompt version 1 included rules written after studying the training ads. That is a form of tuning on the training set, so the training score is likely optimistic. The defence is the same as for any model: freeze the prompt, then test once on data it has never seen, the sealed set.

### Glossary

| Term | Plain meaning |
|---|---|
| Prompt | The instructions sent to a language model with every request |
| Prompt version | A numbered, frozen copy of the prompt, so results can be traced to it |
| Temperature | How much a model varies its answers; 0 means as consistent as possible |
| Structured output | A required answer format, such as JSON, checked automatically |
| Reasoning ("thinking") | Hidden working-out a model writes before its answer; costs tokens |
| F1 | One score combining precision and recall; high only when both are high |
| Cache | Stored answers, so the same question is never paid for twice |

---

## 19. The final exam: reading a score from a sealed test set

### Why the test score is lower, and why that is normal

A model is always shaped by the data used to build it, so its score on that data is **optimistic**. Here the AI model scored 61% precision on the training ads and 38.5% on the sealed ones. Part of the gap is that its prompt was written while studying the training ads (a mild form of **overfitting**, or **leakage**); part is chance. The sealed score is the honest one, and it is the one quoted.

### Precision depends on how rare the target is

Precision asks "of my flags, how many are right?", so it falls when real cases are rarer, even if the model is just as skilled. The test set had 5.6% buyers against 7.7% in training. When comparing precision across data sets, check the base rate first.

### Small numbers need ranges

With 14 buyers, one ad more or less moves precision by several points. Every figure is given with a 95% range (a Wilson interval), and one model is said to beat another only when their ranges do not overlap. It is a strict test, which is the point: "ahead, not proven" is an honest outcome.

### Compare at the same workload

A model that flags 146 ads and one that flags 26 cannot be compared on precision alone. Ranking models can be cut at any point, so the text model was also scored flagging exactly as many ads as the AI did. This was decided before scoring, so it is not a forking path.

### Don't fix the model after the exam

The error analysis suggested an improvement that looks good on the test set. Adopting it now would make the sealed score meaningless, since the test would have helped build the model. The idea is recorded and will be judged on newly labelled ads.

### Glossary

| Term | Plain meaning |
|---|---|
| Sealed test set | Labelled data kept unseen until one final scoring |
| Optimism | How much better a model looks on the data it was built from than on new data |
| Leakage | Information from the evaluation data getting into the model, inflating its score |
| Base rate | How common the target is; here, the share of ads from real buyers |
| Wilson interval | A 95% range for a proportion that behaves well with small counts |
| Same-workload comparison | Comparing models when each flags the same number of items |
| Tuning on the test set | Changing a model because of its test results; it invalidates the test |

---

## 20. Putting a model into daily use

A model that scores well in a notebook is not yet useful. Running it every day, on new data, unattended, needs a few habits, often grouped under the name **MLOps**.

### Use the tested artefact, not a copy of the idea

The daily pipeline loads the exact model file that was tested (checked by its SHA-256 fingerprint) and imports the exact classifier code, rather than re-implementing it. When code was reorganised so the pipeline could share it, the final test was re-run and gave an identical report.

### Make every run safe to repeat (idempotent)

Each answer is appended to a file that is committed, and anything already in the file is skipped. Running the step twice, or after a crash, never pays for an ad twice or produces duplicates; a uniqueness test guards it.

### Budgets and graceful degradation

A guard counts the day's usage and stops before the free limit. If the credentials are missing or the provider is down, the AI step is skipped rather than failing the whole run: those postings show PENDING, and still have the cheaper model's score. A service that degrades gracefully keeps working, a bit less well, instead of stopping.

### A regression test for the model

`assert_predictions_reproduce_m5` re-checks every day that the stored predictions still give the sealed-test result. If someone changes the prompt, the model file or an input, the run fails loudly instead of quietly serving a different, untested model.

### Watch it on live data

Compare live behaviour with the test: here, the share of postings flagged (9.9% live against 10.4% on the test). A big gap would signal **drift**, live data that no longer looks like the data the model was tested on.

### Glossary

| Term | Plain meaning |
|---|---|
| MLOps | The practices for running models reliably in production |
| Artefact | The saved, versioned output of training, such as a model file |
| Idempotent | Safe to run again: repeating it changes nothing further |
| Graceful degradation | Keeping a reduced service when a part fails, instead of failing entirely |
| Regression test | A test that checks old, known results still come out the same |
| Drift | Live data changing so that a model's tested accuracy no longer holds |

---

## 21. Evaluation: judging a project against targets set in advance

### What the Evaluation phase is for

In CRISP-DM, Modelling ends with the best model; **Evaluation** asks whether that model answers the business question. A model can win every comparison and still fall short of what the business needed, so the result is checked against the **success criteria** written at the start.

### Don't move the goalposts

A target written before the results is a promise. Changing it afterwards ("85% was unrealistic, so let's say 30%") or quoting only the improvement ("seven times better!") hides the miss. The honest form: the target, the result, the status, and the context next to it, never instead of it.

### Absolute targets and relative targets

An **absolute** target ("precision of at least 0.85") depends on how hard the problem is, which is often unknown at the start. A **relative** target ("at least five times the keyword baseline") adapts to it, but needs the baseline measured first, properly. A useful habit: measure the baseline before committing to a number.

### The ceiling set by human agreement

When the "right answer" is a human judgement, how often careful humans agree (here kappa 0.71) is a practical ceiling for any model. A target above that ceiling cannot be met, however good the model.

### Reviewing the process

Evaluation also looks back at how the work was done: what went well, what went wrong, what to do differently. Mistakes stay in the record with what they taught, which is often what interviewers ask about.

### Glossary

| Term | Plain meaning |
|---|---|
| Success criteria | The measurable goals that say whether a project worked, set at the start |
| Moving the goalposts | Changing a target after seeing the results |
| Absolute target | A fixed number to reach, such as 85% precision |
| Relative target | An improvement over a baseline, such as five times better |
| Ceiling | The best result realistically possible, here set by human agreement |

---

## 22. Preparing data for a dashboard

### Calculate in the warehouse, display in the dashboard

A dashboard tool can calculate almost anything, but calculations hidden inside a dashboard are hard to test, easy to get subtly wrong, and lost if the tool changes. The habit used here: every number is calculated once, in the warehouse, with tests; the dashboard only shows it. This prepared layer is often called the **semantic layer** or the **presentation layer**.

### One grain per table

Each table answers questions at one level of detail, its **grain**: one row per posting, one row per company, one row per week, one row per method. Mixing grains in one table makes totals double-count.

### Write fields the way users read them

"Posted 3 times over 5 weeks" is more useful on screen than two dates. Preparing readable fields in the warehouse keeps the wording the same on every page.

### Reference figures belong in a seed, with a test

Some numbers are not calculated each day but published once, like a test result. Typed into a dashboard, a mistake would never be noticed. Stored in a **seed** (a small hand-written table in dbt) with a test that recalculates them from the source, a typing mistake fails the build. A test is only trusted once it has been seen to fail: here, a wrong figure was put in on purpose and the test caught it.

### Time zones

"Today" depends on where the computer is. A build in UTC and one in Singapore disagree for eight hours a day, so the project defines today as Singapore's date in one place, a macro, and uses it everywhere.

### Glossary

| Term | Plain meaning |
|---|---|
| Semantic layer | The prepared, tested tables a dashboard reads, with every number already calculated |
| Grain | What one row of a table stands for: a posting, a company, a week |
| Seed | A small hand-written table loaded by dbt, for reference values |
| Macro | A reusable piece of SQL, written once and used in many models |

## 23. Getting fresh data into a published dashboard

A dashboard is only as fresh as the last time it read its data. There are two ways to get new data in:
- **Push:** the pipeline sends rows into the dashboard tool through its API. Fast, but it ties the pipeline to one tool and usually needs a paid licence and an app registration
- **Pull:** the pipeline leaves files at a fixed address, and the dashboard tool fetches them on a schedule. Slower (a few times a day), but any tool can read a file, and nothing in the pipeline knows which tool is reading

Hiresight pulls: GitHub Actions will put the exported Parquet files on Cloudflare Pages, and Power BI's cloud reads them by web address on its scheduled refresh.

### Import and refresh

Power BI here works in **import mode**: at each refresh it copies the whole file into its own storage, and the report reads that copy. Visitors never touch the files, so the report is fast, but it shows the data as of the last refresh. The free tier allows up to 8 scheduled refreshes a day, and Microsoft does not promise exactly when each starts.

### Gateways

A **gateway** is a program on a company's own computer that lets Power BI's cloud reach data inside the company. It is needed only when the data is not reachable from the internet. Files at a public address need no gateway, so the laptop plays no part.

### Smoke tests with dummy data

Before real data uses a new route, a **smoke test** sends something harmless along it and checks it arrives. Stamping every test file with the time it was written makes the check unambiguous: if the card shows the new time, the new file arrived; if it shows the old one, something on the way cached or failed. Changing the file while nobody touches the dashboard proves the scheduled part, not just the button.

### Caching

Public pages are often served from a **cache**, a saved copy, so a change can take a while to appear. In this test it appeared within 25 minutes; the honest way to describe that is as one observation, with "last refreshed" shown on the page so users can judge for themselves.

### Glossary

| Term | Plain meaning |
|---|---|
| Push / pull | Who starts the transfer: the pipeline sending data, or the dashboard fetching it |
| Import mode | The dashboard keeps its own copy of the data, renewed at each refresh |
| Scheduled refresh | The dashboard tool fetching the data again at set times, with nobody clicking |
| Gateway | A program that lets a cloud service reach data on a private computer |
| Smoke test | A quick end-to-end check with harmless data before real use |
| Cache | A saved copy served instead of the original, so changes can lag |

## 24. Judging a ranked list: precision at k, and checking it blind

### Precision at k

A model's **precision** says what share of everything it flags is right. But people rarely read everything: they read the top of a list. **Precision at k** is the share of the top k items that are right, for example the top 20. A list can have modest overall precision and excellent precision at the top, if its ranking puts the surest cases first. Here: about 4 in 10 of all AI-flagged postings were buyers, but 18 of the top 20 were.

### Why the top is better

The top 20 combine two independent opinions: the AI said "buyer", and the text model, trained differently, gave a very high score. When two different methods agree, a mistake by one is less likely to be matched by the other. Keeping one posting per company also removes duplicates, so 20 rows means 20 different companies.

### Blind mixing

If the person checking knows every item is the model's pick, they may judge kindly without meaning to. Mixing the picks with the same number of random items, shuffling, and hiding which is which removes that bias. The random items also give a **comparison group** for free: what an unranked list from the same week would have held.

### Small samples, wide ranges

18 of 20 is 90%, but with only 20 items the 95% **Wilson range** runs from 70% to 97%. A target of 80% is "met as written" (18 is at least 16), but the true rate could plausibly be below 80%. Saying both is the honest report; a bigger sample, or repeating the check over several weeks, narrows the range.

### Glossary

| Term | Plain meaning |
|---|---|
| Precision at k | The share of the top k items in a ranked list that are correct |
| Comparison group | Items treated the same way except for the thing being tested, to compare against |
| Blind check | Judging items without knowing which group each belongs to |
| Wilson range | A 95% range for a proportion that behaves well with small counts |

## 25. Reading counts over time: is it the world, or the measuring?

### A count has two causes

A weekly count of job ads can rise because more companies are hiring, or because more was collected: more search terms, a busier source, a cap that bit less. Before reading a rise as a trend, rule out the second cause.

### Control series

A **control series** measures the same source with something that should not change with the thing you care about. Here the collector also asks Adzuna for all new ads on the board, whatever the topic. If system-related ads rise exactly as the whole board rises, the board grew, not the demand for systems. Dividing one by the other gives a **normalised index**: here 100, 87 and 107 over three weeks, flat, even though the raw counts went from 3,667 to 4,653.

### Comparable periods

Only compare periods measured the same way. The first two weeks ran 11 search terms instead of 38, so they cannot be compared with later weeks at all, and the current week is still filling up.

### Counts and rates answer different questions

ERP has the most likely buyers (a **count**: where the volume is); IT service management has the highest share of buyers (a **rate**: where each ad is most likely to be real). A founder choosing a specialty needs both. Rates from small groups are unreliable, so they are compared only among groups of a reasonable size.

### Freezing questions before looking

Writing the questions down before running them prevents choosing, afterwards, the findings that happen to look good: the same idea as the sealed test set, applied to analysis.

### Glossary

| Term | Plain meaning |
|---|---|
| Control series | A second measurement from the same source that the effect being studied should not move |
| Normalised index | A count divided by a reference and scaled so one period equals 100 |
| Count / rate | How many, against what share |
| Comparable periods | Periods measured with the same method, so differences are real |

## 26. Writing limitations: three kinds of validity

A list of caveats is more useful when it says which claim each one weakens. Researchers group them three ways:

- **Construct validity: are we measuring the right thing?** Here, "a company hiring for a system project" stands in for "a company about to buy from a studio". The two overlap but are not the same, so a perfect classifier of the first would still miss some of the second
- **Internal validity: is the measurement itself sound?** Sample sizes, who labelled, whether the test was blind, whether anything was tuned after seeing results. Most of these can be improved with more careful work
- **External validity: does it hold elsewhere?** Other job boards, other countries, other months. These usually need more data or more time, not more care

For each limitation, the honest write-up says what it affects and what would reduce it, so a reader can judge how much to trust each number.

### Glossary

| Term | Plain meaning |
|---|---|
| Proxy | Something measurable that stands in for what you really care about |
| Construct validity | Whether the thing measured is the thing meant |
| Internal validity | Whether the measurement itself is trustworthy |
| External validity | Whether the result holds beyond the cases studied |

## 27. Evaluation from scratch: the four boxes, precision, recall, F1 and the sealed test

Written on 31 Oct 2026 after Abdelrahman asked for the evaluation explained from the very beginning, with the project's own numbers. Notes 18 to 21 and 24 use these ideas; this note builds them up from zero.

### The four boxes

Think of a model as a friend who reads job ads and points at some, saying "this one is a buyer". For every ad two things are true: what the friend said, and what is really true (known only because a person labelled the ad by hand). Two answers times two truths gives four boxes, the **confusion matrix**:

| | Really a buyer | Really not a buyer |
|---|---|---|
| **Model said "buyer"** | **True positive (TP):** right, a real buyer found | **False positive (FP):** a false alarm, a seller or an ordinary job |
| **Model said "not a buyer"** | **False negative (FN):** a real buyer missed | **True negative (TN):** right, correctly ignored |

How to read the names: **positive or negative** is what the model said ("buyer" is the positive answer); **true or false** is whether it was right.

### The project's real numbers (sealed test, 22 Oct 2026)

250 ads, labelled blind by Abdelrahman: 14 real buyers, 236 not. The AI model pointed at 26.

| | Really a buyer (14) | Really not a buyer (236) |
|---|---|---|
| **AI said "buyer" (26)** | TP = 10 | FP = 16 |
| **AI said "not a buyer" (224)** | FN = 4 | TN = 220 |

10 + 16 + 4 + 220 = 250. Every percentage in the evaluation comes from these four numbers.

### The formulas

| Measure | Question it answers | Formula | AI model |
|---|---|---|---|
| **Precision** | When it says buyer, how often is it right? | TP / (TP + FP) | 10 / 26 = **38.5%** |
| **Recall** | Of all the real buyers, how many did it find? | TP / (TP + FN) | 10 / 14 = **71%** |
| **F1** | One score that is high only when both are high | 2 x P x R / (P + R) | 2 x 0.385 x 0.714 / 1.099 = **0.50** |
| **Accuracy** | How many answers were right overall? | (TP + TN) / all | 230 / 250 = 92% (not used, see below) |

In human terms, precision 38.5% means: a founder who calls every lead reaches a real buyer about 4 times in 10.

**A fishing picture.** A lake holds 14 fish and 236 old boots. Precision: of everything in the net, how much is fish? Recall: of all the fish in the lake, how many are in the net?

### The trade-off

Keyword search "flags" every ad in the test (the test ads were all found by keywords): TP = 14, FP = 236, FN = 0, so recall is 100% and precision 14 / 250 = 5.6%. It catches every fish by dragging the whole lake. A bigger net raises recall and lowers precision; a pickier net does the opposite. For a founder with limited time, precision matters more, because every false lead is a wasted call. That is why keywords' F1 is only 0.11 despite perfect recall.

### Why accuracy is a trap here

A lazy model that answers "not a buyer" to every ad finds nothing and is useless, yet its accuracy is 236 / 250 = **94.4%**, higher than the AI model's 92%. When the thing you look for is rare (14 in 250), accuracy mostly rewards ignoring everything. This is called **class imbalance**, and it is why the project reports precision, recall and F1.

### The 95% range

38.5% rests on only 26 flags, so luck matters: another 250 ads might give 30% or 45%. The **Wilson range** says the true precision is very likely between 22% and 57%. Keywords' range is 3% to 9%. The ranges do not overlap, so the AI model is better for real, not by chance.

### Train and test, and how this project differs from the textbook split

The textbook idea is right: build on one part of the data, judge on a part the model has never seen. Three differences here:

1. **Only labelled data can be split.** The ~15,000 collected ads have no answers, so a model can neither learn from them nor be tested on them. The split is of the hand-labelled ads: 300 for training, 250 sealed for the test (about 55 to 45 rather than 70 to 30, so that the rare buyers would still number enough in the test, 14).
2. **Training more on the same data does not make a model better; it makes it memorise.** A student who memorises last year's paper scores 100% on it and fails a new one. That is **overfitting**. Here the AI model scored 61% precision on the training ads, whose study shaped its prompt, and 38.5% on the sealed ones, as predicted in writing before the test. The sealed number is the one quoted. To practise without touching the test, the text model used **cross-validation**: cut the 300 training ads into 5 pieces, train on 4, test on the fifth, rotate, so every piece serves once as a practice exam.
3. **The AI model was not trained at all.** Its makers trained it on vast amounts of text. The project gave it instructions (the labelling guide, condensed) and used the training ads to write them and to choose between four set-ups. The text model, a logistic regression, was genuinely trained on the 300 ads. The rule is the same for both: build with the training ads only, judge with the sealed ads only.

### What "sealed" means, and the steps actually taken

Sealed means locked in an envelope and opened once. Looking at the results, changing the model and testing again would turn the test into training data, like a teacher showing the exam and then setting the same exam.

1. 19 Oct: 250 ads labelled blind, before any model existed, and locked away (the code reads them only with a `--final` switch)
2. 300 training ads labelled blind
3. Every model built from the 300 only: keywords, registry rules, the text model (with cross-validation), the AI model (instructions written, set-up chosen)
4. Every design frozen and committed to git with a date, before the test
5. 22 Oct: the envelope opened once; each model judged the 250 ads, its answers compared with the labels, the four boxes filled, the measures calculated
6. The results reported as they came out, never re-run for a better number

| Model | Flagged | Real buyers among them | Precision | Recall | F1 |
|---|---|---|---|---|---|
| Keywords | 250 | 14 | 5.6% | 100% | 0.11 |
| Registry rules | 146 | 12 | 8.2% | 86% | 0.15 |
| Text model | 26 | 6 | 23.1% | 43% | 0.30 |
| **AI model** | **26** | **10** | **38.5%** | **71%** | **0.50** |

### Why the 85% target was missed, and reported as missed

The target was written on day one, from a quick early count suggesting keywords were 16% precise. The blind labels showed about 5%. From 5%, reaching 38.5% is a sevenfold gain, but 85% was never close. Careful human labellers also disagree on some ads (kappa 0.71), and a model cannot be surer than the people grading it. Changing the target afterwards would be **moving the goalposts**, so the miss is reported beside the improvement.

### Why the weekly top 20 scores 90% while the model scores 38.5%

38.5% is precision over **all** the model's flags. 90% (18 of 20) is **precision at 20**: only the top of a list sorted by the text model's confidence, one lead per company. The top of a sorted list holds the surest picks, and it is what a founder actually reads. A random 20 from the same week held 3 buyers.

### In one paragraph, for an interview

> "I measured the models with precision and recall rather than accuracy, because buyers are rare: only 14 of my 250 test ads were buyers, so a model that never says 'buyer' would score 94% accuracy and be useless. Precision answers 'when it says buyer, how often is it right?', and recall answers 'of all the real buyers, how many did it find?' I labelled 250 ads blind before building anything and sealed them; all development happened on 300 other training ads, and every design was frozen in git before I opened the test set once. The AI model flagged 26 ads, 10 of them real buyers: 38.5% precision and 71% recall, against 5.6% for keywords. On the training ads it had scored 61%, which I'd predicted was optimistic because I shaped its prompt on them, so I quote the sealed number. It missed my original 85% target, because that target assumed a 16% baseline that turned out to be 5%, and I report the miss as a miss."

### Glossary

| Term | Plain meaning |
|---|---|
| Positive / negative | What the model answered: "buyer" or "not a buyer" |
| True / false (in TP, FP...) | Whether that answer was right |
| Confusion matrix | The four-box table of right and wrong answers |
| Precision | Of the model's "buyer" answers, the share that were right |
| Recall | Of the real buyers, the share the model found |
| F1 | A combined score, high only when precision and recall are both high |
| Accuracy | The share of all answers that were right; misleading when the target is rare |
| Class imbalance | One answer being far rarer than the other (14 buyers in 250) |
| Overfitting | Doing well on the data used to build a model because it memorised it, not because it learned |
| Cross-validation | Rotating practice exams cut from the training data |
| Sealed test set | Labelled data locked away and used once, for the final judgement |
| Precision at k | Precision over the top k items of a ranked list |
| Wilson range | A 95% range for a proportion that behaves well with small counts |
| Moving the goalposts | Changing a target after seeing the result |

## 28. The whole project, told to a CTO

Written on 31 Oct 2026, when Abdelrahman asked how to answer an interviewer who says "walk me through this project, from the start to the end": tools, functions, SQL, testing, modelling, evaluation, and how it runs and updates itself. It is a rehearsal script in his voice, and it ties together the techniques in notes 1 to 27.

### The problem

Companies that sell or implement business software (ERP, CRM, HR systems) spend most of their sales effort finding out who is about to buy. Companies announce it without meaning to: when a company is about to put in SAP or Salesforce, it hires for it. A job ad for an "SAP S/4HANA migration lead" is a public buying signal. Hiresight reads job ads every day, works out which ones come from a company genuinely buying a system, and turns them into a weekly list of leads for business owners and business developers. Two rules shaped every decision: it has to be free to run, and every number has to be honest. The method is CRISP-DM (business understanding, data understanding, data preparation, modelling, evaluation, deployment), with a build log entry for every step: what, why, and the alternatives rejected.

### Proving the data exists first

Before writing real code, every candidate data source was tested. Most failed on access or legality, and LinkedIn scraping was ruled out on principle. Adzuna's public API passed. The same probe showed the central problem: of 500 ads mentioning business systems, most came from software vendors and recruitment agencies, the sellers, not the buyers. Keyword matching alone would mostly find the user's competitors.

### Collection

Adzuna returns only ads that are live today, with no history to download, so the first thing built was a **collector**: a Python script calling the API with 38 search terms (ERP, SAP, Salesforce, HRIS, ServiceNow and others) and saving every response untouched, gzipped, one file per term per day under `data/raw/year/month/day/`. That is **ELT**: load raw, transform later, so improved cleaning can rebuild all history. It runs on **GitHub Actions**, free and independent of the laptop: a morning run, and an evening run that exits at once without using any API calls if the day is complete. Each run asks for a two-day window, so one failed run loses nothing, as proved on 6 October when GitHub shut a runner down mid-job. A **control series**, the newest ads with no keyword, separates real demand changes from the whole board getting busier. API keys live in GitHub's encrypted secrets.

### The warehouse: dbt and DuckDB in layers

**dbt Core** with **DuckDB**: dbt for SQL models, tests, lineage and documentation; DuckDB as a free database in a single file. Medallion layers: bronze, silver, gold, plus a small product layer.

- **Bronze** exposes the raw JSON without cleaning. Letting DuckDB guess the nested structure ran out of memory; JSON arrows took 88 seconds; reading the top level and converting each file once with `from_json` against a written structure takes 0.2 seconds, and a new Adzuna field cannot break it
- **Silver** cleans from questions: write the question, check the data, act only on a real problem, log every question. Duplicates: `qualify row_number() over (partition by ad_id order by ...) = 1` (QUALIFY filters on a window function without a subquery), after saving every matching search term to a **bridge table**. Tracking tags removed with `replace` and `regexp_replace`; emails removed, with a test proving none survive. The UTC to Singapore conversion moved 63% of ads to the next day, which led to the finding that Adzuna's times are overnight import times, so dates are accurate to about a day
- **Reposts:** word overlap of descriptions, chosen after testing on hand-judged pairs: Jaro-Winkler rated two different jobs 0.90 similar; edit distance failed because the 500-character cut shifts text; `levenshtein` counts bytes while `length` counts characters. Reposts grouped with **gaps and islands**: `lag()` to compare with the previous ad, a running `sum() over (...)` to number postings
- **Entity resolution:** 4,085 spellings resolved in passes, safest first, through one shared **macro** used on ads, the register and government contracts alike. Fuzzy matching rejected as a merge rule ("Singapore Pools" and "Singapore Post" scored 96%)
- **Enrichment:** ACRA, the company register (2.39 million names with industry codes), and GeBIZ, five years of government purchases, matched by a ladder with a confidence on each match. The first rate, 76%, was one in five wrong on reading samples; tightened, the defensible rate is 62.6%. The register gives hard evidence of sellers: employment agencies, IT vendors, government IT suppliers
- **Gold** is a **star schema**: facts for job ads, labels and government awards; dimensions for company, date and search term; the company dimension **role-playing** buyer and supplier; an **unknown member** so inner joins never drop rows
- **Product** is the only layer exported: no descriptions, no salaries, Adzuna's link and credit on every row

### Testing

209 checks run on every build: generic dbt tests (`unique`, `not_null`, `accepted_values`, `relationships`); reconciliation (silver against bronze, row for row); collection health (API errors, an empty control query, two missing days in a row, low volume, **source freshness**); and **pinned tests** on the labelling baseline and Cohen's kappa, recalculated in SQL to match the earlier Python exactly, then proved by changing one label and watching the build fail. Errors stop the export and send an email; warnings inform, and known incidents sit in a seed so warnings stay meaningful.

### Labels

Five classes (buyer, vendor, agency, consultancy, not a signal), the official ones Abdelrahman's, given blind. The September round was an AI-assisted first draft, kept on record and replaced by a blind relabel of 300 training ads; the same 50 ads labelled a month apart agreed on all 50. A **sealed test set** of 250 was labelled before any model and used once; every design was committed to git before scoring. The blind labels showed keyword matching is only 4% to 6% precise.

### Modelling: cheapest first

1. **Keywords:** 5.6% precise on the sealed set
2. **Registry rules** in SQL (drop registered recruiters, IT vendors, government IT suppliers): 94% of removals correct, yet precision barely moved, because most non-buyers are ordinary companies whose roles mention SAP in passing. The evidence became model inputs instead of filters
3. **Own text model** in scikit-learn: TF-IDF on title and description separately (words and two-word phrases), plus registry evidence, into a **logistic regression** with balanced class weights (23 buyers in 300); regularisation chosen by **nested cross-validation**, 5 folds repeated 10 times; saved with joblib and frozen. Its strongest words: "systems", "SAP", "governance", "finance systems"
4. **AI model:** about 15 free providers checked against their own terms, those that train on inputs or allow human review rejected, **Cloudflare Workers AI** chosen. **Qwen3 30B** given the labelling guide as its prompt, answering in JSON with a reason; four set-ups compared, the cheapest good enough chosen by a rule written before scoring, about 4 neurons an ad

### Evaluation

On the sealed set the AI model flagged 26 ads, 10 real buyers: 38.5% precision (Wilson range 22% to 57%), 71% recall, about seven times keywords, ranges not overlapping. Training had shown 61%, predicted in writing to be optimistic; the sealed number is quoted. Targets judged as written: pipeline reliability met (43 of 44 runs); 85% precision missed; weekly top 20 met (18 of 20, blind, against 3 of 20 random, both misses sellers); founder's shortlisting time open. Six findings written as SQL in dbt `analyses/`: 39% of keyword postings come from sellers or hidden employers; ERP has the most buyers; new buyer companies appear every week; 15 government agencies are buying; the heaviest hirers are vendors and implementation firms, partners or competitors rather than leads. An apparent demand surge was the collection growing from 11 to 38 terms, caught with a board index. 11 limitations written up.

### Production

Each GitHub Actions run: collect; build and test the warehouse; predict (the frozen text model scores every new ad free, the AI labels new postings newest first until a **budget guard** stops at 9,000 neurons a day); rebuild and test with predictions; export **Parquet**. Predictions are append-only files committed to git, so no ad is paid for twice. A failed error-level check stops the export and emails. A full rebuild takes about two minutes. One incident logged openly: the guard on GitHub could not see laptop calls made the same day, so one run went about 2,500 neurons over; fixed with one shared usage count checked against Cloudflare's own figure.

### Going live

Power BI never connects to GitHub; it reads files. The free route, proven with dummy files: Actions uploads the Parquet files to **Cloudflare Pages** (no payment card); **Power BI's cloud** reads them by web address on a scheduled refresh with no gateway; **Publish to web** shows the report without sign-in. A change reached the public link within 25 minutes with nobody clicking. In Power Query, one parameter and one function read every table, so moving from laptop to web changes one line, using `Web.Contents` with `RelativePath` because the cloud refuses to refresh an address assembled at run time. DAX measures such as "new buyers this week" use `EXCEPT` to subtract earlier weeks' companies. Fluent design, so the report and website read as one product. Status at the time of writing: pipeline running daily, route proven, the real dashboard being built on private data, public launch waiting for Adzuna's written permission.

### Lessons

The hard part of a classifier is the definition, not the model: who counts as a buyer had to be settled by hand first. The most valuable tests are the ones that can make you look bad: a sealed test set, targets judged as written, a hand check of what users see. Cheap first: each expensive step had to beat the cheaper one on the same honest measure.

### Tools in one line

Python (requests, gzip, scikit-learn, pandas, joblib); SQL in DuckDB through dbt Core; GitHub Actions; Cloudflare Workers AI (Qwen3 30B); Cloudflare Pages; Power BI (Power Query M, DAX); ACRA and GeBIZ open data; git as the audit trail.

### Notes for saying it aloud

- Say "the live route is proven; the public launch waits for the data provider's permission", not "it is live"
- Quote 38.5% as the model's precision; 90% is the hand-checked top 20 only
- Never present the September draft labels as blind human labels

### Glossary

| Term | Plain meaning |
|---|---|
| CRISP-DM | A standard six-phase method for data projects |
| ELT | Load raw data first, transform it later inside the warehouse |
| Medallion layers | Bronze (raw, typed), silver (cleaned), gold (modelled for analysis) |
| Control series | A measurement the effect under study should not move, used as a reference |
| Pinned test | A test that fixes a published figure, so any change to it fails the build |
| Budget guard | Code that stops paid calls before a free allowance is exceeded |
| Scheduled refresh | Power BI's cloud re-reading its data sources on a timetable |
| Publish to web | A Power BI link anyone can open without signing in |

## 29. Filter context in Power BI, and the cross-join trap

**The idea.** A Power BI measure is not a stored number. It is a small formula that runs again for every cell it appears in, and each time it sees a different **filter context**: the set of filters that apply to that cell (the slicers, the page filters, and the row and column the cell sits in). `[Likely buyer companies]` shows 301 in a card filtered to the week of 19 Oct, and 141 in the same card filtered to the latest week, because the formula is the same but its filter context changed.

**Two things this project ran into.**

1. **A filter you forget about is still there.** `New this week` asks "which buyer companies this week were not buyers in any earlier week?". Its "earlier weeks" step changed the week filter with `Postings[first_posted_week] < FirstWeek`. When the week slicer switched to a new column, `week_label`, that slicer's filter stayed in force inside the step: "earlier weeks, but only the latest week" is nothing, so every company looked new (141 instead of 67). The fix, `REMOVEFILTERS ( Postings[week_label] )`, lifts that one filter inside that one step. Lesson: when a measure changes a filter, ask which *other* filters still apply.

2. **The cross-join trap.** A table visual with columns from two tables (company name from Companies, job title from Postings) does not just follow the relationship. Power BI builds every company-and-posting pair, then keeps the pairs where at least one measure in the table has a value. The table had one measure, `Seller warning`, which only looked at the company. So any recruiter was "valid" next to any posting, and six recruiters appeared next to ST Engineering's job ad. The fix is to make the measure answer only when that company's own posting is in the row:

   ```dax
   IF (
       ISEMPTY ( Postings ),                   -- no posting of this company in this row
       BLANK (),                               -- so blank: the row is dropped
       IF ( ISBLANK ( Evidence ), "", "⚠ " & Evidence )   -- "" keeps a real row with no warning
   )
   ```

   `ISEMPTY ( Postings )` works because the row's filters (this company *and* this job title) both reach the Postings table; a pairing that never happened leaves it empty. The empty text `""` matters too: a blank would drop real rows, while `""` is "a value that shows nothing".

**How it was caught.** Not by looking: the page looked plausible. By an answer key written before the build (which companies should rank 1, 2, 3 in a given week). The rows did not match, and the mismatch led to the cause.

**Glossary**
- **Measure:** a formula evaluated per cell, not a stored column
- **Filter context:** all filters applying to one evaluation of a measure
- **`CALCULATE` / `CALCULATETABLE`:** run an expression with changed filters
- **`REMOVEFILTERS`:** remove filters from a column or table inside a `CALCULATE`
- **`ISEMPTY`:** true when a table has no rows under the current filters
- **`BLANK()`:** DAX's "no value"; rows where every measure is blank are hidden. Note `"" = BLANK()` is true in a comparison, but `ISBLANK ( "" )` is false
- **Cross-join:** every combination of two lists; here, every company with every posting
- **Answer key:** expected results written before building, so a check cannot be bent to fit what was built

## 30. Publishing from a private repository: allow-lists and scanning for real values

**The problem.** A private repository often holds things that must never be public: raw data under licence, labels with personal text, API keys. Making it public exposes not just today's files but every past commit.

**Three ideas that make publishing safe:**
1. **Build, don't strip.** Instead of copying everything and deleting the private parts, copy only what is listed as safe (an **allow-list**). A new private file is then left out by default. A **deny-list** does the opposite: it leaks the first file nobody remembered to list.
2. **Start a fresh history.** The public repository gets its own first commit. Rewriting the old history is possible, but one missed file means the leak is still there in a past commit.
3. **Scan for the real values, not just shapes.** Secret scanners look for patterns such as `ghp_...`. That misses keys with no recognisable shape. Reading the actual secret values from the local credential files and searching every file for them is a stronger check. The same trick finds copied data: cut every ad description into overlapping 50-character pieces, and any longer passage copied into a document must contain one of them.

**Glossary:**
- **Allow-list:** a list of what is permitted; everything else is refused. Fails safe.
- **Deny-list:** a list of what is forbidden; everything else is allowed. Fails open.
- **Git history:** every past version of every file. Deleting a file today does not remove it from history.
- **Shingles (n-grams of characters):** overlapping fixed-length pieces of text, used to detect copying.
