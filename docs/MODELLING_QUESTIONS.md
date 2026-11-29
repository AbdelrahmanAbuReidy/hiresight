# Modelling questions

The same habit as `CLEANING_QUESTIONS.md`, for the Modelling phase: every modelling decision starts as an open question, is checked against the data, and only then acted on. Numbering continues from the cleaning questions.

**Noticed** → **Question** → **Checked** → **Answer** → **Action**

---

## M1: a fair test before any model

**Q66. Can the classifier be measured fairly with the labels we have?**
- Noticed: planning the evaluation, before building anything
- Checked: counted buyers in each label set, and who wrote each label
- Answer: **No.** The blind gold set holds only 6 buyers in 50 ads, so a classifier's precision on it could fall anywhere from about 30% to 90%. And the 250 review labels were drafted by an AI (Claude) and reviewed without changes, so testing an AI classifier against them would partly test one AI against another and flatter it
- Action: a new sealed test set, labelled blind by Abdelrahman alone, drawn and locked before any model is built and used exactly once, for the final comparison

**Q67. How should the test set be drawn?**
- Action: the same method as the original sample, so the two are comparable: stratified by the rarest matching search term, square-root allocation, at least 2 per term, weights recorded, fixed seed (20261019). Two improvements from Data Preparation: it samples postings rather than ads, so two reposts of one job cannot both appear, and it excludes every ad already labelled
- Result: 250 postings from all 38 search terms, drawn from 10,098 keyword-matched postings never labelled before; no overlap with earlier labels; weights from 2.5 to 81.3

**Q68. How can the labels stay blind and quick to give?**
- Action: a private labelling page, one ad at a time: title, company, the 500-character description, and an optional link to the full ad on Adzuna. Three answers only, Buyer, Not a buyer or Unsure, because buyer-or-not is the question the classifier answers and where labellers agreed most (92%). No AI suggestion is shown. Each answer is saved as it is given, with whether the full ad was opened, which shows when 500 characters were not enough

**Q69. Should the labeller be able to open the full ad?**
- Noticed: the first labelling page offered a link to the full ad on Adzuna
- Checked: re-read the labelling guide
- Answer: **No.** The guide's first data rule is "judge only what is shown": the classifier only ever sees the company, title and 500-character description, so the answer key must be built from the same information. The link broke that rule
- Action: the test set is labelled from a Markdown file instead, at Abdelrahman's request (`labelling/test_set_to_label.md`), with no links, no search terms and no AI suggestions, and the full guide written into its opening section in the binary form (B, N, U). `read_test_markdown.py` reads and validates the answers; the labelling page is not used

**Q70. Is the first pass of the test labels fit to be the answer key?**
- Checked: compared the 250 answers with the first labelling round and with the guide, before sealing
- Answer: **No.** 49% of ads were answered Buyer against 14.8% in the first round, and none Unsure against 30% before. 57 Buyer notes named no business system: roles that only use a system's output (accountants, HR and rewards leads, planners) and in-house software engineers, both "Not a buyer" under the guide. Asked directly, Abdelrahman confirmed he labelled every ad himself but too quickly
- Action: the first pass is kept as `labelling/test_first_pass_discarded.md` and never used for scoring; the set is relabelled carefully. Comparing the two passes later measures how much speed changed the labels. The checker now seals only on an explicit `--seal`. Note for fairness: the first-pass answers were seen before any model was built, so every model's design is written down and frozen before the final scoring

**Q71. Is the careful second pass fit to seal?**
- Checked: answer counts; every "Not a buyer" whose title names a business system, against the guide
- Answer: **Yes.** 14 Buyer, 225 Not a buyer, 11 Unsure. The 36 system-titled "Not a buyer" answers are staffing firms (Adecco, PERSOL, Manpower, Pasona), IT consultancies and vendors (Accenture, Wipro, TCS, PwC, K2, Avanade) and marketing roles that use a CRM, all as the guide intends
- Action: sealed as `labelling/test_labels.csv` from `test_answers_careful.md`. The fast and careful passes agreed on buyer-or-not for 142 of 250 ads: the fast pass had answered Buyer for 108 ads the careful pass did not, showing how far a hurried reading drifts towards "internal role means buyer"

**Q72. Does the careful answer key agree with the 12.6% baseline?**
- Checked: weighted buyer share on the sealed set, with a 95% interval
- Answer: **No, it is much lower.** 5.6% of the sealed ads are buyers (95% interval about 3% to 9%), 4.4% weighted. The 12.6% came from the review set, whose labels were drafted by an AI and accepted without changes. This is the risk Q66 anticipated: AI-drafted labels found roughly two to three times as many buyers as careful blind human labels
- Action: the keyword baseline is restated from the sealed set (about 1 in 20 rather than 1 in 8), with both figures and their provenance kept in the record. Consequences: only 14 buyers means wide intervals on recall; and models trained on the looser review labels may over-flag

**Q73. Should the training labels be redone by a human?**
- Noticed: 250 of the original 300 labels were drafted by Claude and accepted unchanged, and Claude's labels turned out looser than careful human labels (Q72)
- Decision (Abdelrahman's proposal): he relabels all 300 himself, blind, with the same rules, so every label in the project is human and under one standard. The 37 earlier Buyer labels are re-checked as part of this, not separately, so none is judged twice
- Agreed before starting: if his new buyer share falls inside the sealed set's 95% range, 3.4% to 9.2%, the relabelled 300 become the training labels. If it falls outside, the ads where the two standards disagree are reviewed against the guide before deciding. Bonus measurement: the 50 holdout ads he labelled in September are relabelled too, measuring how consistent his judgement is over time (test-retest reliability)
- Kept: the September labels and their figures (12.6%, kappa 0.71) stay in the record as what they were; the new pass is added, not substituted. Caveat: he reviewed these ads weeks ago, so some memory may carry over
- File: `labelling/relabel_300.md` (no earlier label shown); the checker saves a finished relabel to its own file and can never overwrite the sealed test set

**Q74. Does the human relabel of the original 300 agree with the sealed test set, and why did 37 buyers become 17?**
- Checked: buyer share against the range agreed in Q73; the September holdout against the relabel; every earlier Buyer the relabel changed, with Claude's original reason
- Answer, the decision: 23 Buyer, 269 Not a buyer, 8 Unsure; **6.4% weighted, inside 3.4% to 9.2%**, so as agreed the relabelled 300 become the training labels (`labelling/relabel_300_labels.csv`). One standard now runs through training and test labels
- Answer, consistency: on the 50 holdout ads, Abdelrahman's September and October answers agree on buyer or not for **all 50** (kappa 1.00). His judgement is stable; the earlier gap was not him
- Answer, the cause: of Claude's 37 review Buyers, 15 stayed Buyer, 20 became Not a buyer and 2 Unsure. **31 of the 37 carried the same template reason**, "end-user organisation hiring to adopt, implement, run or govern a business system": Claude labelled from the company type (an end user, not a vendor or agency) plus the keyword, and skipped the guide's third step, whether the role itself runs a business system. The 22 changed ads fall into four groups: analytics, data and AI roles that build in-house capability or analyse data (7); business roles that use a system's output, such as finance, compensation, planning, compliance and sales operations (9); broad transformation or operations leadership with no system named (4); and ads too thin to judge (2, now Unsure). Two ads moved the other way, from Vendor to Buyer: EPAM's in-house data warehouse and Tata Consultancy Services' own Power Platform governance, the guide's "vendor buying for itself" exception
- Lesson: an AI labeller applied a shortcut consistently and confidently, and a human review that agreed with everything did not catch it. Independent blind labelling did

---

## M2: the keyword baseline and the registry rules

**Q75. How far do free, transparent rules get?**
- Checked: rung 0 (every keyword ad) and rung 1 (minus registry sellers, hidden employers, staffing names and "for a client" text), both frozen before scoring, on the 300 training labels
- Answer: **hardly at all on precision.** Rung 0 flags 300 with 6.4% buyers (weighted); rung 1 flags 173 with 6.5% (9.2% unweighted, 95% range 5.8% to 14.5%) and misses 7 of the 23 buyers (recall 61% weighted, 70% unweighted). Across all 11,628 keyword ads, rung 1 removes 42%
- Note: rung 1's rules drew on the step 6 comparison of registers with labels, so its training score is if anything optimistic; the clean figure comes from the sealed set in M5

**Q76. Why does removing sellers not concentrate the buyers?**
- Checked: what rung 1 removed, and what it still calls leads
- Answer: its removals are 94% right (120 of 127 removed ads are not buyers; all 43 from ACRA employment agencies). But most non-buyers are not sellers at all: 157 of the 173 remaining "leads" are ordinary companies whose ad mentions a system in passing (an FP&A manager, an order fulfilment analyst, a quantity surveyor, a tax manager, interns). No register can see that; only reading the role can
- The 7 buyers it lost show blunt rules misfiring: "partnering with" matched "partnering with the business" (Dyson, Sysmex); two IT firms were buying for themselves (EPAM, Tata Consultancy Services, the guide's exception); two companies carry a consultancy industry code but hire for their own systems (Hilton, GLICO); one government role came through a job platform
- Action: rung 1 stays frozen as the measurement of simple rules. The lesson for rungs 2 and 3: the core problem is what the role does, not who posted it, so registry signals go in as evidence a model can weigh, not as hard filters

---

## M3: the own text model

**Q77. Can a model that reads the role do better than the rules?**
- Checked: rung 2, TF-IDF of title and description plus the registry evidence as features, logistic regression with balanced class weights, design frozen and committed before scoring (`5b35f7f`); nested cross-validation, 5 folds repeated 10 times, on the 300 training labels
- Answer: **yes, clearly.** Average precision 0.54 against 0.08 for a random ranking. Half of its top 20 ads are buyers (10 of 20), against about 1 in 13 for keywords. Flagging the same share of ads as rung 1, it reaches 11.5% precision with 87% recall, against rung 1's 9.2% and 70%
- Caveats: results vary a lot between folds (average precision 0.53, plus or minus 0.20), as expected with 23 buyers; and the regularisation chosen sat at the edge of the frozen grid (C = 10 in 48 of 50 folds), so a weaker penalty might have scored higher. The grid is not widened after the fact

**Q78. Has it learned the problem, or an accident of the sample?**
- Checked: the words with the largest weights in the final model
- Answer: **the problem, mostly.** Towards buyer: "systems", "SAP", "governance", "finance systems", "SuccessFactors", "process", "automation". Towards not a buyer: a recruitment-agency registration, entry-level seniority, "executive", "sales", "consultant", "solutions". This mirrors the labelling guide, which the model never saw. One accident to watch: "SAP" is also a search term, so part of its weight may reflect how the sample was drawn

**Q79. Where does it go wrong, and does adding the rules in front fix it?**
- Checked: the top 20 and the lowest-ranked buyers; then, once and labelled exploratory, removing rung 1's ads before ranking
- Answer: its top 7 are all buyers. Its false alarms are staffing firms and IT consultancies writing system-heavy ads (Tap Growth ai, NSearch, Michael Page, PERSOL, Infosys): the text reads like a buyer's, only the poster gives it away. Its misses include the vendor-buying-for-itself cases (EPAM, Tata Consultancy Services). Putting the rules in front does **not** help: the top 20 falls from 10 buyers to 8, because the rules also remove buyers the model ranked highly (Dyson, Sysmex, GLICO). The model already weighs the registry evidence, which works better than filtering on it
- Action: rung 2 stays as frozen; the combination is recorded and not pursued, to avoid trying variants until one looks good

---

## M4: the AI model (rung 3)

**Q80. Which AI provider can label ads every day, free, under suitable terms?**
- Noticed: the project's rule is that every resource is free, and the ads are Adzuna's content, which may not be republished
- Checked: about 15 providers against four requirements (free permanently, enough volume for about 400 ads a day, no training on or human review of what we send, allowed for ongoing use), using each provider's own terms for every deciding fact; also the most-starred GitHub repositories offering "free API keys". Full comparison: `AI_PROVIDER_RESEARCH.md`
- Answer: **Cloudflare Workers AI** is the only option meeting all four: 10,000 free neurons a day, and "Cloudflare does not use Customer Content processed by Workers AI to train AI models". Attractive alternatives failed on their terms: Google's free Gemini tier uses content to improve its products and allows human review; NVIDIA's free tier is "for internal testing and evaluation purposes, not in production" and collects content to improve its models; Hugging Face gives free accounts no credits; DeepSeek's API is cheap but paid; Groq's daily token cap covers only about 130 ads
- On GitHub: the top "free API" repository is a legitimate directory of providers' own free tiers; the most-starred "free access" project works by reverse-engineering other websites, and repositories sharing keys usually share someone else's leaked credentials. Neither is used
- Action: Cloudflare, with two mid-size open models as candidates, Qwen3 30B and Gemma 4 26B (about 3,400 and 6,000 neurons a day). Both are scored on the training labels within one day's allowance; the better one is frozen with its prompt before the sealed test. Credentials live in the git-ignored `.cloudflare.env`. Groq is noted as a possible backup; DeepSeek as the next step if the free rule ever relaxed

**Q81. How well does an AI model following the guide label the training ads?**
- Checked: set-ups A (Qwen3 30B, thinking off) and B (Gemma 4 26B, thinking off) on the 300 training labels, with the frozen prompt version 1 (committed `acb552a` before scoring)
- Answer: **far better than any earlier rung.** A flags 36 ads and catches 22 of the 23 buyers: precision 61% (95% range 45% to 75%), 69% weighted, recall 96%, F1 0.75, at 3.9 neurons an ad (about 1,600 of the 10,000 free a day for 400 ads). B flags 36, catches 20: precision 56%, recall 87%, F1 0.68, 6.1 neurons an ad. Neither returned an invalid reply
- Caveat: prompt version 1 includes rules written after studying how the draft labels differed from the blind relabel of these same 300 ads (Q74), so the training score is likely optimistic. The sealed test set decides
- Note: set-up A also answers UNSURE for 47 of the 300, close to how often careful labellers cannot decide

**Q82. Where does the AI model go wrong?**
- Checked: set-up A's 14 false alarms and its one miss
- Answer: **it judges the role well but does not know who the poster is.** 10 of the 14 false alarms are recruiters or consultancies it did not recognise (Recruit Express, K2 Partnering twice, Tap Growth ai three times, Flintex, Hudson RPO, Aryan Solutions, GECO); 4 are borderline judgements (a Mediacorp IT leader "leading ERP/SAP transformation"). Its one miss is EPAM, the vendor buying for itself, which every rung has missed. This is the mirror image of the text model, whose mistakes came from text that reads like a buyer's
- Checked once, exploratory: filtering A's buyers with rung 1's rules raises precision from 61% to 70% but removes 6 real buyers (recall 96% to 70%, F1 0.75 to 0.70)
- Action: not adopted. Using only the rules that removed no buyer on these 300 ads would be choosing filters because they look perfect on the training set; it is recorded as a candidate for a prompt version 2 (telling the model which posters the registers identify as agencies), to be scored once if pursued

**Q83. Does letting the model "think" before answering make it better?**
- Checked: set-up C, the same Qwen3 model with hidden reasoning on, on the 300 training labels
- Answer: **no, worse overall, at nearly five times the cost.** It caught all 23 buyers, one more than set-up A, but flagged 46 ads instead of 36: precision fell from 61% to 50% and F1 from 0.75 to 0.67, at 18.6 neurons an ad against 3.9. Reasoning at length led it to argue ten more ordinary roles into "buyer". More reasoning was not better judgement here, and only measuring showed it
- Action: recorded. Set-up D (Gemma 4 with thinking on) runs after the daily allowance resets. Under the rule frozen before scoring, D would need an F1 above 0.80 to beat A, since within 0.05 the cheaper set-up wins

**Q84. Which AI set-up goes forward to the sealed test?**
- Checked: all four set-ups on the 300 training labels, then the selection rule frozen before scoring
- Answer: D (Gemma 4, thinking on) scored highest: precision 70%, recall 91%, F1 0.792, but at 26.5 neurons an ad and with 12 invalid replies, where its reasoning ran out of room before the answer. A (Qwen3, thinking off): precision 61%, recall 96%, F1 0.746, at 3.9 neurons an ad and no invalid replies. The gap, 0.047, is just within the 0.05 margin, and D cannot fit 400 ads a day inside the free allowance, so **A is chosen on both clauses of the rule**
- Note for honesty: the margin was close. The rule was written before any scoring precisely so that the choice could not be argued after seeing the numbers
- Lesson across the four: thinking helped Gemma (0.68 to 0.79) but hurt Qwen (0.75 to 0.67), and always cost three to five times more. Whether reasoning helps depends on the model, and only measurement shows it

---

## M5: the final comparison on the sealed test set

**Q85. How does every rung do on ads it has never seen?**
- Checked: the 250 sealed test ads (14 buyers, 11 unsure counted as not a buyer), every rung scored once by `analysis/final_comparison.py`, with the procedure frozen in `MODELLING_PLAN.md` before it ran. AI set-up A labelled the 250 ads for 971 neurons (3.9 an ad, as on training)
- Answer: **the AI model is the clear winner, but lower than on training.** It flags 26 ads and catches 10 of the 14 buyers: precision 38.5% (95% range 22% to 57%), 42.8% weighted, recall 71%, F1 0.50. Keywords: 5.6% (3% to 9%). The AI's range lies wholly above the keywords', so the gain is proven: about 7 times the precision unweighted, about 10 times weighted. Registry rules (8.2%) and the text model at the same flag count (8.9%) are ahead of keywords but not provably. The text model asked to flag only 26 ads catches 6 buyers (23.1%, 11% to 42%), proven better than keywords; the AI's 38.5% is ahead of that but the ranges overlap, so not proven
- Cross-check: `evaluate_models.py --final`, written separately in M2, gives the same numbers for rungs 0 and 1

**Q86. Why is the AI model's test score lower than its training score (38.5% against 61%)?**
- Checked: what differs between the two scores
- Answer: three reasons, all expected. (1) **The prompt had seen the training ads:** version 1 includes rules written while studying them (Q81), so the training score was flattering, as recorded beforehand. (2) **Buyers are rarer in the test set** (5.6% against 7.7% unweighted): with the same skill, precision falls when there are fewer real buyers to find. (3) **Small numbers:** 10 of 26, with a range of 22% to 57%, overlapping the training range (45% to 75%); part of the gap may be chance. The text model fell the same way (average precision 0.54 in cross-validation, 0.26 on the test set), which points to optimistic training measures generally, not to anything special about the AI
- Action: the sealed result is the one quoted. No change is made because of it

**Q87. Where do the models go wrong on the test set?**
- Checked: every miss and false flag of rungs 2 and 3 (`analysis/output/final_errors.csv`, git-ignored as it holds ad text)
- AI's 16 false flags: **9 come from posters the rules identify as sellers or hidden** (four recruitment agencies, including PERSOL and The Talent Lever; two IT vendors; a government IT supplier; a consultancy; an anonymous poster). 3 are people who use a system rather than run it (a customs specialist who "owns master data in our ERP", a logistics manager, a procurement manager). 3 are data-platform roles (a data warehouse is not business software under the guide). 1 is a vague transformation lead
- AI's 4 misses: two government ads posted under an umbrella name (Singapore Public Service hiring for LTA, GovTech hiring for HDB), where the model read the agency as "a client"; an IT vendor buying for its own finance operations (the vendor-buying-for-itself case every rung missed in training too); and a union's IT service-management lead, where it wanted explicit evidence of ownership. It also answered UNSURE for 30 of the 250 ads
- Text model's errors at the same workload: 12 of its 20 false flags are consultancies and agencies whose ads read like a buyer's (Accenture, PwC twice, Adecco, K2 Partnering, Huron); its misses are buyers described in less usual words (HRIS security, supply-chain optimisation, collaboration platforms)
- Answer: **the same pattern as in training.** The AI judges the role but does not know the poster; the text model knows typical buyer wording but is fooled by sellers writing it. The AI rejected 16 of the text model's 20 false flags

**Q88. Should the registry rules now go in front of the AI model, since they would have removed 9 of its 16 false flags?**
- Checked once, labelled exploratory: on the test set, keeping only ads both the AI and rung 1 flag gives 16 flags and 9 buyers (precision 56%, recall 64%, F1 0.60, against 0.50). On the training set the same combination made things worse (F1 0.75 to 0.70, Q82)
- Answer: **no, not on this evidence.** One set says yes, the other says no, and choosing the version that looks better on the test set is tuning on the exam: the sealed score would no longer be an honest measure. With 14 test buyers the difference is also within chance
- Action: recorded as the leading candidate for a later version (rules in front, or a prompt version 2 told which posters the registers identify as agencies). It will be judged on newly labelled ads, never on these 250 again

**Q89. Which model goes into the daily pipeline?**
- Checked: the frozen rule (the winner on the sealed set), cost, and the plan's requirement that daily running stays free
- Answer: **rung 3, AI set-up A with prompt version 1**: the highest F1 (0.50), the only rung proven better than keywords at a workload a person could act on, and 3.9 neurons an ad, about 1,600 of the 10,000 free a day for 400 ads. Rung 2, the text model, is the fallback when the free allowance runs out, as the plan designed
- How to describe it honestly: of the ads it flags, about 4 in 10 come from real buyers (95% range 2 to 6 in 10), against about 1 in 18 for keywords, and it finds about 7 in 10 of the real buyers

---

## M6: the winner in daily use

**Q90. How can the AI run every day without ever costing money or paying for an ad twice?**
- Noticed: about 10,400 postings already exist and 230 to 800 arrive a day; the free allowance is 10,000 neurons a day, about 2,500 ads at 3.9 neurons each
- Checked: the measured cost per ad (3.9 neurons) and speed (0.55 seconds an ad)
- Answer: every answer is appended to a committed file (`data/predictions/ai_setup_a_v1.jsonl`) and nothing already in it is sent again; a guard stops at 9,000 neurons a day (UTC), counting the laptop's experiment cache too, so manual work cannot push the account over; newest postings go first, because fresh leads matter most. On the first day the guard stopped at 9,001 neurons after 1,167 postings, and the backlog of 8,734 clears in about four days
- Action: built into `pipeline/predict.py`; the AI step is skipped, never failed, when credentials are missing or Cloudflare is down

**Q91. What should the product show for postings the AI has not reached yet?**
- Noticed: the plan said "fall back to the own model", but the text model has no tested yes or no threshold for daily use; its frozen design only compared it at other models' flag counts
- Answer: **PENDING, plus the text model's score.** Choosing a threshold now, after seeing the test results, would be a decision the sealed test never checked. The score still ranks every posting, and the AI catches up within days
- Action: `ai_verdict` is BUYER, NOT_BUYER, UNSURE or PENDING; `text_model_score` is on every posting

**Q92. How do we know the daily predictions come from the models that were tested?**
- Checked: the model file is the M3 file byte for byte (same SHA-256); the refactors that let the pipeline reuse the classifier and the text model's inputs were followed by re-running M5, which produced an identical `MODEL_COMPARISON.md`; the laptop and GitHub Actions now use the same Python (3.10) and pinned package versions
- Answer: and a dbt test re-checks it every run: `assert_predictions_reproduce_m5` fails unless the stored predictions still give the sealed-test result exactly
- Action: any future change to the prompt or model is a new version with new files, scored and reported next to version 1

**Q93. Does the AI behave on live postings as it did on the test set?**
- Checked: its verdicts on the first 1,703 live postings, and the companies with the most BUYER verdicts
- Answer: **the flag rate matches** (9.9% of live postings called buyers, against 10.4% on the sealed set), and the reasons read sensibly ("Implementing a Finance ERP system", "Leading SAP S/4HANA transformation"). **The known weakness shows too:** three recruitment agencies (Recruit Express, Ambition, K2 Partnering) are among the ten companies with the most BUYER verdicts, and two of the ten newest buyer leads come from registered IT vendors
- Action: the model stays frozen (Q88). The product already carries the registry's `seller_evidence` beside each company, so a user sees "Recruitment agency" next to such a lead; how to present that is a dashboard decision. Putting the rules in front remains the leading candidate for version 2, judged on fresh labels

**Q94. Can the AI's reason go into the product?**
- Noticed: the product leaves out descriptions because Adzuna's text may not be republished
- Answer: the reason is a short line the model writes (at most 200 characters, usually under 12 words), not Adzuna's text, and it tells a salesperson why a posting is a lead. The safety test now also checks it for email addresses and phone numbers. The whole product stays private until Adzuna confirms public use in any case
- Action: `ai_reason` included; reviewed again before any public release

**Q95. Did the daily budget guard keep the AI inside the free allowance on its first day?**
- Noticed: a manual run on GitHub (22 Oct, 12:13 UTC) labelled 906 postings although the laptop had already used about 9,000 neurons that day
- Checked: the guard on GitHub counted only the daily file (5,491 neurons that day); the laptop's experiment cache, holding set-up D's last 3,510 neurons, is git-ignored and invisible there. Cloudflare returned no errors past the limit
- Answer: **no, it overspent once**: Cloudflare's own count for that day is 12,555 neurons, about 2,500 over the free 10,000. **It cost nothing:** the account is on Workers Free with no payment method on file. Worth knowing: Cloudflare did not refuse the requests past the limit, so the guard, not Cloudflare, is what keeps usage inside the allowance
- Action: the usage count now lives in one function shared by the experiments and the pipeline. It counts both answer files, and asks Cloudflare for the account's real usage whenever the token is allowed to read it (Account Analytics: Read), taking the larger figure. Both budgets are now 9,000. The permission was added the same day, and the guard now reads Cloudflare's figure (checked: 12,555, matching the recorded answers)
- Follow-up, 23 Oct: the guard's count and Cloudflare's own daily total agree (9,001 and 9,002 neurons). That morning Cloudflare refused requests once at 8,832, most likely carrying the previous day's overspend into its enforcement; the script stopped, kept its 2,279 answers and the run finished green. On the free plan Cloudflare's block is a second safety net, so the guard limits usage and Cloudflare cannot charge
- Follow-up, 24 Oct: Cloudflare refused again at 05:09 UTC after only 3,481 neurons since midnight. Checked both refusals against our timed records: usage since UTC midnight was 8,832 and 3,481, usage over the previous 24 hours 12,343 and 12,482, and no other window length fits both. The enforcement does not follow the documented midnight reset in any way two refusals can pin down, so the guard is left as it is: the refusal is free and handled, and the second daily run picks up the remaining allowance. Effect: the backlog clears in about six days instead of four
