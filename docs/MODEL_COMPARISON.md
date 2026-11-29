# Model comparison on the sealed test set

Written by `analysis/final_comparison.py` (Modelling step 5). The procedure was frozen in `MODELLING_PLAN.md` before this ran; the test set is used once. Labels: Abdelrahman's, blind.

Sealed test set: 250 ads, 14 buyers, 11 unsure (counted as not a buyer); every rung scored once

| Model | Flagged | Buyers caught | Precision (95% range) | Precision weighted | Recall | F1 | Against keywords |
|---|---|---|---|---|---|---|---|
| Rung 0: keyword baseline | 250 | 14 of 14 | 5.6% (3% to 9%) | 4.4% | 100.0% | 0.11 |  |
| Rung 1: registry and agency rules | 146 | 12 of 14 | 8.2% (5% to 14%) | 5.6% | 85.7% | 0.15 | ahead, not proven |
| Rung 2: own text model, at rung 1's flag count | 146 | 13 of 14 | 8.9% (5% to 15%) | 7.1% | 92.9% | 0.16 | ahead, not proven |
| Rung 2 at rung 3's flag count (supplementary) | 26 | 6 of 14 | 23.1% (11% to 42%) | 19.8% | 42.9% | 0.30 | better, proven |
| Rung 3: AI set-up A, prompt v1 | 26 | 10 of 14 | 38.5% (22% to 57%) | 42.8% | 71.4% | 0.50 | better, proven |

Rung 3 against rung 2 at the same workload: ahead, not proven

Rung 2's ranking:

| Measure | Value |
|---|---|
| Average precision (a random ranking scores 0.056) | 0.263 |
| Buyers among the top 20 | 3 of 20 (15%) |
| Buyers among the top 40 | 7 of 40 (18%) |

*Job data: Jobs by Adzuna.*
