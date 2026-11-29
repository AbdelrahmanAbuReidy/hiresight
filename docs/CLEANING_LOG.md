# Cleaning log

Every cleaning step and the rows it affected, generated from the `silver_cleaning_log`
model by `pipeline/export_product.py --write-docs`. The reasoning behind each step is in
`CLEANING_QUESTIONS.md`.

Generated 2026-10-19 04:21 UTC, from 13,701 unique ads (newest posted 2026-10-19).

| step | cleaning_step | rows_affected |
|---|---|---|
| 1 | Ad copies in bronze (one per day and search term) | 30,886 |
| 2 | Duplicate copies removed | 17,185 |
| 3 | Unique ads kept in silver | 13,701 |
| 4 | Ads found by at least one system keyword | 11,598 |
| 5 | Ads found only by the control query | 2,103 |
| 6 | Ads matched by more than one keyword | 3,446 |
| 7 | Posting date moved to the next day by converting UTC to Singapore time | 8,863 |
| 8 | HTML codes decoded (&xa; and similar) | 54 |
| 9 | Job feed tracking tag removed | 1,419 |
| 10 | Contact details removed (emails, Singapore phone numbers) | 1 |
| 11 | Descriptions cut at 500 characters by Adzuna (flagged, cannot be recovered) | 12,273 |
| 12 | Ads tagged as based outside Singapore (kept, not excluded) | 16 |
| 13 | Ads that repost an earlier ad (same company and title, within 30 days, 70% of words shared) | 1,265 |
| 14 | Distinct job postings after grouping reposts | 12,436 |
| 15 | Company spellings as written | 4,085 |
| 16 | Companies after entity resolution (anonymous posters counted once) | 3,245 |
| 17 | Ads whose real employer is hidden (anonymous posters and job platforms) | 483 |
| 18 | Companies matched to the ACRA register with high or medium confidence | 1,932 |
| 19 | Ads from those reliably matched companies | 8,291 |
| 20 | Companies identified as government buyers through GeBIZ | 30 |
| 21 | Companies that have won government IT contracts | 121 |
