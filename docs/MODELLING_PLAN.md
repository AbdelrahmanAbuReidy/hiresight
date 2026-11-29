# Modelling plan

CRISP-DM phase 4. The goal: a classifier that picks out companies really buying a business system from all the ads that merely mention one, measured fairly against Abdelrahman's blind labels and against the keyword baseline. Decisions and their reasons are logged in `MODELLING_QUESTIONS.md`; build steps in `BUILD_LOG.md`.

## The labels

All official labels are Abdelrahman's, given blind, in round `final_oct` (`fact_label.is_official`):

| Set | Ads | Buyers | Buyer share, weighted | Use |
|---|---|---|---|---|
| **Training** | 300 | 23 | 6.45% | Building and tuning models, with cross-validation |
| **Test** (sealed) | 250 | 14 | 4.42% | One final comparison of every model; never for building |

The two sets share no ad and no posting (tested). Abdelrahman's judgement was stable over a month: his September and October answers on the same 50 ads agree on all 50 (kappa 1.00). The September round, an AI-assisted first draft, is kept as history (`draft_sept`) and not used for modelling.

## The question and the measures

- **Predict:** BUYER, or not, for a keyword-matched ad. UNSURE answers in the test set are reported separately and counted as "not a buyer" in the headline measures, since a lead the labeller could not confirm is not a lead
- **Precision:** of the ads a model flags as buyers, the share that are buyers. The keyword baseline is about 4% to 6%
- **Recall:** of the real buyers, the share a model flags
- **Precision at the top:** of the highest-scored ads, how many are buyers; what a salesperson actually sees
- **Uncertainty:** with 14 test buyers, every figure is given with a 95% interval, and differences inside the intervals are not called wins
- **Ceiling:** buyer or not is a judgement on 500 characters of text. The two September labellers agreed 92% (kappa 0.71); no model is expected to do better than careful humans

## The ladder, cheapest first

| Rung | Approach | Learns from | Daily cost |
|---|---|---|---|
| 0 | **Keyword baseline:** every keyword ad is a lead | nothing | free |
| 1 | **Registry rules:** remove ads from companies the registers mark as sellers (ACRA employment agencies, IT vendors and consultancies, government IT suppliers) and hidden employers | the step 6 evidence | free |
| 2 | **Own text model:** TF-IDF and logistic regression on title and description, plus the registry features | training labels | free |
| 3 | **LLM:** a free-tier model given the labelling guide, returning a structured answer | the guide | free tier |

Evidence for rung 1 from the official training labels: of 43 ads from companies ACRA registers as employment agencies, none is a buyer; of 31 from government IT suppliers, 2 are.

## Rules that keep the comparison fair

1. **Frozen before scoring.** Each model's design, features and thresholds are written into this file before it is scored on the test set, and not changed afterwards. Reason: the test answers were seen when they were handed in, so nothing may be tuned after that point
2. **Tuned only on training data**, with cross-validation; the test set is touched once, for all models together
3. **Every result reported**, including the models that lose
4. **Daily running stays free:** classify each new ad once, cache the answer, fall back to the own model when a free limit is reached (design from October, `DATA_PREPARATION_PLAN.md` section 10)

## Steps

| Step | What | Status |
|---|---|---|
| M1 | Sealed test set; training labels relabelled blind | Done |
| M2 | Rungs 0 and 1: baseline and registry rules, frozen | Done: rung 1 removes 42% of ads, precision 6.4% to 6.5% (training) |
| M3 | Rung 2: own text model, cross-validated on training labels | Done: top 20 half buyers; 11.5% precision and 87% recall at rung 1's flag rate (training) |
| M4 | Rung 3: free-tier LLM | Done: set-up A chosen by the frozen rule, 61% precision, 96% recall, 3.9 neurons an ad (training) |
| M5 | One final comparison on the sealed set; error analysis | Done: AI set-up A 38.5% precision (22% to 57%), 71% recall; keywords 5.6% (test) |
| M6 | The winner in the daily pipeline; a buyer score in the data product | Done: AI verdict and text-model score on every posting, daily, free |

## Frozen designs

*Each model's design is recorded here before it is scored, and not edited afterwards.*

### Rung 0: keyword baseline (frozen 19 Oct 2026, before scoring)

Every ad found by at least one of the 38 system keywords (`fact_job_ad.found_by_keyword`) is flagged as a buyer. No other information is used.

### Rung 1: registry and agency rules (frozen 19 Oct 2026, before scoring)

A keyword-matched ad is flagged as a buyer **unless any** of these holds; each comes from evidence gathered before any scoring, in Data Preparation step 6 and the labelling guide:

1. **The registers mark the company as a seller:** ACRA's industry code gives a role hint of employment agency, IT vendor or consultancy (only for high or medium confidence registry matches), or the company has won a government IT contract in GeBIZ
2. **The employer is hidden:** an anonymous poster or a job platform (step 5 and step 6 seeds)
3. **The company name says staffing**, per the guide's Rule A: it contains recruit, staffing, manpower, talent, headhunt, personnel, executive search or employment agency
4. **The text says it is for a client**, per Rule A: the title or description contains "our client", "my client", "on behalf of" or "partnering with"

No threshold, no weights, nothing learned from labels. Measured on the training labels in M2; on the sealed test set only in M5, alongside every other model.

### Rung 2: own text model (frozen 19 Oct 2026, before scoring)

**Task:** a probability that a keyword-matched ad comes from a buyer; UNSURE labels count as not a buyer.

**Inputs:**
- **Text:** TF-IDF of the title and the description, separately (a word in a title says more than the same word deep in a description); words and two-word phrases; English stop words removed; a term must appear in at least 2 training ads; sublinear term frequency
- **Evidence, as features rather than filters** (the M2 lesson): registry role hint (employment agency, IT vendor, consultancy), government IT supplier, hidden employer, staffing name, "for a client" text, seniority band, and whether the ad names a product (SAP, Salesforce) rather than a category (ERP)

**Model:** logistic regression with balanced class weights (23 buyers in 300 would otherwise be drowned out). One setting is chosen, the regularisation strength C, from 0.1, 0.3, 1, 3 and 10, by an inner cross-validation on average precision, inside each training fold only, so the choice never sees the ads it is scored on (nested cross-validation).

**Scoring on the training labels:** stratified 5-fold cross-validation repeated 10 times with fixed seeds; every ad is scored by models that never saw it. Reported: average precision (area under the precision-recall curve), precision among the top 20 and top 40 ads, and precision and recall at the threshold that flags the same share of ads as rung 1 (58%), for a like-for-like comparison. Then one final model is trained on all 300 for the sealed-set comparison in M5.

**Not done, to avoid overfitting 23 examples:** no feature selection by results, no trying other algorithms against these folds, no threshold chosen to look good on the training set.

### Rung 3: AI model via Cloudflare Workers AI (frozen 19 Oct 2026, before scoring)

**Provider and models:** Cloudflare Workers AI (`AI_PROVIDER_RESEARCH.md`). Four candidate set-ups, two open models each with hidden reasoning ("thinking") on and off:

| Set-up | Model | Thinking | Neurons per ad (measured on one ad, scaled to the full prompt) |
|---|---|---|---|
| A | `@cf/qwen/qwen3-30b-a3b-fp8` | off (`/no_think`) | about 7 |
| B | `@cf/google/gemma-4-26b-a4b-it` | off (`enable_thinking: false`) | about 14 |
| C | `@cf/qwen/qwen3-30b-a3b-fp8` | on | about 31 |
| D | `@cf/google/gemma-4-26b-a4b-it` | on | about 23 |

**Prompt:** the labelling guide condensed for the binary question (decision order; run, not use; Rules A, A2 and B; edge cases; Unsure allowed), followed by the ad's company, title and the same 500-character description the labeller saw. Prompt text in `analysis/llm_prompt.md`, versioned; this is version 1. Output: a JSON object `{"label": "BUYER" | "NOT_BUYER" | "UNSURE", "reason": "..."}`, temperature 0. A reply that is not valid JSON is retried once, then recorded as UNSURE.

**Scoring on the training labels:** each set-up labels the 300 training ads once; every result is cached by ad, set-up and prompt version, so no ad is sent twice. A budget guard stops a run before the day's usage passes 9,500 neurons, so the work spreads over about three days and never costs money. A model's BUYER counts as flagged; UNSURE and NOT_BUYER do not.

**Choosing the set-up, decided now:** the highest F1 for buyers on the training labels (F1 balances precision and recall). If two are within 0.05 F1, the cheaper one wins, because it must run every day inside the free allowance; a set-up that cannot fit about 400 ads a day inside 10,000 neurons is ineligible for daily use even if it scores best, and is reported as such. The chosen set-up and prompt are frozen before the sealed test.

**Not done:** no rewriting the prompt after seeing training errors and re-scoring until it looks good. If the prompt is changed, it becomes version 2, is scored once on the training labels, and both versions are reported.

**Chosen set-up (applied 22 Oct 2026, by the rule above):** **A**, Qwen3 30B with thinking off, prompt version 1. D had the highest F1 (0.792 against A's 0.746), but the gap of 0.047 is within 0.05, so the cheaper set-up wins; D is also ineligible for daily use, since at 26.5 neurons an ad, 400 ads would exceed the 10,000 free neurons. Set-up A and prompt version 1 are now frozen for the sealed test.

### M5: the final comparison (procedure frozen 22 Oct 2026, before the test set was scored)

The sealed 250 test ads are scored once, by every rung, with the designs above unchanged.

- **Rungs 0 and 1:** their yes or no predictions from `rule_predictions`
- **Rung 2:** the final model saved in M3 (trained on all 300 training ads) gives each test ad a probability. Reported as designed: average precision, precision among the top 20 and top 40, and precision and recall when it flags as many test ads as rung 1 does. One supplementary row, added now and labelled as such: rung 2 flagging as many ads as rung 3 does, to compare the two at the same workload. Both counts come from the predictions, not the labels
- **Rung 3:** set-up A with prompt version 1 labels the 250 ads; BUYER counts as flagged
- **Measures:** precision, recall and F1, unweighted with 95% Wilson ranges, plus precision weighted by sampling weight. UNSURE labels count as not a buyer
- **Calling a winner:** with 14 test buyers, one model is said to beat another on precision only if their 95% ranges do not overlap; otherwise it is "ahead, not proven"
- **Error analysis:** every buyer missed and every ad wrongly flagged by rungs 2 and 3 is read and sorted into causes
- **After this:** no model, prompt or threshold is changed on the strength of these results. A later improvement is a new version, and is reported next to these numbers, never instead of them

**Result (22 Oct 2026, scored once):** full tables in `MODEL_COMPARISON.md`, reasoning in `MODELLING_QUESTIONS.md` Q85 to Q89.

| Rung | Flagged | Buyers caught | Precision (95% range) | Recall | F1 | Against keywords |
|---|---|---|---|---|---|---|
| 0: keywords | 250 | 14 of 14 | 5.6% (3% to 9%) | 100% | 0.11 | |
| 1: registry rules | 146 | 12 of 14 | 8.2% (5% to 14%) | 86% | 0.15 | ahead, not proven |
| 2: text model, at rung 1's count | 146 | 13 of 14 | 8.9% (5% to 15%) | 93% | 0.16 | ahead, not proven |
| 2: text model, at rung 3's count (supplementary) | 26 | 6 of 14 | 23.1% (11% to 42%) | 43% | 0.30 | better, proven |
| **3: AI set-up A, prompt v1** | 26 | 10 of 14 | **38.5% (22% to 57%)** | 71% | **0.50** | better, proven |

Rung 3 goes forward to M6, with rung 2 as the fallback when the free allowance runs out. Its training score (61%) was optimistic, as expected; 38.5% is the number to quote.

### M6: the winner in daily use (22 Oct 2026)

`pipeline/predict.py` runs after each collection in GitHub Actions, with the frozen models only:

- **Text model** (`pipeline/models/text_model_v1.joblib`, the M3 file unchanged): scores every new keyword ad. Free, so every posting always has a score
- **AI set-up A, prompt version 1:** labels one ad per new posting, newest first, until 9,000 neurons have been used that day (UTC). Postings it has not reached show PENDING and are still ranked by the text model; no threshold is invented for the text model after the test
- **Append-only, committed files** in `data/predictions/`: no ad is ever scored or paid for twice. The first 550 AI records are the M4 and M5 answers
- **A guard test**, `assert_predictions_reproduce_m5`, fails the run if the daily predictions stop reproducing the sealed-test result (AI: 26 flagged, 10 buyers; text model: 6 buyers in its top 26)
- **Product:** `product_postings` gains `ai_verdict`, `ai_reason` and `text_model_score`; `product_companies` gains `ai_buyer_postings` and `ai_buyer_postings_last_30_days`

Modelling is complete. Next: the findings and the dashboard.
