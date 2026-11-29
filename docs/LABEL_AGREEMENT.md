# Label Agreement on the Holdout Set

Generated 2026-10-07. Two labellers, 50 ads, labelled independently against `labelling/labelling_guide.md`. Regenerate with `python analysis/holdout_agreement.py`.

## Headline

| Measure | Value |
|---|---|
| Ads labelled by both | 50 |
| Raw agreement | **62%** |
| Agreement expected by chance | 18% |
| **Cohen's kappa** | **0.53** |
| Agreement where both committed to a label | **30/35 = 86%** |

Kappa scale, by the usual convention: 0.2 to 0.4 fair, 0.4 to 0.6 moderate, 0.6 to 0.8 substantial, above 0.8 almost perfect.

## Where the disagreement actually sits

Of 19 disagreements, **14 are cases where one labeller chose UNCLEAR and the other committed**. Only 5 are genuine conflicts of category.

| Label | Human | Assistant |
|---|---|---|
| BUYER | 6 | 10 |
| VENDOR | 11 | 13 |
| AGENCY | 8 | 9 |
| NOT_SIGNAL | 10 | 17 |
| UNCLEAR | 15 | 1 |

**The human marked 15 of 50 ads (30%) as unreadable; the assistant marked 1.** Since both worked from the same title, company and truncated description, this measures how much of the data cannot be judged confidently by a careful reader, and therefore bounds what any classifier can achieve on this input.

## Genuine category conflicts

| Row | Company | Human | Assistant |
|---|---|---|---|
| 266 | F5 Networks, Inc. | VENDOR | NOT_SIGNAL |
| 272 | MICRON SEMICONDUCTOR ASIA OPERATIO | NOT_SIGNAL | BUYER |
| 276 | Cisco | NOT_SIGNAL | VENDOR |
| 279 | Cyberark Software  Pte. Ltd. | VENDOR | NOT_SIGNAL |
| 284 | Corpay | NOT_SIGNAL | VENDOR |

## Abstentions

| Row | Company | Human | Assistant |
|---|---|---|---|
| 252 | Dyson Institute | UNCLEAR | NOT_SIGNAL |
| 256 | USER EXPERIENCE RESEARCHERS PTE. L | UNCLEAR | VENDOR |
| 257 | OCBC | UNCLEAR | BUYER |
| 258 | Hitachi Automotive Systems America | UNCLEAR | NOT_SIGNAL |
| 264 | Horizon3 | UNCLEAR | NOT_SIGNAL |
| 265 | J&J Family of Companies | UNCLEAR | NOT_SIGNAL |
| 269 | Aryan-Solutions-Pte.-Ltd. | UNCLEAR | VENDOR |
| 270 | Micron Technology, Inc. | UNCLEAR | NOT_SIGNAL |
| 274 | Fuku | UNCLEAR | AGENCY |
| 278 | Dyson GmbH | UNCLEAR | BUYER |
| 286 | Evo Commerce | UNCLEAR | NOT_SIGNAL |
| 291 | SPH Media | UNCLEAR | NOT_SIGNAL |
| 295 | Danaher Corporation | UNCLEAR | NOT_SIGNAL |
| 296 | OCBC Group | UNCLEAR | BUYER |

## The decision that actually matters

The product only has to answer one question: is this a buyer, or not? Vendor, agency and not-signal are all simply 'not a buyer'. Measured that way:

| Measure | Value |
|---|---|
| Agreement on buyer vs not-buyer | **92%** (46 of 50) |
| Cohen's kappa, binary | **0.71** |
| Ads the human called BUYER | 6 |
| Ads the assistant called BUYER | 10 |

So the vendor-versus-not-signal disagreements, which make up most of the conflicts, do not affect the headline measurement at all: both are non-buyers either way.

## The usable test set

**30 ads** where both labellers independently chose the same label, and neither abstained. This is the clean set for evaluating a classifier, since no single judgement decides it.

| Label | Count |
|---|---|
| BUYER | 6 |
| VENDOR | 9 |
| AGENCY | 8 |
| NOT_SIGNAL | 7 |