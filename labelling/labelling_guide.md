# Labelling Guide

Rules for labelling a job ad. Written before labelling started, so every ad is judged the same way.

## The question each label answers

> Is this ad evidence that **the organisation that posted it** is adopting, running or investing in a business system?

## The five labels

| Label | Use when |
|---|---|
| **BUYER** | An end-user organisation is hiring to adopt, implement, migrate, run or govern a business system of its own |
| **VENDOR** | The poster sells or implements systems for other companies: software vendors, systems integrators, IT consultancies |
| **AGENCY** | A recruitment or staffing firm is posting. The real employer is someone else, named or not |
| **NOT_SIGNAL** | An end-user organisation posted it, but the role is not about a business system. The keyword appears in passing |
| **UNCLEAR** | The title, company and visible text are not enough to decide |

## Decide in this order

1. **Is the poster a recruitment or staffing firm?** If yes, **AGENCY**, even when the client is named. We cannot attribute the signal to the real employer.
2. **Is the poster a software vendor, systems integrator or IT consultancy, and is the role about serving their clients?** If yes, **VENDOR**.
3. **Is the role about a business system for the poster's own organisation?** If yes, **BUYER**.
4. **Otherwise** **NOT_SIGNAL**, or **UNCLEAR** if you genuinely cannot tell.

## What counts as a business system

ERP, CRM, HR and payroll systems, warehouse and inventory systems, procurement systems, finance systems, point of sale, data platforms and warehouses, service management, and automation platforms.

A role qualifies as BUYER when it **implements, migrates, upgrades, administers, governs or owns** one of these. A role does **not** qualify when it merely **uses** the output: a marketing executive running campaigns in a CRM, an accountant posting entries in SAP, a technician recording batches in LIMS.

## Edge cases, decided in advance

| Situation | Label | Why |
|---|---|---|
| A consultancy hiring an internal finance system manager **for itself** | BUYER | The label describes the ad, not the company |
| A vendor hiring an executive assistant or HR partner | VENDOR | Vendor-posted and not a buying signal |
| An agency ad that names its client | AGENCY | The poster is still the agency |
| A software company that does not sell business systems (cybersecurity, medical devices, consumer apps) | Treat as an end-user | Judge the role, so BUYER or NOT_SIGNAL |
| A company building its own software in-house (bank hiring Java engineers) | NOT_SIGNAL | Building, not adopting a system |
| Employer shown as "Confidential", "Private Advertiser", "*" or a job board | UNCLEAR or AGENCY | The employer cannot be identified |
| The company field and the ad text disagree | Judge the **text**, and record a note | A data quality fault worth recording |
| Description is pure corporate boilerplate with no role detail | UNCLEAR | Guessing produces a wrong answer that looks right |

## The two rules that cause most disagreements

These caused four disagreements out of five between two people reading this guide, so they are spelled out with examples.

### Rule A: a staffing firm stays AGENCY, however real the role sounds

Staffing and recruitment firms write ads in the first person. "We are seeking a Project Director to lead our transformation" usually means a client's transformation, not theirs. Since we cannot tell which company will actually employ the person, the signal cannot be attributed to anyone.

| Ad | Label | Why |
|---|---|---|
| "IT Application Support Manager (ITSM)" at Recruit Express | AGENCY | Staffing firm, regardless of how specific the role is |
| "Senior WMS Solution Architect" at FCS Careers | AGENCY | Says it is "partnering with a logistics provider" |
| "Warehouse Supervisor" at Supreme HR Advisory | AGENCY | Staffing firm, ordinary role |

**How to spot one:** the company name contains Recruit, Talent, Search, Staffing, Consulting, Partners, HR or Manpower; or it posts many unrelated roles; or the text says "our client", "my client" or "we are partnering with".

**The exception:** if the ad is clearly about the staffing firm's **own internal** systems, such as "SAP Finance Manager for our own finance team", it is BUYER.

### Rule A2: for a technology company, judge the role, not the company

Settled 7 Oct 2026 after two labellers disagreed. The label describes **the ad**, not the company, so a technology company's ad can be any of three things:

| The role | Label | Example |
|---|---|---|
| Delivers or sells their product to customers | VENDOR | Forward deployed engineer at F5, customer migrations at Palo Alto, account executive at ServiceNow |
| Adopts or runs a system for their own staff | BUYER | A consultancy hiring an SAP manager for its own finance team |
| Any other internal role: HR, finance, operations, product engineering | NOT_SIGNAL | Executive assistant at Salesforce, commerce operations at Cisco, internal HR at a software vendor |

The old rule, "vendor posted it, so VENDOR", was replaced because it labelled an executive assistant as a buying signal indicator, which tells a reader nothing.

### Rule B: an IT services firm delivering for clients is VENDOR, not BUYER

This is the one most easily misread. A consultancy implementing SAP is doing system work, but it is not **buying** a system. Its client is.

| Ad | Label | Why |
|---|---|---|
| "Senior Salesforce Consultant" at ABeam Consulting | VENDOR | Consultancy delivering for clients |
| "EPIC Functional Specialist" at Accenture | VENDOR | Same |
| "ERP Consultant" at Yonyou | VENDOR | Software vendor implementing its own product elsewhere |
| "Director, ERP Transformation" at Frasers Property | BUYER | A property company transforming its own ERP |

**The test:** ask who ends up using the system. If it is the poster's own staff, BUYER. If it is somebody else's, VENDOR.

**The exception, same as above:** a consultancy hiring for its **own** internal finance or HR system is BUYER.

## Two rules that protect the data

1. **Judge only what is shown.** Do not look the company up. The classifier will only ever see the title, company and truncated description, so the answer key must be built from the same information.
2. **Use UNCLEAR when it is genuinely unclear.** 93% of descriptions are cut off at 500 characters. A forced guess corrupts every measurement made against this set. There is no quota: in the independent pass, 30% of ads were marked UNCLEAR, and that figure is reported as a finding rather than reduced by forcing decisions.

## Worked examples

| Ad | Label |
|---|---|
| "Director, ERP Transformation: SAP S/4HANA" at Frasers Property | BUYER |
| "SuccessFactors Project Management Lead" at ST Engineering | BUYER |
| "Senior Salesforce Techno-Functional Consultant" at ABeam Consulting | VENDOR |
| "Customer Engineer, Google Cloud" at Google | VENDOR |
| "IT Application Support Manager (ITSM)" at Recruit Express | AGENCY |
| "Senior WMS Solution Architect" at FCS Careers ("partnering with a logistics provider") | AGENCY |
| "Marketing and Events Intern" at Guerlain, mentioning CRM activities | NOT_SIGNAL |
| "Warehouse Supervisor" at a staffing firm | AGENCY |
| "Senior Accountant" at a manufacturer | NOT_SIGNAL |
| "Solution Architect" at Sun Life, description all boilerplate | UNCLEAR |
