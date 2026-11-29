# E3: findings tables

Run on 31 Oct 2026 by `analysis/findings.py` from the SQL in `transform/analyses/`.
Questions frozen on 22 Oct 2026 (`docs/EVALUATION.md`, E3). **AI buyers are AI-flagged, not confirmed:**
about 4 in 10 were real on the sealed test, 18 of 20 at the top of a weekly list. Market figures are
Singapore only. What the tables mean is written in `docs/EVALUATION.md`, E3.

## f1_blind_buyer_share

F1, second part: of every keyword ad, how many come from a company actually buying a system? Measured on Abdelrahman's blind labels only, weighted back to the population with each ad's sampling weight (the samples drew rare search terms more often).

| label_set | ads_labelled | buyers | weighted_buyer_pct |
|---|---|---|---|
| training | 300 | 23 | 6.5 |
| test | 250 | 14 | 4.4 |

## f1_keyword_noise

F1 (Evaluation E3, frozen 22 Oct 2026): how much of the keyword signal is noise, and who makes it?

| posted_by | postings | pct_of_postings | companies |
|---|---|---|---|
| 1. Hidden employer (anonymous or job board) | 489 | 3.2 | 11 |
| 2. Recruitment agency | 1,803 | 11.8 | 278 |
| 3. IT vendor | 2,284 | 15 | 431 |
| 4. Consultancy | 864 | 5.7 | 210 |
| 5. Government IT supplier | 545 | 3.6 | 36 |
| 6. No seller evidence | 9,274 | 60.8 | 2,739 |

## f2_buyers_by_industry

F2 (Evaluation E3, frozen 22 Oct 2026): which industries have the most likely buyers?

| industry | postings | ai_buyers | pct_flagged | buyer_companies |
|---|---|---|---|---|
| (not matched to the register) | 5,304 | 464 | 8.7 | 228 |
| Information and communications | 2,501 | 258 | 10.3 | 100 |
| Financial and insurance | 1,462 | 189 | 12.9 | 64 |
| Administrative and support services | 2,008 | 179 | 8.9 | 76 |
| Professional services | 1,139 | 114 | 10 | 47 |
| Manufacturing | 684 | 84 | 12.3 | 34 |
| Wholesale and retail trade | 873 | 57 | 6.5 | 37 |
| Education | 177 | 32 | 18.1 | 12 |
| Transportation and storage | 235 | 27 | 11.5 | 19 |
| Health and social services | 94 | 11 | 11.7 | 8 |
| Construction | 94 | 9 | 9.6 | 8 |
| Other services | 57 | 9 | 15.8 | 7 |
| Real estate | 65 | 9 | 13.8 | 2 |
| Accommodation and food services | 47 | 6 | 12.8 | 5 |
| Electricity and gas supply | 10 | 3 | 30 | 3 |
| Water supply and waste management | 5 | 1 | 20 | 1 |
| Arts and recreation | 14 | 0 | 0 | 0 |
| Public administration and defence | 1 | 0 | 0 | 0 |

## f2_buyers_by_system

F2, second part: which kinds of system have the most likely buyers?

| system_family | postings | ai_buyers | pct_flagged | buyer_companies |
|---|---|---|---|---|
| ERP | 4,358 | 588 | 13.5 | 315 |
| General Transformation | 4,509 | 374 | 8.3 | 231 |
| Data and Analytics | 1,945 | 314 | 16.1 | 173 |
| HR and Payroll | 1,032 | 173 | 16.8 | 91 |
| CRM | 3,519 | 164 | 4.7 | 113 |
| IT Service Management | 687 | 131 | 19.1 | 66 |
| Automation | 729 | 77 | 10.6 | 51 |
| Supply Chain | 374 | 65 | 17.4 | 44 |
| Cloud | 284 | 43 | 15.1 | 34 |
| Procurement | 247 | 24 | 9.7 | 16 |
| E-invoicing | 55 | 7 | 12.7 | 5 |
| Commerce | 208 | 5 | 2.4 | 4 |

## f3_new_buyers_per_week

F3 (Evaluation E3, frozen 22 Oct 2026): how many new likely buyers does a founder get each week?

| week_starting | buyer_companies | new_buyer_companies | flagged_again | week_incomplete |
|---|---|---|---|---|
| 2026-09-14 | 7 | 7 | 0 | False |
| 2026-09-21 | 87 | 87 | 0 | False |
| 2026-09-28 | 115 | 95 | 20 | False |
| 2026-10-05 | 189 | 146 | 43 | False |
| 2026-10-12 | 148 | 88 | 60 | False |
| 2026-10-19 | 301 | 193 | 108 | False |
| 2026-10-26 | 76 | 35 | 41 | True |

## f4_government_buyers

F4 (Evaluation E3, frozen 22 Oct 2026): which government agencies are hiring for systems, and do they buy IT on GeBIZ?

| agency | keyword_postings | ai_buyer_postings | it_contracts_awarded | last_it_award | systems_in_postings |
|---|---|---|---|---|---|
| Maritime and Port Authority of Singapore | 161 | 25 | 30 | 2026-03-19 | Automation, CRM, Cloud, Commerce, Data and Analytics, ERP, General Transformation, HR and Payroll, IT Service Management, Procurement, Supply Chain |
| Government Technology Agency | 337 | 22 | 184 | 2025-10-10 | Automation, CRM, Cloud, Data and Analytics, ERP, General Transformation, HR and Payroll, IT Service Management, Procurement |
| Land Transport Authority | 24 | 7 | 25 | 2025-09-15 | Automation, CRM, Cloud, Data and Analytics, ERP, General Transformation |
| National Parks Board | 7 | 3 | 9 | 2026-02-25 | General Transformation |
| Singapore Food Agency | 3 | 3 | 5 | 2026-02-09 | CRM, Cloud, Data and Analytics, General Transformation |
| Ministry of Manpower | 6 | 2 | 9 | 2024-11-12 | CRM, General Transformation |
| Defence Science and Technology Agency | 4 | 2 | 10 | 2026-03-24 | ERP, General Transformation |
| Singapore Polytechnic International | 8 | 1 | 36 | 2026-03-27 | General Transformation, HR and Payroll, Procurement |
| Monetary Authority of Singapore | 6 | 1 | 101 | 2026-03-06 | Automation, Data and Analytics, General Transformation |
| Health Promotion Board | 4 | 1 | 20 | 2026-01-21 | Data and Analytics, ERP, General Transformation |
| Urban Redevelopment Authority | 4 | 1 | 36 | 2026-01-26 | Automation, Data and Analytics, General Transformation, HR and Payroll |
| Accounting and Corporate Regulatory Authority | 2 | 1 | 5 | 2024-01-18 | General Transformation, HR and Payroll |
| Civil Aviation Authority of Singapore | 2 | 1 | 16 | 2025-11-18 | Data and Analytics, General Transformation |
| Housing and Development Board | 2 | 1 | 48 | 2026-03-31 | General Transformation |
| Ministry of Home Affairs | 2 | 1 | 34 | 2025-12-19 | General Transformation |

## f5_partner_candidates

F5 (Evaluation E3, frozen 22 Oct 2026): which consultancies and vendors are hiring most for system work?

| company_name | seller_evidence | postings_last_30_days | postings_all_time | systems |
|---|---|---|---|---|
| Accenture | IT vendor | 136 | 139 | Automation, CRM, Cloud, Data and Analytics, ERP, General Transformation, HR and Payroll, IT Service Management, Procurement |
| Salesforce | Government IT supplier | 134 | 144 | CRM, Data and Analytics, ERP, General Transformation, HR and Payroll, Procurement |
| Google | IT vendor | 122 | 143 | Automation, CRM, Cloud, Data and Analytics, ERP, General Transformation, IT Service Management |
| NCS | IT vendor | 108 | 111 | Automation, CRM, Cloud, Data and Analytics, ERP, General Transformation, HR and Payroll, IT Service Management |
| ABeam Consulting | Government IT supplier | 104 | 109 | Automation, CRM, Cloud, ERP, General Transformation, HR and Payroll, IT Service Management, Procurement |
| Michael Page International | Consultancy | 78 | 85 | Automation, CRM, Data and Analytics, ERP, General Transformation, HR and Payroll, Procurement |
| ServiceNow | Consultancy | 59 | 61 | CRM, Data and Analytics, ERP, General Transformation, IT Service Management |
| Temasek International Pte Ltd | Consultancy | 49 | 59 | Automation, CRM, Data and Analytics, ERP, General Transformation, HR and Payroll, IT Service Management, Procurement |
| FPT Asia Pacific | IT vendor | 44 | 44 | Automation, CRM, Cloud, Data and Analytics, ERP, General Transformation |
| StarHub | Government IT supplier | 42 | 42 | Automation, CRM, Cloud, Data and Analytics, ERP, General Transformation, HR and Payroll, IT Service Management |
| CAPGEMINI SINGAPORE PTE. LTD. | IT vendor | 39 | 47 | Automation, CRM, Cloud, Data and Analytics, ERP, General Transformation, IT Service Management |
| Hitachi, Ltd. | Government IT supplier | 32 | 33 | CRM, Data and Analytics, ERP, General Transformation, HR and Payroll |
| ITCAN PTE. LIMITED | IT vendor | 31 | 34 | Cloud, Data and Analytics, ERP, General Transformation, HR and Payroll, IT Service Management, Supply Chain |
| Activate Interactive Pte Ltd | IT vendor | 29 | 30 | CRM, Cloud, Data and Analytics, General Transformation, IT Service Management |
| TikTok | IT vendor | 29 | 29 | Automation, CRM, Commerce, Data and Analytics, ERP, IT Service Management |

## f6_weekly_demand

F6 (Evaluation E3, frozen 22 Oct 2026): how is demand moving week to week? Singapore only.

| week_start | fewest_terms | board_index | not_collected | keyword_postings | vs_board | Automation | CRM | Cloud | Commerce | Data and Analytics | E-invoicing | ERP | General Transformation | HR and Payroll | IT Service Management | Procurement | Supply Chain |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-09-14 |  |  |  | 180 |  |  | 63 |  |  |  |  | 77 | 60 | 3 |  |  | 3 |
| 2026-09-21 | 11 | 3,722 | 0 | 1,723 | 77 |  | 579 |  |  |  |  | 641 | 616 | 77 |  |  | 54 |
| 2026-09-28 | 11 | 3,295 | 0 | 2,043 | 103 | 88 | 483 | 38 | 17 | 192 | 5 | 678 | 644 | 134 | 79 | 36 | 61 |
| 2026-10-05 | 38 | 6,081 | 155 | 3,667 | 100 | 189 | 800 | 82 | 55 | 568 | 21 | 1,006 | 1,156 | 247 | 189 | 74 | 68 |
| 2026-10-12 | 38 | 5,462 | 17 | 2,868 | 87 | 190 | 670 | 59 | 49 | 419 | 10 | 836 | 919 | 197 | 118 | 48 | 53 |
| 2026-10-19 | 38 | 7,209 | 1,395 | 4,653 | 107 | 251 | 1,113 | 98 | 82 | 745 | 17 | 1,278 | 1,272 | 364 | 325 | 87 | 124 |
| 2026-10-26 | 38 | 3,749 | 0 | 1,016 | 45 | 61 | 219 | 25 | 14 | 163 | 4 | 257 | 312 | 83 | 63 | 22 | 32 |
