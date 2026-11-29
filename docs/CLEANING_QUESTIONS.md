# Cleaning questions

Before cleaning anything, I looked at the raw data and wrote down what I noticed as open questions. Each question was checked against the data before any rule was written. A rule was added only when the answer showed a real problem; when the answer was "no", that is recorded too, because checking and finding nothing is part of the work.

Each question follows the same path:

**Noticed** → **Question** → **Checked** → **Answer** → **Action** → **Rows affected**

Row counts are from the data as of 17 October 2026 (12,772 unique ads). The live counts are rebuilt with every run in the `silver_cleaning_log` model.

---

## Step 2: reading the raw files (bronze)

**Q1. Can every raw file be read the same way, even when a search returns nothing?**
- Noticed: some searches return no ads on quiet days, and the files are deeply nested JSON
- Checked: read all files at once, letting DuckDB guess the structure
- Answer: **No.** 34 files had empty result lists, and guessing one structure across hundreds of nested files ran out of memory
- Action: declare the structure of an ad explicitly, so an empty file or a new field from Adzuna cannot break the build

**Q2. Did the collector ever miss a day?**
- Noticed: one scheduled run had failed during collection
- Checked: compared the calendar against the days that have files
- Answer: **Yes, 6 October.** But no ads were lost: every run asks for the last two days, so the next run collected them
- Action: a missing day became a warning, and two missing days in a row an error, since only then are ads really lost

**Q3. Did any run save an error instead of ads?**
- Checked: searched every file's error field
- Answer: **No**
- Action: none needed; a test now fails the build if it ever happens

**Q4. Is any ad missing its id, title, company or date?**
- Checked: counted empty values in each key field
- Answer: **No**, none missing
- Action: none needed; tests now guard each field

---

## Step 3: one clean row per ad (silver)

**Q5. Is the same ad stored more than once?**
- Noticed: the collector asks for two days each morning, and several search terms can find the same ad
- Checked: compared the number of rows with the number of distinct ad ids
- Answer: **Yes.** 28,862 copies of 12,772 unique ads
- Action: keep the earliest copy of each ad, with a tie-breaker so the same copy is always chosen
- Rows affected: 16,090 copies removed

**Q6. If I remove the copies, do I lose which search terms found each ad?**
- Checked: counted ads found by more than one term
- Answer: **Yes.** 3,152 ads were found by two or more terms; keeping one copy would keep only one term
- Action: save every ad and term pair in a bridge table before removing copies

**Q7. Are the timestamps in Singapore time?**
- Noticed: every timestamp ends in `Z`
- Answer: **No.** `Z` means UTC, eight hours behind Singapore, so early-morning ads land on the previous day
- Action: convert to Singapore time, keeping the original too
- Rows affected: 8,071 ads moved to the next day

**Q8. Why did so many dates move?**
- Noticed: 63% seemed too many
- Checked: counted ads by hour of the day
- Answer: most ads are stamped between midnight and 2am Singapore time, 3,857 at 1am alone. That is when Adzuna imports ads, not when employers post them
- Action: recorded as a limitation. Dates are accurate to about a day, fine for weekly and monthly trends, not for time-of-day analysis

**Q9. Does the text contain HTML?**
- Checked: searched for tags such as `<p>` and codes such as `&amp;`
- Answer: **Tags no. Codes yes:** `&xa;`, a broken space code, in 50 ads
- Action: decode the codes

**Q10. Is there text that is not part of the ad?**
- Noticed: many descriptions end in the same odd characters
- Checked: counted the most common endings
- Answer: **Yes.** 1,314 ads end in `J-18808-Ljbffr`, a tracking tag added by a job feed, always identical
- Action: remove it, only when it is at the very end

**Q11. Are the descriptions complete?**
- Checked: lengths and endings
- Answer: **No.** 11,449 ads (90%) are cut at exactly 500 characters and end in `…`
- Action: the missing text cannot be recovered, so remove the marker and flag each cut ad. This also limits what any classifier can learn from the text

**Q12. Does the text contain personal contact details?**
- Noticed: the tool will be public, so recruiters' emails and phone numbers must never reach it
- Checked: searched for email addresses and Singapore phone numbers, then read every `@` found
- Answer: **One email, no phone numbers.** Every other `@` was a social handle (`@abbvie`), a place (`NTU@One-North`) or a price
- Action: replace emails and phone numbers, with a test proving none survive, because future ads may contain more
- Rows affected: 1

**Q13. Does the text contain URLs?**
- Checked: searched for `http` and `www.`
- Answer: **Yes, in 117 ads**, but they are company websites and policy pages, not personal data
- Action: kept. They are public and harmless; they may be stripped later if they confuse the classifier

**Q14. Are all ads in English?**
- Checked: searched for common French, German and Spanish words, and for Chinese characters
- Answer: **Mostly.** About 42 ads are likely in another language, and 16 contain Chinese characters
- Action: kept. Too few to matter for statistics; noted for the classifier

**Q15. Can I trust the location field to tell me the job's country?**
- Checked: counted the values of the location field
- Answer: **No.** It says Singapore for every ad on this board, even ads saying "Bangkok based"
- Action: work out the country from the text instead

**Q16. Does an ad that mentions a country mean the job is there?**
- Checked: tagged every ad naming a foreign place in its title or after "based in", then read 40 of the 185 hits
- Answer: **No.** Most were markets covered ("Account Executive - Vietnam"), languages ("Bahasa Indonesia"), company names ("London Stock Exchange") or head offices ("a company based in San Francisco")
- Action: tag a country only for explicit statements about the role, such as "Bangkok based". Nothing is excluded; market statistics simply use Singapore ads only
- Rows affected: 16 ads tagged as based abroad

**Q17. Are the titles written consistently?**
- Checked: counted titles in capitals
- Answer: **No.** 115 titles are entirely in capitals
- Action: left as written for display; titles are lowercased whenever they are compared

**Q18. Are all company names real names?** (open, for step 5)
- Checked: looked for placeholders and very short names
- Answer: **Mostly.** "Confidential" appears on 11 ads and "*" on 1. Short names such as HP, EY and BP are real companies
- Action: handled in step 5, when company names are cleaned and matched to the official register

---

## Step 4: reposts and enrichment (silver)

**Q19. Is removing duplicates by ad id enough?**
- Noticed: a company that cannot fill a role often posts it again, and Adzuna gives the new ad a new id, so step 3 would count it as a new job
- Checked: grouped ads by company and title, ignoring case and punctuation
- Answer: **No.** 690 groups held the same company and title more than once, 847 extra ads in all, most within a week of each other
- Action: group reposts into postings (Q20 to Q23 set the rule)

**Q20. Is every repeat of a company and title a repost?**
- Noticed: a large employer may genuinely hire several people with the same generic title
- Checked: compared each ad's description with the previous ad in its group
- Answer: **No.** Standard Chartered's ten "Senior Engineer" ads were identical word for word, one job posted ten times in 17 days. But Emerson's two "Senior / Manufacturing Engineer" ads described different work
- Action: a repeat counts as a repost only when the descriptions are also nearly the same

**Q21. Which similarity measure tells reposts from different jobs?**
- Checked: tried Jaro-Winkler similarity, a popular measure, on pairs already judged by eye
- Answer: **Not that one.** It scored Emerson's two different jobs 0.90 similar, because long texts sharing an opening always score high
- Action: compared characters changed (edit distance) and words shared instead (Q22)

**Q22. Does Adzuna's 500-character cut affect the comparison?**
- Noticed: some pairs just below the cut-off looked like the same job
- Checked: listed the words that differed in three near-miss pairs
- Answer: **Yes.** Medtronic added one header line to a reposted ad; because every description is cut at 500 characters, the same amount of text fell off the end, and a character comparison called the unchanged ad 23% different
- Action: compare which words appear (word overlap, Jaccard similarity) instead of characters. On ten pairs judged by eye, every repost scored 0.75 or more and every different job 0.66 or less, so the cut-off is 0.7
- Rows affected: 721 ads marked as reposts; 12,772 ads become 12,051 postings (5.6% reposts)

**Q23. Are the similarity scores between 0 and 1?**
- Noticed: a few character-based scores were negative, which should be impossible
- Answer: **No, a bug.** The edit distance function counts bytes, while the length function counts characters, and characters such as `’` take several bytes
- Action: fixed by measuring both in bytes; then replaced by word overlap anyway (Q22). Also, the first ad in each group now has no score rather than zero, since it has nothing to be compared with

**Q24. Can I tell whether an ad is still open?**
- Noticed: the plan included first seen, last seen and a "still live" flag
- Checked: counted days between the first and last time each ad was collected
- Answer: **No.** The longest gap is 2 days for every ad, because the collector only asks for ads from the last two days. It never sees an ad again once it is older
- Action: replaced the flag with recency: days since posted, and whether posted in the last 30 days. For finding buyers, fresh intent is the more useful signal anyway

**Q25. Does the search term tell me which kind of system an ad is about?**
- Answer: **Yes**, once the 38 terms are grouped: SAP, NetSuite and Odoo are ERP; Salesforce and HubSpot are CRM; and so on, in a lookup table of 12 families. Microsoft Dynamics spans ERP and CRM; it is filed under ERP, its main use here
- Action: each ad gets the list of families of every term that found it, so one ad can be ERP and CRM at once

**Q26. Can seniority be read from the job title?**
- Noticed: a company hiring a "Head of ERP" is about to spend far more than one hiring an "ERP Intern"
- Checked: wrote rules from title words, the most senior word winning, then read 40 random results and a sample of titles with no band
- Answer: **Mostly.** Three kinds of miss were found and fixed: "Executive Assistant to the CEO" was called Leadership because of "CEO"; "SVP" and "Leader" were not in the word lists
- Action: bands Entry, Professional, Senior, Manager, Leadership. 1,201 ads (9.4%) have no seniority word in the title and stay "Not stated"

**Q27. Does a country named in a title tell me anything, if not where the job is?**
- Noticed: in step 3, "Account Executive - Vietnam" turned out to be a job covering Vietnam, not based there
- Answer: **Yes**, it tells me which markets the company is selling into or expanding in, which is useful for a lead
- Action: recorded as markets named in the title, kept apart from the job's country. "Bahasa Indonesia" (a language) and "us" (matches "join us") are excluded
- Rows affected: 155 ads

**Q28. Is the same company always spelled the same way?** (open, for step 5)
- Noticed: the repost check groups by company name, and both "OCBC" (107 ads) and "OCBC Bank" (106 ads) appear
- Answer: **No.** A repost posted under a different spelling is not caught yet, so the repost rate is a lower bound
- Action: step 5 groups company name variants; the repost check will then use the cleaned company

---

## Step 5: one record per real company (silver)

Data as of 18 October 2026: 13,701 ads, 4,085 company spellings.

**Q28 (answered). Are reposts under a different spelling of the company being missed?**
- Checked: re-ran the repost check on resolved companies instead of raw spellings
- Answer: **Yes, a third of them.** Reposts rose from 799 to 1,212. Reading them showed they are genuine: "RTX" and "RTX Corporation", "Google" and "Google LLC", "NCS Pte Ltd" and "NCS Group", the same title and near-identical text days apart. Companies post the same job under different account names, probably through different job sites feeding Adzuna
- Rows affected: 486 reposts found only after company names were resolved

**Q29. Are company names written consistently?**
- Checked: counted distinct spellings at each stage of tidying
- Answer: **No.** 4,085 spellings. Ignoring capitals left 3,917; ignoring punctuation 3,825; removing legal endings ("Pte. Ltd." on 828 names, "Pte Ltd" 286, "Inc." 124, "Limited" 110 and others) 3,525; removing place words ("Singapore", "Asia Pacific") 3,377; removing generic words ("Group", "Holdings", "Bank") 3,317
- Action: standardise every name through these stages. Every merge each stage caused was listed; the 50 largest and a random 45 of the smaller ones were all read, and all were correct (OCBC = OCBC Bank = OCBC Group; Roche Holding AG = Roche Singapore = Roche)

**Q30. After tidying, are there still near-duplicate names?**
- Checked: compared names with Jaro-Winkler similarity, a measure designed for short strings. Comparing all pairs would take about 5.5 million comparisons, so only names starting with the same three letters were compared (blocking), 6,896 pairs
- Answer: **Yes, but the score cannot decide them.** True and false matches were mixed at every score: "Rolls Royce ~ RollsRoyce" 0.98 (same), "Singapore Pools ~ Singapore Post" 0.96 (a lottery and the postal service), "Citi ~ CITIC" 0.96, "Cloudera ~ Cloudflare" 0.94
- Action: fuzzy matching is used only as a list to review, never to merge automatically. The patterns it revealed were fixed with exact rules instead: names compared with spaces removed ("rollsroyce"), more legal endings ("AB", "Pty", "Pvt", "SE", ".com"), a trailing "&", and duplicate-account numbers ("Mixpanel-1", "Shopback 2")

**Q31. Can text rules catch every variant?**
- Answer: **No.** Abbreviations share no letters with the full name (GovTech and Government Technology Agency); some names add words (Micron Technology, Micron Semiconductor Asia Operations); some differ only in a plural (Keppel Data Centre and Centres)
- Action: a hand-made alias list of 12 entries, each with a written reason, added only after reading the pair. A test fails if an alias points to a company that does not exist; another warns if an alias stops matching anything

**Q32. Which mistake is worse: merging two different companies, or missing a merge?**
- Answer: **Merging.** If Standard Chartered and Standard Aero were merged, a bank's buying signals would be credited to an aerospace firm, and every number about both would be wrong. A missed merge only splits one company's ads in two, and can be fixed later
- Action: every rule is cautious. When in doubt, names stay apart. The cost is that some true variants remain unmerged, so the company count is an upper bound

**Q33. What about posters who hide their name?**
- Checked: searched for "Confidential", "Private Advertiser", "Client of" and names left empty after tidying ("*")
- Answer: **49 ads** from anonymous posters under 8 spellings
- Action: flagged and grouped under one row named "Anonymous poster". They count in market statistics but can never be a buyer lead, since there is no one to contact. A test fails if an anonymous spelling ever lands in a real company. In the repost check, each anonymous spelling stays separate, so two different "Confidential" posters are not treated as one

**Q34. Should a subsidiary join its parent?**
- Noticed: OCBC Bank and OCBC Property Services; Johnson & Johnson Innovation and Johnson & Johnson Innovative Medicine; Samsung Electronics America and Samsung Electronics Peru
- Answer: **Not at this stage.** Spellings of the same company are merged; different businesses of one group stay separate. Who owns whom is a fact in the official company register, not something to guess from names
- Action: ownership is left to step 6, which matches companies to the register

**Result:** 4,085 spellings resolved to **3,263 companies, a 20% collapse rate**. 2,680 companies appear under one spelling; Micron appears under eight.

---

## Step 6: bringing in the company register and government purchases

Sources downloaded 19 October 2026 from data.gov.sg: ACRA Information on Corporate Entities (2,124,508 entities, updated 14 October) and GeBIZ awards (18,464 awards, April 2021 to March 2026).

**Q35. Do the outside datasets still exist, and what do they really contain?**
- Checked: queried each dataset's metadata and sample rows before planning
- Answer: **Yes, but not quite as the September notes said.** The detailed ACRA collection carries industry codes, officers and former names, which the feasibility study had only "reported". GeBIZ ends in March 2026, six months before the first job ad, because it follows government financial years and is updated yearly
- Action: use the detailed ACRA collection; use GeBIZ to identify buyers and sellers, not yet to test whether an ad led to a purchase (that waits for the next GeBIZ update, around April 2027)

**Q36. Does the register include government bodies?**
- Noticed: the feasibility notes said the basic register covered government bodies through other issuing agencies
- Checked: counted entities by issuing agency
- Answer: **No.** Every entity was issued by ACRA. Ministries and statutory boards are not in it
- Action: government employers are identified through GeBIZ instead, where they appear as buying agencies. The basic register added nothing the detailed collection lacked, so it is not downloaded

**Q37. Can the ads' company names be matched to legal names?**
- Noticed: ads say "Google"; the register says "GOOGLE ASIA PACIFIC PTE. LTD."
- Action: the step 5 cleaner became a shared macro, so both sides are cleaned by the same code, then matched in a ladder from most to least certain, recording the method for every match

**Q38. Are the matches correct, not just numerous?**
- Checked: read random samples of every rung
- Answer: **Not at first.** The first version matched 76% of ads, but about 1 in 5 cleaned-name matches was wrong ("FP Global" became "fp" and matched an unrelated firm; "Crypto.com" matched a deregistered company called Crypto) and about half of former-name matches were wrong ("Deel" matched a trading firm that once used that name; "HP" was once the legal name of EHP Pte. Ltd.)
- Action: cleaned-name matches limited to live entities and names of four or more characters; former-name matching dropped. A second sample of 40 found 38 correct
- Rows affected: reliable matches cover 62.6% of ads (58.0% high confidence, 4.6% medium)

**Q39. When several registered entities share a name, which is the company?**
- Checked: for each tie, whether the tied entities share an industry
- Answer: **Often not.** Google's three entities are all technology; Akamai's two are a technology firm and a restaurant. 176 companies tie across industries
- Action: every match carries a confidence. Low-confidence matches keep the candidate UEN but contribute no industry or size, so a wrong entity cannot mislabel a company

**Q40. Can a brand be found when its legal name is completely different?**
- Noticed: OCBC showed five officers and one year of age, which is impossible for one of Singapore's largest banks
- Answer: **No, not by name.** The bank is registered as Oversea-Chinese Banking Corporation Limited; name matching chose a new holding company called OCBC Group
- Action: a small override list of hand-checked registrations, verified against the register, with a reason for each; and two Accenture aliases ("ACN SG Svc" uses Accenture's stock ticker)

**Q41. Are all the "companies" in the ads real employers?**
- Noticed: the largest unmatched names included SmartRecruiters, Zohorecruit, Recruit CRM and re-zoo-me
- Checked: read sample ads from each suspected account
- Answer: **No.** Ten accounts are hiring software or job aggregators posting other employers' ads: "Leadout Capital" posts Salesforce's ads, Lever posts Crypto.com's, Greenhouse posts StraitsX's. LinkedIn was checked and is not one: its ads are for its own staff
- Action: flagged like anonymous posters: the employer is hidden, so they are never matched to the register and never become buyer leads
- Rows affected: 483 ads with a hidden employer (anonymous and platforms)

**Q42. Are names written in ways the cleaner still misses?**
- Checked: read the largest unmatched names
- Answer: **Yes.** Some feeds prefix a number code ("7600 Accenture Pte Ltd Company", "1011 United Overseas Bank Ltd"), and "&" and "and" were treated differently ("Johnson & Johnson", "Johnson and Johnson")
- Action: the shared macro now strips a leading code of three or more digits and treats "&" as "and". This also improved step 5: 3,263 companies became 3,247, and reposts found rose from 1,212 to 1,258

**Q43. Which government tenders are IT purchases?**
- Checked: compared a loose keyword list ("system", "platform", "data") with a strict one, reading samples of each
- Answer: **The loose list was wrong too often:** audio-visual systems, wafer equipment, vehicle scanners and a renovation. The strict list misses a few real IT buys ("Whole-of-Government ePfile System")
- Action: the strict list, so IT award counts are a lower bound. About 1,400 IT awards

**Q44. Does the register help tell buyers from sellers?**
- Checked: compared the industry of each labelled ad's company with its hand label, using the official industry classification rather than anything tuned to the labels
- Answer: **Yes, strongly.** Of the 37 reliably matched ads whose company ACRA registers as an employment agency, 30 were labelled AGENCY and none BUYER. Of the 23 ads from companies that have won government IT contracts, 18 were labelled VENDOR and one BUYER
- Action: recorded as features for the classifier phase: industry role hint and government IT sales

**Q45. Can the register estimate company size?**
- Checked: compared number of officers with companies of known size
- Answer: **No.** A small startup showed 34 officers, more than NVIDIA's 30. Officer counts reflect governance, not headcount. Only 834 entities name an auditor, so that cannot help either
- Action: no size band is built, rather than one that looks precise and is not. Kept instead: company type (public or private), years registered, and observed hiring volume. Recorded as a plan change

---

## Step 7: the hand labels in the warehouse

**Q46. Can every labelled ad still be found in the cleaned data?**
- Checked: joined the 300 ad ids in the sample key to the cleaned ads
- Answer: **Yes, all 300**
- Action: a test now fails if a labelled ad ever goes missing

**Q47. Are all labels the same kind of evidence?**
- Answer: **No, there are three kinds.** Independent labels (two people, blind, 50 holdout ads) measure how hard the task is. Reviewed labels (one labeller, checked by a second, 250 ads) are the answer key for the baseline. Adjudicated gold labels (decided after reading both independent labels) are the best answer key for testing classifiers, but counting the gold as a labeller would make agreement look perfect
- Action: every label row records its labeller and its kind, and a test fails if a kind appears outside its set

**Q48. Does the warehouse reproduce the numbers already published?**
- Noticed: the 12.6% baseline and the agreement figures were calculated in Python, outside the pipeline
- Checked: recalculated each one in SQL from the warehouse
- Answer: **Yes, exactly.** Buyers 14.8% unweighted and 12.6% weighted; raw agreement 62%; buyer-or-not agreement 92%; Cohen's kappa 0.53 on five labels and 0.71 on buyer or not
- Action: two tests pin these numbers. Changing a single label (the lightest-weighted buyer) moves the baseline to 12.51% and fails the build, so the answer key can only change on purpose

**Q49. Does each label carry its sampling weight?**
- Answer: **Yes.** Rare search terms were over-sampled so they could be seen at all; without weights the buyer share reads 14.8% instead of 12.6%
- Action: the weight travels on every label row

---

## Step 8: the star schema (gold)

**Q50. What exactly is one row in each fact table?**
- Checked: counted rows against distinct keys in each source
- Answer: job ads, one row per ad (but real demand is distinct postings); labels, one row per ad, labeller and set; government awards, one row per tender **and supplier**: 18,464 rows but only 12,052 tenders
- Action: every grain is written into the table's description; tender counts must use `count(distinct tender_no)`, since counting rows would overstate government purchasing by about half

**Q51. How does one dimension serve two roles?**
- Noticed: every award has a buying agency and a supplier, and both are companies
- Action: `fact_tender_award` carries two keys into the same `dim_company`, buyer and supplier (a role-playing dimension). Dates do the same: posting dates and award dates both point to `dim_date`

**Q52. What happens to facts whose company never posted an ad?**
- Answer: most GeBIZ suppliers and agencies are not in `dim_company`, and an empty key would make an inner join silently drop their awards
- Action: an unknown member, "Not in job ads", that such facts point to. Tests check every foreign key in every fact finds its dimension row

**Q53. Which key should join companies?**
- Answer: our own entity-resolution id, not the official UEN, because about a third of companies have no reliable registration and a key must exist for every row

**Q54. Does the gold layer hold exactly what silver holds?**
- Checked: row counts of every gold table against its silver source
- Answer: **Yes**, with one extra row in `dim_company`, the unknown member. A test enforces it

**Q55. Can the star schema answer a real business question in one query?**
- Checked: "In Singapore, which industries are hiring for ERP, counted in real postings, leaving out sellers and hidden employers?"
- Answer: **Yes**: financial services 236 postings, manufacturing 232, wholesale and retail 227, then administrative services, professional services, transport and construction
- But the biggest group is industry unknown: 955 postings from companies with no reliable registration. Reported as it is, not hidden

**Q56. Is the result trustworthy company by company?**
- Noticed: the answer listed "Apple Inc." under Education
- Answer: **No, one wrong match.** On its own, "apple" matched an unrelated local business called Apple, the only live entity with that name, so the ladder rated it high confidence. This is the roughly one-in-twenty error measured in step 6. Apple is registered as Apple South Asia Pte. Ltd. A stray Micron spelling ("1100 Micron SemiAsiaOP") was also found apart from Micron
- Action: two aliases with reasons. Lesson: famous brands collide with small local namesakes, so reading real query results is part of testing

**Q57. Are market statistics kept to Singapore?**
- Action: the market mart only reads Singapore-based ads, and a test recomputes its totals from the fact table with the Singapore filter, so a foreign ad leaking in fails the build

---

## Step 9: running by itself, and the data product

**Q58. Can the pipeline run without anyone at the laptop?**
- Action: a second job in the GitHub workflow, after collection: install the pinned tools, restore the external data from a monthly cache (download it on the first run of each month), `dbt build`, export
- Checked: triggered it manually on GitHub
- Answer: **Yes.** 163 checks passed on GitHub's machine, the same as on the laptop. Build and tests took 2 minutes; the monthly ACRA download 8

**Q59. What stops bad data being published?**
- Answer: `dbt build` fails on any error-level test, GitHub skips every later step so nothing is exported, and emails the owner

**Q60. Should a known, explained warning keep appearing?**
- Noticed: the 6 October gap had warned on every build since step 2
- Answer: **No.** A warning everyone has learned to ignore hides the next real one (alarm fatigue)
- Action: an acknowledged-incidents list, each entry with its explanation; the gap test skips those days. The first full build after it had no warnings at all, so any future warning means something new

**Q61. What may leave the pipeline?**
- Answer: only a deliberately minimal data product: postings (title, company, dates, system families, seniority, country, link to the original ad), companies (industry, hiring counts, government buying and selling, seller evidence) and Singapore-only weekly demand. No descriptions, no salary, no hidden employers
- Action: a test fails if a description or salary column appears in any product table, if any posting lacks its Adzuna link and credit, if a title contains contact details, or if a hidden employer appears. A simulated table with a description column was caught
- Rows: 9,951 postings, 2,839 companies, 58 weekly rows; about 410 KB in total

**Q62. Where does the product go?**
- Answer: **nowhere public yet.** Adzuna has not confirmed the public use in writing, and there is no buyer classifier yet
- Action: each run keeps the product as a private workflow artifact for 90 days. Publishing to Cloudflare R2 for the website and dashboard is set up once both conditions are met

**Q63. Does it fit the free tier?**
- Checked: measured the first run rather than relying on the estimate
- Answer: **Yes.** About 6 minutes for a morning run, about 3 for the evening run, plus 8 minutes once a month: roughly 300 of the 2,000 free minutes a month

**Q64. Can a run be checked from a phone or tablet?**
- Action: each run writes a report to its GitHub summary page: unique ads, test results, product sizes and the full cleaning log. The cleaning log is also kept as `docs/CLEANING_LOG.md`

---

## Found while preparing the report images

**Q65. Do company names display cleanly?**
- Noticed: rendering the business-question result for the report showed names such as "4195 Entegris Asia Pte. Ltd." and "8859 Evonik Methionine SEA Pte. Ltd. 8859"
- Answer: **No.** Step 6 taught matching to ignore the number codes some job feeds wrap around names, but the displayed name still carried them
- Action: the displayed company name drops a leading or trailing code of three or more digits. No company name in the warehouse still carries one

---

## Found during Evaluation (E3, 31 Oct 2026)

**Q66. Is every company marked "Consultancy" really a consultancy?**
- Noticed: the partner list in finding F5 named Temasek International as a consultancy, and E2 had shown Dyson Operations, a genuine buyer, carrying the seller warning
- Checked: the hint comes from ACRA industry division 70, which holds two different classes. Class 7020, management consultancy: 162 companies, 712 postings, and in the blind labels 22 not buyers, 1 unsure, no buyer. Class 7010, activities of head offices: 48 companies, 152 postings (Thales, NUHS, Dyson, Delivery Hero among them), and in the blind labels 2 buyers of 6
- Answer: **Partly.** 7020 works as intended (it also catches recruiters and vendors registered as consultancies, which are sellers too); 7010 marks regional head offices, common in Singapore, as consultancies, and they can be buyers
- Action: **none yet, decision pending.** The hint is part of the registry rules frozen for the model comparison and of the seller warning on the dashboard; changing it now would quietly change published results. Proposed for Abdelrahman's decision: keep 7010 out of the hint from the next version, and record that the sealed-test figures were computed with the current rule
- Decision (31 Oct 2026, delegated by Abdelrahman): **fix what users see, keep what was frozen.** A new column, `seller_hint`, is the role hint without class 7010; the data product's seller warning, the funnel and the market mart use it. `role_hint` is unchanged, so the registry rules in `rule_predictions`, the sealed-test comparison and the E3 tables (run before the fix) stay reproducible as published. Hints removed: 50 companies (Dyson Operations, Thales and NUHS among them); Michael Page still carries the warning, correctly
- Rows: 48 companies, 152 postings, 19 of them AI-flagged buyers

**Q67. Do weekly counts measure the market, or the collection?**
- Noticed: weekly keyword postings ran 1,723, 2,043, 3,667, 2,868, 4,653
- Checked: the run log. Only 11 search terms ran until 3 October, all 38 from 4 October. Adzuna's own count of all new ads on the board (the control query) rose from about 3,700 a day to 7,200 in the week of 19 October and fell back. The six-page cap left 1,395 matching ads uncollected that week
- Answer: **Mostly the collection and the board.** In the three comparable weeks, keyword postings per unit of board volume were 100, 87 and 107 (week of 5 Oct = 100)
- Action: the run log is now a dbt source (`collector.runs`), and finding F6 shows every week's terms, board volume, uncollected ads and the board-relative index beside the counts. No cleaning rule: the counts are right, only their reading changes

## Found while running live (Deployment, 4 Nov 2026)

**Q68. Does the daily volume warning point at a real problem?**
- Noticed: every run since 3 Nov passed with one warning, `assert_daily_volume_normal`, so a real drop would look the same as the standing one
- Checked: the warning is 30 Sep: 367 ads against a median day of 1,200. The run log shows 30 Sep ran 12 searches (11 terms and the control query) without errors; from 4 Oct, 39 ran, and volume tripled. Against the 14 days before it with the same search list, 30 Sep was 0.55 of normal; ordinary days range from 0.46 (21 Oct) to 6.5 (4 Oct, the first day of the long list)
- Answer: **No.** The test compared every day with the median of all days, so it measured the change of search list, not a failed collection. Nothing is wrong with the data
- Action: the test now asks two questions a failed run would answer: did fewer search terms run than the day before, and is the day under a third of the median of the previous 14 days with the same search list (at least 7 such days needed). Checked on the real data: nothing flagged. Checked on two invented days: 300 ads from all 39 terms (flagged, against a median of 1,316) and 30 of the 39 terms (flagged). Still a warning, not an error: a quiet day on Adzuna should not stop publishing
- Rows: none changed; one test rewritten

**Q69. Is "ST Engineering" one company under two names?**
- Noticed: the leads page showed SINGAPORE TECHNOLOGIES ENGINEERING LTD in one week and "ST Engineering", with no industry, in another
- Checked: "ST Engineering" is the group's brand: 36 postings, 8 of them AI-flagged buyers, matched to no ACRA entity (the brand shares no legal name). SINGAPORE TECHNOLOGIES ENGINEERING LTD (UEN 199706274H) is the listed parent, 3 postings; its ACRA class is 64202, investment holding, so its industry reads "Financial and insurance". Eight more ST Engineering companies are separate legal entities with their own UENs (Advanced Networks & Sensors, Cloud and Data Centre Solutions and others, several marked IT vendor)
- Answer: **Yes for the brand and the parent; no for the subsidiaries.** The brand is the same group as the parent, as with OCBC; the subsidiaries are different employers, and their seller warnings matter
- Action: proposed as a registry override like OCBC's. Decision (4 Nov 2026, Abdelrahman): **applied, as an alias instead** (`company_aliases`: "st engineering" to "singapore technologies engineering"), because an alias makes brand and parent one company, which then matches the register by the parent's exact legal name; an override would have given two companies the same UEN. Subsidiaries stay separate. The brand now shows the parent's registered industry, "Financial and insurance" (investment holding): accurate to the register, odd to a reader, accepted
- Rows: 36 postings (8 AI buyers) gain registry details; 2 official labels (training) touched

**Q70. Do agencies appear twice, once with their code in front?**
- Noticed: "LTA Land Transport Authority" (15 postings, 8 AI buyers) next to "Land Transport Authority" (28, 10) on the leads page
- Checked: 17 names start with a 2 to 4 letter capital code followed by the full name, nearly all government agencies (GVT, NEA, CAA, CDA, IMD, STB, MAS, NPB, SLA and more). These are Careers@Gov agency codes, not always the initials (GVT for GovTech, IMD for IMDA). For 15 of them the plain name also exists as a company, and only the plain one is marked a government buyer with its GeBIZ awards. One more variant, "Land Transport Authority of Singapore", is left with a dangling "of" once the place word is removed; the alias list already fixes this by hand for URA only
- Answer: **Yes.** 50 postings, 14 AI buyers, sit under a second name without their agency's procurement record
- Action: decision (4 Nov 2026, Abdelrahman): **applied**, as pass 1b of `int_company_aliases`: a name starting with a capital code of 2 to 4 letters joins the rest of its name, and a name ending in a dangling "of" joins the name without it, only when that shorter name is itself a company in the ads. The first version made false merges, found by listing every moved spelling before committing: "DXC Technology", "FTI Consulting" and "GE HealthCare" joined companies literally called "Technology", "Consulting" and "Healthcare". The rule now also requires the shorter name to have two words or more; the 26 spellings it moves were each read by eye and are all the same organisation (agencies, polytechnics, NUS, Mediterranean Shipping, ST Engineering). Missed on purpose: JTC and Enterprise Singapore, whose short names are one word. Ad names only; the shared macro used for ACRA and GeBIZ matching is unchanged
- Rows: 50 postings (14 AI buyers); 5 official labels touched (3 training, 2 sealed test)

**Q71. Why does the Maritime and Port Authority row carry LTA job titles?**
- Noticed: the leads page showed "[Lta-Pt] Deputy Director, Bus Information Systems" under the Maritime and Port Authority of Singapore
- Checked: Adzuna's raw ads. Careers@Gov titles begin with the hiring agency's code in brackets, "[Lta-Dpo] ...". Of the unique ads with an LTA code, 56 are listed by Adzuna under the Maritime and Port Authority, and 15 PUB ads too; the rest of the LTA ads are spread over twelve names (GovTech, "sggovterp", Public Service Division and others). The mistake is in the source, not in our matching
- Answer: **Yes, a real problem.** Of MPA's 168 postings, 26 are LTA's and 6 are PUB's; 9 of them are AI-flagged buyers, so MPA ranks higher on the public sector page than it should, and LTA lower
- Action: decision (4 Nov 2026, Abdelrahman): **applied.** Seed `agency_title_codes` (LTA to Land Transport Authority, PUB to Public Utilities Board, the name GeBIZ uses); in `stg_job_ads` the code in the title decides `company_name`, and Adzuna's own name is kept as `listed_company_name`. Raw ads unchanged. PUB, which no ad name matched before, is now a government buyer with its GeBIZ record (28 IT awards). Result on the leads page, week of 26 Oct: the same LTA job had held ranks 2, 3 and 4 under three names; it now appears once
- Rows: 32 MPA postings move (9 AI buyers); the LTA ads under other government names move too

**Q72. Are Michael Page and Temasek International really consultancies?**
- Noticed: both carry the "Consultancy" warning on the partners page
- Checked: both are registered under ACRA class 70201, management consultancy. Michael Page is a recruitment agency (92 postings, 2 AI-flagged buyers); other recruiters registered under the employment classes already show "Recruitment agency" (317 companies). Temasek International's own ACRA description is "management, employment and service company": the entity that employs Temasek's staff, an investor hiring for its own operations (60 postings, 5 AI-flagged buyers)
- Answer: **Michael Page: the warning is right, the word is wrong** (a seller either way, but a recruiter). **Temasek: the warning is wrong**: it hires for itself
- Action: decision (4 Nov 2026, Abdelrahman): **applied.** Seed `seller_hint_corrections`, applied to `seller_hint` only, as in Q66: Michael Page to "Recruitment agency", Temasek (its ads match TEMASEK INTERNATIONAL PTE. LTD.) to no warning. The frozen `role_hint` stays as it is
- Rows: 2 companies, 152 postings

All four checked together after the rebuild (dbt build 218 of 218, no warnings). The published accuracy figures are unaffected: they come from the frozen seed `published_reliability`. 7 official labels sit on companies these fixes touch (5 training, 2 sealed test); the sealed-test results were computed before and are not recomputed.
