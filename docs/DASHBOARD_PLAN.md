# Dashboard plan

Written 22 Oct 2026, before anything is built: what each page is for, who uses it, and what it shows. Revised 24 Oct 2026 after review with Abdelrahman (see "Decisions" at the end). Tool: **Power BI**, chosen in step 8 (Publish to web works free from the APU account, viewers need no sign-in, refresh up to 8 times a day). Fallback: Apache Superset; the data path is the same for both.

## Who it is for

The dashboard is for the people who use the leads. The evaluation for hiring managers (targets, method comparison, ranges) lives in the final report and the repository, not here.

| Reader | What they need | Pages |
|---|---|---|
| **Founder or business development lead of a small software studio** (the main user) | Every Monday: who to contact this week, and why; and how far the leads can be trusted | 1 to 5 |

## Rules for every page

1. **Data only from the data product** (`data/product/`): Publish to web exposes the entire data model, not only what the charts show. No descriptions, salaries, contact details or labels
2. **One question per page**, and the page title answers it, for example "38 companies look ready to buy this week", not "Leads"
3. **AI-flagged is not confirmed.** Wherever buyers are counted: "AI-flagged: about 4 in 10 confirmed on a blind test"
4. **Market figures are Singapore only**, and say so; individual leads can be anywhere
5. **Fixed colours:** likely buyer in one colour, seller evidence in a muted warning colour, pending in grey; never red and green as the only difference
6. **Credit on every page:** *Job data: Jobs by Adzuna. ACRA and GeBIZ: data.gov.sg, Singapore Open Data Licence.* Plus "last refreshed" from the data

## The pages

### 1. This week's leads: "Who should I contact this week?"
For the founder, on Monday morning.
- **Reliability strip** at the top, always visible: "About 4 in 10 leads are confirmed buyers, about 7 times better than keyword search. Always open the ad before reaching out. ⚠ = registered recruiter or vendor."
- **Cards:** likely-buyer companies this week; how many are new (not flagged in earlier weeks); postings the AI has not reached yet
- **Lead table,** one row per company, ranked as in the E2 list (AI-flagged, highest text model score first): company, industry, the role's title, system family, the AI's one-line reason, a seller-evidence warning if the registers know the company as a recruiter, vendor or consultancy, and the link to the original ad, plus two recency columns:
  - **Posted:** "3 days ago" rather than a date; ads over 30 days old in grey. The collector never sees an ad again after its first two days (Q24), so whether an ad has closed is unknown; how long ago it was posted is the honest substitute
  - **Hiring for:** how long and how often the role has been advertised, from its reposts, for example "5 weeks, posted 3 times", or "new this week". A role reposted again and again suggests an urgent project
- **Filters:** week, system family, industry, seniority, and a switch to hide companies with seller evidence (off by default, so the list matches the one measured in E2)
- **Target measured here:** a founder shortlists 10 qualified targets in under 10 minutes. Test: Abdelrahman, with a timer, on a week he has not seen

### 2. Company profile (drill-through from page 1): "Is this company worth a call?"
For the founder, before reaching out.
- What the company is (ACRA industry, type, years registered) and how sure the registry match is
- Its keyword postings over time, by system family, each with the AI verdict, how long ago it was posted and a link to the ad; for a reposted role, a line such as "advertised 3 times since 15 Sep"
- Government side: GeBIZ IT contracts it awarded (a buyer) or won (a seller)
- Seller evidence, if any, stated plainly

### 3. Market: "Which systems are in demand, and where?" (Singapore only)
For the founder deciding what to specialise in.
- Weekly keyword postings by system family (line), finding F6
- AI-flagged buyer postings by industry: count and share of postings (bars), finding F2
- New likely-buyer companies per week, finding F3

### 4. Partners and public sector: "Who else could I work with?"
For the founder looking beyond direct sales.
- Consultancies and vendors hiring most for system work in the last 30 days: possible partners or subcontracting leads, finding F5
- Government agencies hiring for systems, with their GeBIZ IT purchases, finding F4

### 5. About this data: "How are these leads found, and how far can I trust them?"
For the founder who wants to know more before relying on the list. Plain words, no method names.
- **How we find them,** a three-step funnel: job ads mentioning a business system → without recruiters, vendors and consultancies → likely buyers after an AI reads each ad, finding F1
- **How reliable they are,** as dots: about 4 in 10 leads confirmed buyers, against about 1 in 18 for keyword search, measured on 250 ads judged by hand
- **Good to know:** check the ad before reaching out; we cannot tell whether an ad has closed, so look at how long ago it was posted; ⚠ marks registered recruiters and vendors; market figures cover Singapore only
- The data credits, the last-refreshed date, and a small link, "How this was measured", to the method write-up in the repository

## Data the dashboard needs

Already in the data product: `postings` (with `ai_verdict`, `ai_reason`, `text_model_score`), `companies` (with registry, GeBIZ and seller evidence, AI buyer counts), `market_weekly`.

To add, through dbt with the same safety test:
- **A week column** on postings (Monday of the week first posted, Singapore time), so every page filters on the same weeks
- **Recency on postings:** days since last posted, and days between first and last posted (with `ads_in_posting`, already there, this gives "Hiring for")
- **`product_signal_funnel`:** the counts for the page 5 funnel, by week
- **`product_reliability`:** the two published reliability figures (AI model 10 of 26 on the sealed test; keywords 14 of 250), as a small table written from `MODEL_COMPARISON.md`, so page 5 and the strip show the published numbers and never recompute them

## Order of work

1. Add the data above and test it
2. Build in **Power BI Desktop** on the laptop, from the exported Parquet files
3. Check each page against this plan; time the shortlisting test; capture each page for the report
4. **Publishing waits for Adzuna's written confirmation of public use.** Publish to web makes the model public, which is a public use of Adzuna's data. Then: GitHub Actions uploads the data product to Cloudflare Pages, next to the website, Power BI refreshes from it, and the report is embedded in the website. (Changed 25 Oct from Cloudflare R2, which needs a payment card on file; Pages is free without one. The route is tested with dummy files before any real data uses it.) **Route tested 29 Oct:** CSV and Parquet both refresh in Power BI's cloud from a Pages address with no gateway, and a scheduled refresh reached an anonymous visitor of the public link within 25 minutes (`BUILD_LOG.md` step 30)

## Not on the dashboard

Ad descriptions (Adzuna's text may not be republished), salaries, any contact detail or person's name, the hand labels, anything from the raw files, and the portfolio evaluation (targets met and missed, the four-method comparison), which belongs in the final report.

## Decisions (24 Oct 2026, with Abdelrahman)

1. **Page 5 is for users, not for hiring managers.** The first draft mixed both: a portfolio scorecard (targets, method comparison, ranges) and a user's question (how far can I trust this?). The scorecard moves to the final report and repository, where hiring managers look and where a missed target can be explained. Page 5 keeps the user's part, in plain words
2. **The reliability note appears twice:** a strip on page 1 that no one can miss, and page 5 for anyone who wants more. Reason: a user who believes every lead is a buyer will email all of them and lose trust; one who knows about 4 in 10 are confirmed checks each ad first
3. **Recency columns added** ("Posted", "Hiring for"): whether an ad has closed cannot be known, so how long ago it was posted, and how often it has been reposted, are shown instead

## Decisions (25 Oct 2026, with Abdelrahman)

4. **Look: Microsoft Fluent**, the design language of Power BI itself, chosen from five directions (payments-dashboard, dark product tool, block editor, sales CRM, Fluent). Reason: the embedded Power BI pages and the website look like one product, with no visible seam. Key values: text #242424, accent #0f6cbd, navigation #f0f0f0, canvas #fafafa, buyer green #0e700e, caution #9a3f00; Segoe UI with Noto Sans as the fallback; a left sidebar with a blue selection bar; white cards with a soft shadow. Every page is assembled from the same reusable blocks (sidebar, page header, reliability note, key numbers, lead table, trend chart, breakdown bars, company card)
5. **Name: Hiresight**, "See who is buying, from who is hiring." Chosen from Hiresight, Spendlight, Budgetline, Intentline and OpenIntent after searching each for companies already using it in sales or leads; Firstcall and Warmlist were dropped because they were taken. "Buyer Radar" remains the repository's working name until launch

## Build files (31 Oct 2026)

Option chosen with Abdelrahman: the code parts are generated as files, the pages are assembled by hand in Power BI Desktop. `dashboard/BUILD_GUIDE.md` (every click, with an answer key), `dashboard/hiresight_theme.json`, `dashboard/power_query.m` (one parameter and one function read all seven product files; one function body changes for the live version), `dashboard/measures.dax`. The data product gained what the pages need: `lead_rank_in_week` (the E2 list, verified identical for the week of 19 Oct), `posted_ago`, the system-family bridge, the funnel in long form and a status row. Power BI files hold a copy of the data and are git-ignored.


## Decisions (1 Nov 2026, with Abdelrahman)

6. **The pages are written by code.** Clicking every visual by hand proved slow, and Power BI's report format (PBIR) stores each page and visual as a JSON file. `dashboard/build_report.py` writes all five pages into the Power BI project (`hiresight.pbip`); the model built by hand in steps B to D is unchanged. A layout change is now one edit and one rerun
7. **The website carries the navigation (option B).** Each website page embeds one report page; the report has no sidebar. Considered: A, the report as the whole app with its own sidebar inside a thin website (fewer moving parts, filters carry across pages, already tested); C, no Power BI on the public site, DuckDB in the browser (fully open, more to build, kept for later). B chosen because Hiresight should feel like a website to business owners: its own menu, an address per page, text around each chart, a header that works on phones. Costs, and the answers: a page switch loads a new report session (the website preloads the other pages once the first is ready); filters do not carry across pages (each page answers its own question); drill-through to Company stays inside the Leads page, so it still works
8. **Adzuna's written permission received** (`docs/ADZUNA_PERMISSION.md`): titles, company names, ad links and AI-derived insights may be shown publicly, with "Powered by Adzuna" displayed prominently and a clickable link back. The credit changed from "Jobs by Adzuna" to "Powered by Adzuna", linked to adzuna.sg on every page. Publishing is now allowed; it is still done as a deliberate step, after the pages are checked against the answer key

## Decisions (4 Nov 2026, with Abdelrahman)

9. **The newest week says it is still filling.** The leads page opens on the latest week, which early in a week holds only a day or two (45 companies after two days, against 141 the week before), and reads like a fall in demand. Considered: opening on the last complete week until the current one has four days (hides the freshest leads, the most useful ones for outreach); a rolling last 7 days (changes what "this week" means on every page and in the weekly hand check). Chosen: keep the latest week and say so in the title, "so far in the week of 2 Nov 2026 (2 of 7 days)", from `Status[data_through]`
