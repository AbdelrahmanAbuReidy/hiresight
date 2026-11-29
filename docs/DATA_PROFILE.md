# Raw Data Profile

Generated 2026-10-04 from the raw layer. Nothing was modified. Regenerate with `python analysis/profile_raw.py`.

## 1. Volume and duplication

| Measure | Value |
|---|---|
| Rows collected | 10,400 |
| Unique ads | 5,332 |
| Duplicate rate | 49% |
| Signal ads (matched a search term) | 4,220 |
| Control-sample ads | 1,366 |
| Ads in both signal and control | 254 |
| Days collected | 14 (2026-09-21 to 2026-10-04) |

How many days each ad was seen (an ad stays live for a while, and our window overlaps):

| Days seen | Ads |
|---|---|
| 1 | 3,382 |
| 2 | 1,408 |
| 3 | 542 |

## 2. Field completeness

| Field | Present | Missing |
|---|---|---|
| `title` | 100% | 0 |
| `description` | 100% | 0 |
| `company.display_name` | 100% | 0 |
| `created` | 100% | 0 |
| `category.label` | 100% | 0 |
| `location.display_name` | 100% | 0 |
| `contract_type` | 16% | 4,470 |
| `contract_time` | 32% | 3,610 |
| `salary_min` | 49% | 2,738 |
| `redirect_url` | 100% | 0 |

Description length: shortest 138, median 500, longest 500 characters. 93% are at the 500-character cap, meaning truncated.

## 3. Search terms

| Term | Unique ads |
|---|---|
| digital_transformation | 1,127 |
| crm | 1,000 |
| sap | 988 |
| erp | 694 |
| salesforce | 441 |
| system_implementation | 256 |
| data_platform | 166 |
| hris | 142 |
| wms | 125 |
| digitalisation | 100 |
| servicenow | 88 |
| dynamics_365 | 81 |
| workday | 69 |
| s4hana | 62 |
| netsuite | 51 |
| power_automate | 48 |
| data_warehouse | 43 |
| power_platform | 41 |
| cloud_migration | 39 |
| snowflake | 38 |
| successfactors | 33 |
| rpa | 32 |
| ariba | 24 |
| ms_dynamics | 20 |
| oracle_fusion | 14 |
| business_central | 14 |
| hubspot | 13 |
| procurement_system | 11 |
| warehouse_management | 10 |
| pos_system | 10 |
| coupa | 9 |
| oracle_erp | 9 |
| ecommerce_platform | 7 |
| payroll_system | 7 |
| odoo | 6 |
| e_invoicing | 5 |
| peppol | 1 |

Ads matching more than one term: 1,177 (28%). They must be counted once, not once per term.

## 4. Companies

| Measure | Value |
|---|---|
| Distinct company names as posted | 1,817 |
| After crude normalisation | 1,573 |
| Names that collapse into another | 244 |
| Companies with 1 ad only | 1,028 |

Examples of one company appearing under several names:

- RECRUIT EXPRESS PTE LTD | Recruit Express Group | Recruit Express Pte Ltd | Recruit Express Pte Ltd.
- HITACHI ASIA LTD. | Hitachi | Hitachi Asia Ltd | Hitachi, Ltd.
- ServiceNow | ServiceNow, Inc. | Servicenow | servicenow pte. ltd.
- GOOGLE ASIA PACIFIC PTE. LTD. | Google | Google Inc. | google asia pacific pte. ltd.
- Chanel | Chanel Pte Limited | Chanel, Inc. | chanel asia pacific pte limited
- Xtremax | Xtremax Pte Ltd | Xtremax Pte. Ltd. | xtremax pte. ltd.
- NCS | NCS Group | NCS Pte Ltd | Ncs
- K2 PARTNERING SOLUTIONS PTE. LTD. | K2 Partnering Solutions | K2 Partnering Solutions Pte Ltd | k2 partnering solutions pte. ltd.

Most frequent posters in signal ads:

| Ads | Company |
|---|---|
| 75 | re-zoo-me |
| 57 | Flintex Consulting Pte Ltd |
| 45 | Accenture |
| 42 | Maritime and Port Authority of Singapore |
| 42 | OCBC |
| 39 | OCBC Bank |
| 38 | Google |
| 34 | United Overseas Bank |
| 32 | ABeam Consulting |
| 22 | Micron |
| 20 | Dyson Institute |
| 20 | Dyson |
| 20 | GovTech Singapore |
| 19 | Airwallex |
| 19 | Government Technology Agency |

## 5. How much of the market is a signal

Of the 1,366 randomly sampled ads (no keyword), 254 also matched a search term: 18.6%. That is a first estimate of how much of the Singapore job market is system-related hiring.
