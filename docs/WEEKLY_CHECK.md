# E2: the weekly top 20, checked by hand

Week of 2026-10-19 (Monday to Sunday, Singapore time). Design frozen on 22 Oct 2026 in
`docs/EVALUATION.md` before the list was built. Labels: Abdelrahman's, blind, given on 30 Oct 2026
on 40 shuffled ads (the top 20 and 20 random postings from the same week) without knowing
which was which. UNSURE counts as not a buyer. Written by `analysis/weekly_check.py`.

| Group | Ads | Buyer | Not a buyer | Unsure | Buyer share | 95% range |
|---|---|---|---|---|---|---|
| Top 20 (AI buyers, one per company, by text model score) | 20 | 18 | 2 | 0 | 90% | 70% to 97% |
| Random 20 (same week) | 20 | 3 | 14 | 3 | 15% | 5% to 36% |

**Target: at least 16 of the top 20 are genuine buyers. Result: 18 of 20, target met.**

In the random 20, the AI had called 3 BUYER; 2 of them were labelled buyers. Of the 17 it did not call BUYER, 1 was labelled a buyer.

## The top 20, in rank order

| Rank | Company | Title | Text model score | Label | Note |
|---|---|---|---|---|---|
| 1 | Micron | Senior EHSS Systems Specialist - SAP S/4HANA & ServiceNow | 0.996 | BUYER |  |
| 2 | Tech Data APAC | SAP Business Analyst ( Functional) | 0.962 | BUYER | Leads its own SAP landscape |
| 3 | Cicor Group | SAP Key User/Superuser | 0.957 | BUYER | Key user drives SAP improvements and projects (borderline) |
| 4 | ST Engineering | Global SAP SuccessFactors Transformation Lead | 0.942 | BUYER |  |
| 5 | Dyson Operations Pte Ltd | Portfolio Systems Engineer: Low‑Code Automation & Dashboards | 0.939 | BUYER | Internal Power Platform automation |
| 6 | StarHub | RTR Systems Analyst: Close Optimization & Controls | 0.931 | BUYER | Finance/ERP systems |
| 7 | LEGO | Global SAP Distribution Expert - SD, Training & Upgrades | 0.923 | BUYER | Owns SAP distribution, change requests |
| 8 | Capital Group | Senior Data Engineer III - Reliability & Observability Lead | 0.906 | BUYER | Own production data platforms |
| 9 | foodpanda | Senior SAP FICO Consultant - Global Finance Systems | 0.906 | BUYER | “our Singapore operations” |
| 10 | Infineon Technologies AG | Master Data Lead for SAP S/4HANA & Governance | 0.902 | BUYER |  |
| 11 | Digital Edge DC | Finance Systems Lead: ERP Implementation & Automation APAC | 0.895 | BUYER |  |
| 12 | Dyson Institute | Finance SAP Product Owner - S/4HANA & Ariba | 0.894 | BUYER |  |
| 13 | Lidl & Kaufland Asia | HR Systems Lead - SAP/SF & HR Tech Transformation | 0.889 | BUYER |  |
| 14 | NCS | SAP SuccessFactors Data Design & Migration Lead | 0.884 | NOT_BUYER | Client implementations |
| 15 | No deviation | SAP S/4HANA Migration PMO Coordinator | 0.875 | NOT_BUYER | Consultancy, pharma client |
| 16 | Woh Hup Group | SAP GROW BA - FICO/MM, Cloud, Data Migrations | 0.865 | BUYER |  |
| 17 | OCBC | Senior Enterprise Data & AI Platform Engineer | 0.856 | BUYER | Upgrades own data platforms |
| 18 | Xiaomi Technology | Senior Data Platform Engineer - Scale, Governance & Insights | 0.854 | BUYER | Internal data platform (assumed A2 treats this as B) |
| 19 | NHG Health | FP&A Transformation & SAP S/4HANA Migration Lead | 0.851 | BUYER |  |
| 20 | EnviroDynamics Solutions Pte Ltd | SAP Power User - Manufacturing & WMS Lead | 0.846 | BUYER |  |

## The random 20

| Company | Title | AI verdict | Label | Note |
|---|---|---|---|---|
| Accion Labs | Documentum consultant | NOT_BUYER | NOT_BUYER | Services firm |
| Ad Astra Consultants | Senior ServiceNow IT Operations & Asset Specialist | NOT_BUYER | NOT_BUYER | Consultancy |
| Citigroup | Services - Full-Time Analyst, Singapore, 2027 | NOT_BUYER | NOT_BUYER | Graduate programme |
| Coinhako | Data Engineer (Data Platform) | BUYER | BUYER | Internal data platform |
| Crocs Inc | Manager, Customer Service | NOT_BUYER | NOT_BUYER |  |
| CUSCEN | Customer Success Lead: Enterprise Solutions & Growth | NOT_BUYER | NOT_BUYER | Vendor, customer success |
| EDB | [LTA-TRO] AI SYSTEM ARCHITECT - TRANSPORT AI PROGRAMME New Land Transport Authority \| InfoComm, Technology, New Media Communications Fixed Terms Closing on 22 Nov 2026 | NOT_BUYER | NOT_BUYER | Transport-network AI, not a staff business system |
| ENCORA TECHNOLOGIES PTE. LTD. | Senior Software Quality Engineer | NOT_BUYER | NOT_BUYER | Services firm, client’s system |
| Kuok Group Singapore | Senior Manager, Project Cost Control | UNSURE | NOT_BUYER |  |
| Mercedes-Benz Singapore | Manager STS Process Manager | NOT_BUYER | BUYER | Owns POS application integration |
| National Heritage Board | Manager / Snr Manager, Budget & Contract Management | NOT_BUYER | NOT_BUYER | Construction procurement, no system |
| NCS | Senior SQL Server DBA \| Leadership in Performance & DR | NOT_BUYER | NOT_BUYER | Services firm, multiple projects |
| NLB | [HRD] Senior Manager/Assistant Director, Human Resource Department New Accounting and Corporate Regulatory Authority \| Human Resources Closing on 02 Nov 2026 | BUYER | BUYER | Leads HR system integration and migration |
| NTT Global Data Centers Americas, Inc. | Senior Logistics and Supply Chain Specialist | UNSURE | NOT_BUYER | Logistics role, ad truncated |
| RevUp Consulting | Purchasing/Procurement Manager - FMCG Food MNC | NOT_BUYER | NOT_BUYER | Staffing firm |
| RSM - Singapore | Digital Marketing Manager | NOT_BUYER | NOT_BUYER | Uses marketing automation |
| Sciente International Pte Ltd | Senior Data Engineer | NOT_BUYER | NOT_BUYER | IT staffing firm |
| Synapxe | Senior SAP LMS & Learning Transformation Lead | BUYER | UNSURE | LMS likely for healthcare clusters (clients), not own staff |
| Temasek Polytechnic | Lead Product Manager | NOT_BUYER | UNSURE | Learning product, unclear if internal system |
| Testing Site - JPMC | Technology Support Lead, Prime Finance and Clearing Production Management Support | NOT_BUYER | UNSURE | Supports trading-business systems, not clearly a business system for staff |
