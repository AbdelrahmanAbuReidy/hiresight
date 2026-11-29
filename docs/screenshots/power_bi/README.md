# Power BI screenshots

**Screenshots, taken by Abdelrahman** in Power BI Desktop and the Power BI service, kept for the final report. Unlike the numbered images in the folder above, these are not rendered by `tools/screenshots.py`: they are screen captures, saved as received.

They show only test data, query code, table structure and aggregate counts; no job ad text.

## The live data route test (29 Oct 2026, BUILD_LOG step 30)

Dummy files on Cloudflare Pages, read by Power BI by web address. The test project, the report and the public link were deleted afterwards.

| File | What it shows |
|---|---|
| `r1_route_test_one_table.png` | First connection: one dummy table, `route_test`, in the Data pane |
| `r2_route_test_csv_and_parquet.png` | The same table read twice, as CSV and as Parquet |
| `r3_refresh_history_on_demand.png` | Two refreshes clicked in the browser, both completed (29 s and 2 min) |
| `r4_service_report_after_refresh.png` | The report in the Power BI service showing the files' new time stamp, 12:25 UTC |
| `r5_scheduled_refresh_settings.png` | The schedule: daily at 9 PM, Singapore time zone |
| `r6_refresh_history_with_scheduled.png` | The scheduled refresh, 21:01 to 21:17, nobody clicking |
| `r7_public_link_after_scheduled_refresh.png` | The public Publish to web link showing the 12:34 UTC stamp written before the scheduled refresh |

## Building the dashboard (31 Oct 2026, BUILD_GUIDE part 3, steps B and C)

| File | What it shows |
|---|---|
| `b01_power_query_editor_empty.png` | The Power Query Editor before any query |
| `b02_wrong_parameters_dialog.png` | A wrong turn: the report view's field parameters dialog, which is not the Power Query parameter |
| `b03_report_view_no_data.png` | The report view, where Manage Parameters does not exist |
| `b04_function_created.png` | The `DataFolder` parameter and the `GetProductTable` function |
| `b05_blank_query.png` | A blank query waiting for its one-line formula |
| `b06_nine_queries_status_row.png` | All nine queries; the Status row matches the export (31 Oct, 15:29, 15,671 postings, 0 waiting) |
| `b07_cyclic_reference_error.png` | The first load failed: "a cyclic reference" in MarketWeekly |
| `b08_function_in_formula_bar.png` | The function checked: exactly the five intended lines |
| `b09_market_weekly_preview.png` | MarketWeekly checked: the right formula, one step, 70 rows |
| `b10_market_weekly_advanced_editor.png` | MarketWeekly's full code; a second load then succeeded |
| `b11_seven_tables_loaded.png` | All seven tables in the Data pane |
| `b12_model_view.png` | The model view: Postings to Companies, PostingSystems to Postings, four tables standing alone |
| `b13_relationships_single_and_both.png` | Manage relationships: Postings to Companies single direction (one arrow), PostingSystems to Postings both directions (two arrows), as designed |
| `b14_dax_measures_result_row.png` | Step D: all measures pasted and run in DAX query view; the result row matches the answer key (683 likely buyer companies, "About 4 in 10 ... 7 times", data through 31 Oct 2026). The first run failed because `Status` is a reserved word in DAX; quoting it as `'Status'` fixed it |
| `b15_pages_written_by_script.png` | Step E done by code: `dashboard/build_report.py` wrote the five pages (62 visuals) into the Power BI project, and they opened first time with live numbers (683, 683, 0). Before the padding fixes: clipped sidebar text, cards and footer |
| `b16_leads_19_oct_matches_answer_key.png` | Option B page (no sidebar, "Powered by Adzuna" linked top right). Week of 19 Oct: 301 likely buyer companies, 193 new, #1 Micron, #2 Tech Data APAC, #3 Cicor Group, exactly the answer key and the E2 list |
| `b17_leads_latest_week_matches_answer_key.png` | The page opens on "Latest week" (26 Oct): 141 / 67, #1 ST Engineering, #2 Maritime and Port Authority, #3 Land Transport Authority, as the answer key says |
| `b18_about_this_data.png` | About this data: the funnel 16,162 to 1,027 with short step names, AI model 39% against keyword search 6% |
| `b19_live_website_leads.png` | Live, 2 Nov 2026: hiresight.pages.dev with the published report embedded (Publish to web, opened on its own page by `pageName`). The cloud report refreshes from the files the pipeline publishes; same numbers as the Desktop: 141 / 67, ST Engineering first. Headless Edge capture of the real site |
| `b20_website_rail_no_power_bi_bar.png` | Website UX pass, 2 Nov 2026: the sidebar collapsed to a rail of icons (tooltip on hover, choice remembered), and the frame cut just above Power BI's bar, so only the report page shows. Playwright capture of the real site |
