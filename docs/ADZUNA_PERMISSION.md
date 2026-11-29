# Adzuna's permission for public display

Recorded 1 Nov 2026. Adzuna's API Support Team replied in writing to Abdelrahman's request, confirming that Hiresight may show their data on a public dashboard. The original email is kept by Abdelrahman; the wording below is theirs, with one dash replaced by a comma (project style).

> We can confirm that you are permitted to display the data from our API, specifically job titles, company names, URLs to our original job ads, and your AI-derived insights, on your public-facing dashboard.
>
> To comply with our API Terms of Service for public display, you must adhere to the following conditions:
>
> **Attribution:** You must prominently display the text "Powered by Adzuna" on the dashboard UI.
>
> **Link-back:** You must provide a clear, clickable link back to Adzuna (either to our homepage or routing directly to the specific job listings via the provided URLs).
>
> **Data Usage:** The data must be used as described; you may not resell the raw data model or use it to build a competing job search aggregator.
>
> As long as these conditions are met and the attribution is visible, you are clear to publish your project to the web.

## What it covers

| Shown publicly | Covered by |
|---|---|
| Job titles, company names | Named in the permission |
| Links to the original ads (`ad_url`) | Named in the permission; also the link-back |
| AI verdicts and reasons, buyer ranks, system families, seniority bands, "posted ago", "hiring for" | "Your AI-derived insights": derived by the project, not Adzuna's text |
| ACRA and GeBIZ fields (industry, company type, government awards) | Not Adzuna's data: Singapore Open Data Licence, attribution given |

**Still not allowed, and not in the data product:** ad descriptions, salaries, the raw API responses. The repository stays private while it holds the raw files; the public version carries the code and the analysis only.

## How each condition is met

| Condition | Where |
|---|---|
| "Powered by Adzuna", prominent | Top right of every report page, in the accent colour; in the footer credit line of every page; on the website's every page (to build) |
| Clickable link back | "Powered by Adzuna" links to adzuna.sg; every lead row links to its original ad (`ad_url`, shown as a link icon) |
| Used as described, no resale, no job search aggregator | Hiresight is free and shows likely software buyers, not a job search; no download of the data model is offered |

The credit text changed from "Jobs by Adzuna" to "Powered by Adzuna" in the product models, and the safety test (`assert_product_is_safe`) now checks for the new wording on every posting.
