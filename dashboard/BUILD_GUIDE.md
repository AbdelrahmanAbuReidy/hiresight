# Building the Hiresight dashboard in Power BI

Written 31 Oct 2026. Design: `docs/DASHBOARD_PLAN.md` (five pages, Fluent look, decisions 1 to 5).

**Who does what.** The parts that are code were prepared as files in this folder: the theme, the data connection and the measures. Power BI Desktop has no reliable way to load a whole report from outside, so the clicks are yours, in the order below. Nothing here is published: publishing waits for Adzuna's written permission.

| File | What it holds | Used in |
|---|---|---|
| `hiresight_theme.json` | Colours, fonts, card style (decision 4) | Step A |
| `power_query.m` | How Power BI reads the data files | Step B |
| `measures.dax` | Every count and sentence the pages show | Step D |
| `hiresight.pbix` (you create it) | The report itself, with a copy of the data inside | Git-ignored, never committed |

---

## Part 1. How the data reaches Power BI

Power BI never talks to GitHub. It reads **files**: the data product, seven Parquet files that the pipeline writes after every build.

**Now, while building (private):**

```
GitHub Actions (daily)              your laptop
collect -> dbt build -> export      git pull, dbt build, export
                                    -> data/product/*.parquet
                                    -> Power BI Desktop reads them from disk (File.Contents)
```

**Later, after Adzuna's permission (public), proven with dummy files on 29 Oct:**

```
GitHub Actions (daily)
collect -> dbt build -> export -> upload to Cloudflare Pages (https://.../data/*.parquet)
                                    -> Power BI's cloud downloads them on its schedule (Web.Contents)
                                    -> the public report and the website update by themselves
```

The only difference is one function, `GetProductTable`: today it reads from a folder, later from a web address. Every table, measure and page stays the same. That is why the connection is built as a parameter plus a function, not seven separate file paths.

**Since 2 Nov 2026 the model reads the live website.** The parameter is `DataUrl` (`https://hiresight.pages.dev/data/`), and each table has its own one-step query, `Parquet.Document(Web.Contents(DataUrl, [RelativePath = "postings.parquet"]))`, because the shared function caused a cyclic reference error on refresh (see `power_query.m`). The steps below record how it was first built by hand.

**Why Parquet:** it keeps the column types the warehouse wrote (a date stays a date, a number a number), it is compressed (the whole product is under 1 MB), and both Power BI and any other tool read it.

---

## Part 2. What was prepared in the warehouse (31 Oct)

Everything the pages show is computed and tested in dbt, so the dashboard only displays:

| Table in Power BI | File | One row per | Used for |
|---|---|---|---|
| Postings | `postings.parquet` | posting | Leads, verdicts, recency, the weekly lead rank |
| Companies | `companies.parquet` | company | Industry, seller warning, government buying |
| PostingSystems | `posting_systems.parquet` | posting and system family | The system-family filter |
| MarketWeekly | `market_weekly.parquet` | week and system family | Market page (Singapore only) |
| FunnelSteps | `funnel_steps.parquet` | week and funnel step | About this data |
| Reliability | `reliability.parquet` | method | The published reliability figures |
| Status | `status.parquet` | (one row) | "Last refreshed" and the credits |

New for the dashboard: `lead_rank_in_week` (the weekly lead list, exactly the list checked in E2: same 20 postings, same order), `posted_ago` ("8 days ago"), the bridge `PostingSystems`, the long funnel and the status row. Lists such as system families are written as text ("CRM, ERP") so Power BI reads them as plain columns.

---

## Part 3. The steps

### Before you start: which data to build on

**For the first build, use the files already in `data\product\`** (exported 31 Oct 2026, 15:29). The answer key in Step F matches exactly those files, so any difference is a building mistake, not new data.

Once the report passes Step F, refresh to the latest data whenever you like, in the project folder (VS Code terminal):

```bash
git pull
.venv/Scripts/dbt build --project-dir transform --profiles-dir transform
.venv/Scripts/python pipeline/export_product.py
```

The last line rewrites the files in `data\product\`; then **Home → Refresh** in Power BI Desktop. The numbers will move on from the answer key, as they should.

### Step A. A new report with the theme

1. Open **Power BI Desktop** → **Blank report**
2. **File → Save as** → `<repository folder>\dashboard\hiresight.pbix`
3. Ribbon **View → Themes** (the gallery's drop-down arrow) → **Browse for themes**; in newer versions the ribbon is **Design → Import theme** → choose `dashboard\hiresight_theme.json` → **Open**. A message says the theme was imported. The canvas turns light grey (#FAFAFA)

### Step B. Connect the data (Power Query)

1. Ribbon **Home → Transform data**. The Power Query Editor opens in its own window
2. **Home → Manage Parameters → New Parameter**, fill in:
   - **Name:** `DataFolder`
   - **Type:** Text
   - **Suggested Values:** Any value
   - **Current Value:** `<repository folder>\data\product\` (keep the backslash at the end)
   - **OK**
3. **Home → New Source → Blank Query**. Then **Home → Advanced Editor**, delete what is there, paste section 2 of `power_query.m` (the five lines starting `(name as text) as table =>`), **Done**
4. In the **Query Settings** pane on the right, under **Properties → Name**, rename the query `GetProductTable`. Its icon becomes **fx**: it is a function, not a table
5. Seven times: **Home → New Source → Blank Query**, click in the formula bar, replace `=` with the formula below, press **Enter**, then rename it in Query Settings:

   | Name | Formula |
   |---|---|
   | Postings | `= GetProductTable("postings")` |
   | Companies | `= GetProductTable("companies")` |
   | PostingSystems | `= GetProductTable("posting_systems")` |
   | MarketWeekly | `= GetProductTable("market_weekly")` |
   | FunnelSteps | `= GetProductTable("funnel_steps")` |
   | Reliability | `= GetProductTable("reliability")` |
   | Status | `= GetProductTable("status")` |

   Each shows a table preview. In Postings, the column header icon of `first_posted_week` is a calendar: the types came through
6. If a yellow bar asks about privacy levels or permission: **Continue**, tick **Ignore Privacy Levels checks for this file**, **Save**. If it asks how to access a file: **Local file → Connect**
7. **Home → Close & Apply**. Power BI loads the seven tables; the **Data** pane on the right lists them

### Step C. The model: how the tables connect

1. Left edge, the third icon: **Model view**. The tables appear as boxes, with lines for relationships Power BI guessed
2. Ribbon **Home → Manage relationships**. Keep exactly these two, delete any other, and add a missing one with **New relationship**:

   | From | To | Cardinality | Cross-filter direction |
   |---|---|---|---|
   | Postings `company_key` | Companies `company_key` | Many to one (*:1) | Single |
   | PostingSystems `posting_id` | Postings `posting_id` | Many to one (*:1) | **Both** |

   Why "Both" on the second: a filter on system family must flow from the bridge up to the postings. MarketWeekly, FunnelSteps, Reliability and Status stay unconnected: each is read on its own
3. Column settings (click the column in the Data pane, then the **Column tools** ribbon):
   - `Postings[ad_url]` → **Data category: Web URL**
   - `Postings[lead_rank_in_week]` → **Summarization: Don't summarize**
   - `Postings[first_posted_week]` → **Format: d mmm yyyy** (type it in the format box)
   - `FunnelSteps[step]` → **Sort by column: step_order**
   - `Reliability[confirmed_share]` → **Format: Percentage**, 0 decimals

### Step D. The measures, in one go

1. Left edge: **DAX query view** (the icon with a table and "DAX")
2. Paste the whole of `measures.dax`, press **Run** (or F5). The result grid shows one row: likely buyer companies, new this week, the reliability sentence and "Data through ..."
3. Above the `DEFINE` line, click **Update model with changes** and confirm. The 15 measures appear in the Data pane with a calculator icon, inside the tables named before the `[` in each line
4. Select `Share flagged` and `Confirmed share` in the Data pane → **Measure tools → Format: Percentage**

### Step E. The pages

Canvas: 1280 × 720 (the default). Build page 1 completely, then duplicate it (right-click its tab → **Duplicate page**) so the sidebar and footer carry over.

**Every page has (build once on page 1):**
- **Sidebar:** **Insert → Shapes → Rectangle**. In **Format → General → Properties**: position X 0, Y 0, width 200, height 720; **Style → Fill** #F0F0F0, **Border** off. On top: **Insert → Text box** "Hiresight" (Segoe UI Semibold 16) and below it "See who is buying, from who is hiring" (10, #616161). Then **Insert → Buttons → Navigator → Page navigator**, X 8, Y 110, width 184, height 260; in its Format pane: **Grid layout → Orientation: Vertical**; **Style → Apply settings to: Selected**: fill white, text #0F6CBD, and a left **Accent bar** if your version offers it
- **Footer:** two **Card** visuals at the bottom right, showing `[Last refreshed]` and `[Credit line]`: font 9, #616161, category label off, background and shadow off
- **Page title:** a **Card** at X 220, Y 16 with the page's title measure or a text box, size 20

**Page 1. This week's leads** (rename the tab: double-click it)
- Title: Card with `[Leads title]`
- **Reliability strip:** Card with `[Reliability note]`, full width under the title, background #EBF3FC, shadow off, font 11
- **Filters** (each **Insert → Slicer**, style **Dropdown** in Format → Slicer settings): `Postings[first_posted_week]` (**Single select** on), `PostingSystems[system_family]`, `Companies[industry]`, `Postings[seniority_band]`, `Companies[seller_evidence]` (rename its title "Registry says"; leave everything selected, so the list matches the one checked in E2)
- **Three numbers:** Cards with `[Likely buyer companies]`, `[New this week]`, `[Waiting for AI]`
- **Lead table:** **Table** visual with, in order: `lead_rank_in_week`, `Companies[company_name]`, `Companies[industry]`, `Postings[title]`, `Postings[system_families]`, `Postings[ai_reason]`, `[Seller warning]`, `Postings[posted_ago]`, `Postings[hiring_for]`, `Postings[ad_url]`
  - Rename each column header (double-click it in the **Columns** well): #, Company, Industry, Role, Systems, Why a likely buyer, Registry, Posted, Hiring for, Ad
  - **Filters pane → Filters on this visual → lead_rank_in_week → Advanced filtering → is not blank → Apply filter**
  - Click the # header once to sort 1, 2, 3...
  - **Format → Cell elements** or **Values → URL icon: On**, so the ad shows as a link icon

**Page 2. Company** (drill-through, from a lead)
- New page; in the **Visualizations** pane under **Drill through**, drag `Companies[company_name]` into **Add drill-through fields here**. Power BI adds a back arrow
- Cards: company name, `industry`, `company_type`, `years_registered`, `[Seller warning]`, `gov_it_awards_bought`, `gov_it_awards_won`
- Table of its postings: `Postings[title]`, `first_posted_on`, `ai_verdict`, `ai_reason`, `posted_ago`, `hiring_for`, `ad_url`, sorted by `first_posted_on`, newest first
- Right-click the page tab → **Hide page** (it is reached from page 1: right-click a row → **Drill through → Company**)

**Page 3. Market** (title text box: "Which systems are in demand? Singapore only")
- **Line chart:** X `MarketWeekly[week_start]`, Y `[Keyword postings]`, Legend `MarketWeekly[system_family]`. Visual filter: `week_start` **is on or after** 5/10/2026 (the first full week with all 38 search terms, F6). Subtitle text box: "Weekly totals also follow Adzuna's overall volume (finding F6)"
- **Bar chart:** Y `Companies[industry]`, X `[Likely buyer postings]`, Tooltips `[Share flagged]`. Visual filters: `Postings[is_singapore]` is True; `industry` is not blank
- **Column chart:** X `Postings[first_posted_week]`, Y `[New this week]`, same week filter as the line chart

**Page 4. Partners and public sector**
- **Table "Firms hiring most for system work":** `Companies[company_name]`, `seller_evidence`, `signal_postings_last_30_days`, `system_families`. Visual filters: `seller_evidence` is IT vendor, Consultancy or Government IT supplier; `company_name` **Top N**: top 15 by `signal_postings_last_30_days`
- **Table "Government agencies hiring for systems":** `company_name`, `ai_buyer_postings`, `gov_it_awards_bought`, `last_gov_it_award_bought`. Visual filters: `is_government_buyer` is True; `ai_buyer_postings` is greater than 0

**Page 5. About this data**
- **Funnel:** Category `FunnelSteps[step]`, Values `[Funnel postings]`
- **Bar chart:** Y `Reliability[method]`, X `[Confirmed share]`, data labels on
- **Text box "Good to know":** "Check the ad before reaching out. We cannot tell whether an ad has closed, so look at how long ago it was posted. ⚠ marks companies the registers know as recruiters, vendors or consultancies. Market figures cover Singapore only."
- Card with `[Reliability note]`

### Step F. Check it against the answer key

With the data exported on 31 Oct 2026 at 15:29, the report must show exactly these (they change as new data arrives):

| Where | Selection | Expected |
|---|---|---|
| Page 1, likely buyer companies | no week selected | 683 |
| Page 1, likely buyer companies / new this week | week of 19 Oct 2026 | 301 / 193 |
| Page 1, lead table | week of 19 Oct 2026 | 301 rows; #1 Micron, #2 Tech Data APAC, #3 Cicor Group |
| Page 1, likely buyer companies / new this week | week of 26 Oct 2026 (still filling) | 141 / 67 |
| Page 1, lead table | week of 26 Oct 2026 | 141 rows; #1 SINGAPORE TECHNOLOGIES ENGINEERING LTD, #2 Maritime and Port Authority of Singapore, #3 Land Transport Authority |
| Postings / likely buyer postings / waiting for AI | all weeks | 15,671 / 1,556 / 0 |
| Reliability strip | | About 4 in 10 leads are confirmed buyers, about 7 times better than keyword search. ... |
| Footer | | Data through 31 Oct 2026, updated 31 Oct 2026, 15:29 Singapore time |
| Page 5 funnel | all weeks | 16,162, 15,671, 9,981, 1,027 |

A different number means a relationship, a filter or a pasted line differs: check Step C first.

### Step G. Save, do not publish

**File → Save.** Do not use **Publish** yet: the report would carry the real data into the Power BI service. Publishing follows Part 4.

---

## Part 4. Going live, later (after Adzuna's written permission)

Each step was proven on 29 Oct with dummy files (`docs/BUILD_LOG.md`, step 30):

1. **GitHub Actions** gains a final step that uploads `data/product/*.parquet` to a Cloudflare Pages project (`npx wrangler@3 pages deploy`, with the account ID and token already stored as repository secrets)
2. **Power Query:** a parameter `DataUrl` with the Pages address, and the function body switched to the web version at the end of `power_query.m`
3. **Publish** to My workspace; in the semantic model's **Settings → Data source credentials**: Anonymous, privacy level Public; **Scheduled refresh** daily, set well after the morning pipeline, since GitHub often starts runs hours late
4. **File → Embed report → Publish to web (public)**, and the embed code goes in the website

## Part 5. Keeping it fresh while building

Before each session: the three commands at the top of Part 3, then **Home → Refresh** in Power BI Desktop. Refresh re-runs `GetProductTable` for all seven tables; nothing else needs touching.
