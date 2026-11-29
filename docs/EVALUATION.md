# Evaluation

CRISP-DM phase 5. Modelling asked "which model is best?"; Evaluation asks "does the result answer the business question, and what does it tell the person it is for?". Started 22 Oct 2026.

**The business question, from the start of the project:** which companies are genuinely in the market for a business system this week, and what should a small software studio do about it? **The user:** the founder or business development lead of a small studio, deciding every Monday who to contact and what to offer.

| Part | What | Status |
|---|---|---|
| E1 | Results against the targets set at the start; review of the process; E2 and E3 designs frozen | Done (22 Oct 2026) |
| E2 | The weekly top 20 checked by hand, blind | Done (30 Oct 2026): 18 of 20 buyers, target met |
| E3 | Findings and recommendations, in SQL | Done (31 Oct 2026) |
| E4 | Limitations and next steps, leading into the dashboard | Done (31 Oct 2026) |

---

## E1. Results against the targets

The targets were written at the start, in `FINAL_README_TEMPLATE.md`, before any data was labelled. They are judged as written, not adjusted to the results.

| Target | Goal | Result | Status |
|---|---|---|---|
| Successful daily pipeline runs | at least 95% | 43 of 44 scheduled runs since 22 Sep 2026 (97.7%). The one failure (6 Oct, a GitHub runner shutdown) lost no data: the next run's two-day window recovered its ads, and a test confirms no day is uncovered | **Met** |
| Classifier precision on the "buyer" class | at least 0.85 | **0.385** on the sealed test set (95% range 0.22 to 0.57): 10 of the AI model's 26 flags are buyers | **Missed** |
| Genuine buyers in the weekly top 20, checked by hand | at least 80% | **18 of 20 (90%)**, 95% range 70% to 97%, week of 19 Oct 2026, blind (E2); a random 20 from the same week: 3 of 20 | **Met** |
| Time for a founder to shortlist 10 qualified targets | under 10 minutes | Needs the dashboard; moved to Deployment | Open |

Also met, from Data Preparation: 13 of its 14 objectives in full, the 14th in part (`BUILD_LOG.md`, "Data Preparation complete").

### Why the precision target was missed

1. **The target was set against the wrong baseline.** It was written when keyword matching looked 16% precise, a quick count of company types in the feasibility probe (40 of 244 ads from end-user companies) made before the labelling guide existed. Judged by the guide, blind, the real baseline is 4.4% to 6.5%. A target of 0.85 assumed the problem was about three times easier than it is
2. **There is a ceiling below 0.85.** Two careful labellers agreed at kappa 0.71 in September (92% raw agreement) on whether an ad is a buyer's. No model can be expected to agree with one labeller more than careful people agree with each other, and Adzuna gives only 500 characters of each ad
3. **The model cannot tell who the poster is.** 9 of the AI model's 16 false flags on the test set came from recruiters, vendors and consultancies that the registry rules recognise. Combining the two is the leading idea for a version 2 (Q88), to be judged on fresh labels

What the result is worth anyway: from about 1 buyer in 18 to about 4 in 10, a seven-fold improvement that the confidence ranges confirm. It is reported as a miss against the target, with this context beside it, never instead of it.

---

## E1. Review of the process

### What went well

- **Numbers that can be trusted.** Every model design was frozen before scoring and the sealed test set was used once. Each headline number traces to a script and a commit
- **Quality built in.** 185 automated checks run on every build; a failure stops publication. The data product has a safety test for Adzuna's terms and personal data
- **Zero cost.** Collection, warehouse, models and AI all run on free tiers, inside their limits by design (budget guard, cache)
- **Decisions recorded as questions.** 94 cleaning and modelling questions, each with what was checked and what was done, including those answered "no"

### What went wrong, and what it taught

- **The September labels were an AI-assisted draft.** They overstated buyers (12.6% against 6.45% blind) because a template shortcut was applied. All 300 were relabelled blind; the draft is kept as history. *Lesson: get blind human labels before setting any target*
- **The first pass of the test labels was too fast.** Abdelrahman noticed, said so, and relabelled carefully; the first pass is kept, discarded. *Lesson: labelling is slow work and needs its own time*
- **The prompt was written partly from the training ads**, so the AI's training score (0.61) was optimistic, as recorded before the test. *Lesson: keep a slice of training labels unseen for prompt writing too*
- **Smaller incidents:** a runner shutdown (6 Oct), wrong company matches (Apple, OCBC) fixed by an alias and an override, scheduled runs starting hours late on busy days, and a screenshot tool that needed two fixes after an Edge update

### What I would do differently

- **Set targets as improvements on a measured baseline** ("at least five times the keyword precision"), after the baseline is labelled blind, rather than as absolute numbers fixed in advance
- **Label more buyers for the test set.** 14 buyers give ranges about 35 points wide. Drawing more ads from the search terms that yield buyers, with weights to correct for it, would narrow them at the same labelling cost
- **Put the registry evidence in front of the AI from the start**, since it covers exactly what the model cannot see

---

## E2. The weekly top 20, checked by hand (design frozen 22 Oct 2026, before any list was built)

**The list,** exactly as a founder would get it on a Monday:
1. Postings in the data product **first posted** in one Monday-to-Sunday week (Singapore time): the most recent complete week whose postings the AI has fully labelled, expected 19 to 25 Oct 2026
2. Kept: those the AI model calls **BUYER**
3. **One posting per company**, the one with the highest text model score, since a company is contacted once
4. Ranked by the **text model's score**, highest first; the **top 20** form the list

No filter on registry evidence: the list is what the frozen models produce. The registry evidence is shown on the dashboard, not used to cut the list.

**The check, blind:** the 20 are mixed with **20 postings drawn at random** (seed 20261026) from the same week's postings in the data product, not already in the 20. The 40 are shuffled and Abdelrahman labels them with the same guide, as BUYER, NOT_BUYER or UNSURE, from the same company, title and 500-character description, without knowing which are which. The random 20 show what an unfiltered list holds that same week.

**The measure:** the share of the top 20 labelled BUYER (UNSURE counts as not a buyer), with its 95% Wilson range. The target is met if at least 16 of the 20 are buyers, the 80% as written. With 20 ads the range is wide, so it is always reported. The same for the random 20, for comparison.

**Kept apart:** these 40 labels are fresh and may later help judge a version 2, but they are never added to the sealed test set, and nothing is changed because of them within this evaluation.

### Result (30 Oct 2026)

The list was built by `labelling/build_weekly_check.py` exactly as frozen, from the week of 19 to 25 Oct 2026 (4,296 postings, all labelled by the AI; 505 AI buyers from 301 companies). Abdelrahman labelled the 40 shuffled ads blind on 30 Oct; `analysis/weekly_check.py` then opened the key and scored them. Full tables in `docs/WEEKLY_CHECK.md`.

| Group | Buyers | Share | 95% range |
|---|---|---|---|
| Top 20 | 18 of 20 | 90% | 70% to 97% |
| Random 20, same week | 3 of 20 (3 unsure) | 15% | 5% to 36% |

**Target met as written: 18 of the top 20 are genuine buyers, against at least 16.** Read it with three cautions:
- **The range is wide.** With 20 ads, the lower end of the range (70%) is below 80%, so the check is consistent with a true rate somewhat under the target. One week, one labeller
- **The ranking does the work.** About 4 in 10 of all AI-flagged postings were buyers on the sealed test; the top of the list, sorted by the text model and cut to one posting per company, is far richer. The two methods agreeing makes a lead more likely real, which is why the combined list beats either alone
- **Both misses are sellers:** NCS (implementing SuccessFactors for clients) and No deviation (a consultancy working for a pharma client), the AI's known weakness. The registry marks NCS as an IT vendor, so the dashboard's warning would have shown on one of the two; it also marks two genuine buyers (StarHub as a government IT supplier, Dyson Operations as a consultancy), which is why the warning is shown beside the lead rather than used to remove it

In the random 20 the AI had called 3 BUYER, of which 2 were labelled buyers (the third unsure); of the 17 it did not call BUYER, 1 was a buyer (Mercedes-Benz Singapore, owning a point-of-sale integration). The random 20 hold 15% buyers against 4.4% to 6.5% on the earlier blind sets; they come from the data product, which already leaves out hidden employers and job boards, and the range is wide, so this is not read as a change in the market.

---

## E3. Findings: the questions (frozen 22 Oct 2026, before any was run)

Each is answered with SQL in `transform/analyses/` once the AI has labelled the backlog. **Every count of "buyers" in E3 is AI-flagged, not confirmed**: on the sealed test, about 4 in 10 AI-flagged postings were real buyers. Findings compare groups using the same yardstick and say so.

| # | Question | Measure |
|---|---|---|
| F1 | How much of the keyword signal is noise, and who makes it? | Share of keyword postings from recruitment agencies, IT vendors, consultancies, government IT suppliers and hidden employers (registry evidence); the blind-labelled buyer share (4.4% to 6.5%) |
| F2 | Which industries and system families have the most likely buyers? | AI-flagged buyer postings and the share of postings flagged, by ACRA industry section and by system family |
| F3 | How many new likely buyers does a founder get each week? | Distinct companies with at least one AI-flagged buyer posting per week, and how many were not flagged in any earlier week |
| F4 | Which government agencies are hiring for systems, and do they buy IT on GeBIZ? | Government buyers among AI-flagged postings, with their GeBIZ IT awards |
| F5 | Which consultancies and vendors are hiring most for system work? | Keyword postings in the last 30 days from companies with seller evidence: possible partners or subcontracting leads for a small studio |
| F6 | How is demand moving week to week? | Weekly keyword postings by system family, Singapore only (`mart_market_weekly`) |

The recommendations for a studio founder (who to contact, what to specialise in, whom to approach as a partner) are written from F1 to F6 and the E2 result.

### Results (31 Oct 2026)

Run by `analysis/findings.py` on the warehouse built on 30 Oct 2026, with every posting labelled by the AI. Tables in `docs/FINDINGS.md`. Collection began on 21 Sep 2026, so "all weeks" means about six. Two questions found while reading the results are in `docs/CLEANING_QUESTIONS.md` (Q66, Q67).

**F1. Most of the keyword signal is noise, from two sources.** Of 15,259 Singapore keyword postings, 39% come from posters the registers mark as sellers or who hide their name: IT vendors 15.0%, recruitment agencies 11.8%, consultancies 5.7%, government IT suppliers 3.6%, hidden employers 3.2%. The other 61% have no seller evidence, yet on the blind labels only 4.4% (sealed test) to 6.5% (training) of all keyword ads come from a company buying a system. So the second, larger source of noise is the role itself: most ads mention a system because the job uses it, not because the company is adopting one.

**F2. Buyers are spread across industries; system families differ more.** By industry, the most AI-flagged postings are in information and communications (258), finance and insurance (189) and administrative services (179), with 464 from companies not matched to the register. Among industries with at least 150 postings, the share flagged is highest in education (18.1%), finance (12.9%) and manufacturing (12.3%), and lowest in wholesale and retail (6.5%). By system family, ERP has the most AI-flagged postings (588, from 315 companies), while IT service management (19.1%), supply chain (17.4%), HR and payroll (16.8%) and data and analytics (16.1%) have the highest shares. CRM is large (3,519 postings) but only 4.7% flagged, and commerce 2.4%: their ads are mostly sales and marketing roles that use the system, which the labelling guide counts as not buying.

**F3. A founder gets more leads each week than can be contacted.** In the three weeks with all 38 search terms, 146, 88 and 193 companies had their first AI-flagged posting, and 43, 60 and 108 more were flagged again. At about 4 in 10 confirmed overall, that is dozens of genuine new buyers a week; the limit is the time to check them, which is why the ranked top 20 (18 of 20 confirmed in E2) is the product, not the full list. Companies flagged again and again are hiring for a project over weeks, a stronger signal than a single ad.

**F4. Agencies hiring for systems do buy IT through GeBIZ.** 15 of the 37 government agencies in the data have AI-flagged postings, and every one has IT contracts in the GeBIZ awards (5 to 184 each). The Maritime and Port Authority (25 flagged postings, 30 IT contracts, the latest in March 2026) and the Land Transport Authority (7, 25) stand out. GovTech (22, 184) is a special case: it builds systems for other agencies, so its hiring is closer to a supplier's. For a studio, these agencies are reached through GeBIZ tenders, not cold email.

**F5. The firms hiring hardest for system work are the large integrators.** In the last 30 days: Accenture (136 postings), NCS (108), ABeam (104), Capgemini (39), FPT (44), ITCAN (31) and Activate Interactive (29) are plausible subcontracting partners for a small studio. Salesforce, Google, ServiceNow and TikTok are product companies, reached through partner programmes rather than subcontracting. Two names show a limit of the registry rules: Michael Page is a recruiter registered as a consultancy (still a seller), and Temasek International is registered as a management consultancy (Q66).

**F6. Week-to-week swings are mostly the board, not the market.** Keyword postings ran 1,723 to 4,653 a week, but only 11 search terms ran until 3 October, Adzuna's whole board nearly doubled in the week of 19 October and fell back, and the six-page cap left 1,395 matching ads uncollected that week. In the three comparable weeks, keyword postings per unit of board volume were 100, 87 and 107 (week of 5 Oct = 100). The mix is steady too: ERP was 27%, 29% and 27% of keyword postings. Three comparable weeks cannot show a trend; the dashboard's market page should show demand relative to the board and say how many weeks it rests on.

### Recommendations for a studio founder

1. **Work from the weekly top 20, and open each ad before reaching out.** Raw keyword search is about 5% buyers; the AI's full list about 40%; the ranked top 20 was 18 of 20. Skip leads with the seller warning unless the ad clearly describes the company's own system
2. **Specialise where buyers are, not where keywords are.** ERP has the most buyers by count, and 14 of the 20 titles in the E2 top 20 name SAP or its HR system SuccessFactors; IT service management, HR and payroll, supply chain and data platforms have the highest buyer rates. CRM and e-commerce keywords mostly find people who use those systems
3. **Look first at finance, manufacturing and education,** where the share of likely buyers is highest among the larger industries; retail and wholesale have the lowest
4. **Approach the large integrators as partners,** since they are hiring for the same work: Accenture, NCS, ABeam, Capgemini, FPT
5. **Watch GeBIZ for the agencies hiring for systems,** such as the Maritime and Port Authority and the Land Transport Authority, rather than contacting them directly
6. **Do not read a busy week as a trend** until the dashboard has more weeks; compare demand with the board's volume

Every buyer count above is AI-flagged, not confirmed, and market figures are Singapore only.

*Job data: Jobs by Adzuna. ACRA and GeBIZ data from data.gov.sg, Singapore Open Data Licence.*

---

## E4. Limitations and next steps (31 Oct 2026)

What this project cannot tell a user, grouped by the standard questions about any measurement: does it measure the right thing (**construct**), is the measurement itself sound (**internal**), and does it hold beyond these ads and weeks (**external**). Then what comes next.

### Does it measure the right thing?

1. **Hiring is a proxy for buying.** A job ad shows a company staffing a system project, not that it will buy from an outside studio. Many companies buy without hiring for it, and some hire precisely so they do not need a supplier. Whether flagged companies really bought anything is not known yet (see phase 3 below)
2. **"Buyer" is a judgement.** The labels follow a written guide, but the line between running a system and using one is drawn by a person reading 500 characters. The September draft round, the only one compared with a second judgement, agreed at kappa 0.71; that round was an AI-assisted first draft, since replaced by blind labels, so the agreement between two independent careful people on the official labels has not been measured
3. **An open ad is not a live need.** The collector sees each ad only in its first two days and cannot tell when it closes (Q24); the dashboard shows how long ago it was posted instead

### Is the measurement sound?

4. **One labeller.** Every official label, the sealed test set and the E2 check are Abdelrahman's alone, given blind. Blind removes bias towards the model; it does not remove one person's reading of the guide
5. **Small samples.** The sealed test holds 14 buyers (AI precision 22% to 57%); E2 is 20 ads from one week (70% to 97%). Both results are real; neither is precise
6. **The registry evidence is imperfect in both directions.** 62.6% of ads come from companies matched to ACRA with high or medium confidence. The seller warning wrongly marks some regional head offices (Q66, decision pending) and government suppliers that also buy (StarHub in E2), and misses sellers the register does not know (No deviation in E2)
7. **The AI's weakness is known and unfixed.** On the sealed test, 9 of its 16 false flags came from recruiters, vendors and consultancies. The model is frozen at prompt version 1 on purpose: changing it now would mean tuning on results already seen

### Does it hold beyond these ads and weeks?

8. **One source, one country.** Everything comes from Adzuna's Singapore board. Companies that do not advertise there are invisible, and market figures describe Singapore only; individual leads can be anywhere
9. **Six weeks of history, measured unevenly.** Only 11 search terms ran until 3 October; the six-page cap lost 1,395 ads in the busiest week; Adzuna's whole board swings (Q67). Three comparable weeks cannot show a trend or a season
10. **Free services can change.** The AI runs inside Cloudflare's free daily allowance (about 2,300 postings a day, with occasional unannounced limits); the model could be retired; Power BI's free refresh starts when Microsoft schedules it. Each has a fallback (the text model; a later prompt version on another free model; showing "last refreshed"), but a change outside the project's control could slow it
11. **Public use waits for permission.** Adzuna's terms allow the leads to be shown only with written confirmation of public use. Until then the data product stays private, and the dashboard and website can be shown only with dummy data

### Next steps

**Deployment (the next phase):**
- Build the five-page dashboard in Power BI on the Fluent design, from the private data product
- Time the last open target: a founder shortlisting 10 qualified targets in under 10 minutes, on a week Abdelrahman has not seen
- Ask Adzuna for written permission for public use; only then publish the data to Cloudflare Pages from GitHub Actions, schedule Power BI's refresh well after the daily run, and embed the report in the website

**Version 2, judged only on fresh labels, never the sealed set:**
- Put the registry evidence in front of the AI, or tell the prompt which posters the registers know as sellers (Q88): the leading idea for the AI's main weakness
- Keep head offices (ACRA class 7010) out of the "Consultancy" warning, if Abdelrahman agrees (Q66)
- Repeat the E2 check every few weeks: 40 ads take about 20 minutes, and a few more weeks would narrow the 70% to 97% range
- Raise or adapt the six-page cap on the busiest search terms, within the monthly API allowance
- Show market demand relative to the board's volume on the dashboard's market page (F6)

**Phase 3, validation against real outcomes (from about January 2027):** once three months of leads have aged, check whether flagged companies went on to buy: GeBIZ IT awards by the agencies flagged in F4, follow-up implementation hiring after a lead role, and public announcements of new systems. The design is to be frozen before any outcome is looked at, like every other check in this project.

### Evaluation: complete

Three of the four targets are judged: pipeline reliability met, classifier precision missed (with the reasons in E1), weekly top 20 met. The fourth, the founder's shortlisting time, moves to Deployment because it needs the dashboard.
