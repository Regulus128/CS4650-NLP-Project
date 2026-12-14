# Evaluation tables

EM/F1 percent; coverage/routing fractions; CI differences percentage points

## 1_data

| split | passages | questions | disambiguated_query_ids | answer_types |
| --- | --- | --- | --- | --- |
| train | 2663 | 37432 | 0 | {"date": 3, "number": 23410, "span": 11797, "spans": 2222} |
| dev | 296 | 4146 | 0 | {"number": 2590, "span": 1295, "spans": 261} |
| test | 188 | 2796 | 1 | {"number": 1788, "span": 897, "spans": 111} |

## 2_main

| system | n | em | f1 | significance_vs_A |
| --- | --- | --- | --- | --- |
| A | 2796 | 57.61802575107296 | 59.185264663805434 | — |
| B | 2796 | 57.33190271816881 | 59.05150214592275 | {"n": 2796, "direction": "second system minus first system", "units": "percentage points", "f1_difference": -0.1337625178826896, "f1_ci95": [-1.3673193848354794, 1.0450912017167377], "bootstrap": {"resamples": 10000, "seed": 42, "unit": "question", "method": "paired percentile"}, "mcnemar": {"a_only_correct": 165, "b_only_correct": 157, "p_value": 0.6965301132098035}} |
| C | 2796 | 57.04577968526466 | 58.62339055793991 | {"n": 2796, "direction": "second system minus first system", "units": "percentage points", "f1_difference": -0.5618741058655222, "f1_ci95": [-1.1974248927038627, 0.05186874105865506], "bootstrap": {"resamples": 10000, "seed": 42, "unit": "question", "method": "paired percentile"}, "mcnemar": {"a_only_correct": 50, "b_only_correct": 34, "p_value": 0.10113634213880449}} |

## 3_routed

routing_rate: 0.11552217453505007

| system | n | em | f1 | significance_vs_A |
| --- | --- | --- | --- | --- |
| A | 323 | 84.52012383900929 | 85.62229102167183 | — |
| B | 323 | 83.90092879256966 | 84.52321981424149 | {"n": 323, "direction": "second system minus first system", "units": "percentage points", "f1_difference": -1.0990712074303406, "f1_ci95": [-4.281733746130031, 2.0960526315789463], "bootstrap": {"resamples": 10000, "seed": 42, "unit": "question", "method": "paired percentile"}, "mcnemar": {"a_only_correct": 16, "b_only_correct": 14, "p_value": 0.8555355519056321}} |
| C | 323 | 79.56656346749226 | 80.75851393188856 | {"n": 323, "direction": "second system minus first system", "units": "percentage points", "f1_difference": -4.863777089783282, "f1_ci95": [-10.18893188854489, 0.4428018575851381], "bootstrap": {"resamples": 10000, "seed": 42, "unit": "question", "method": "paired percentile"}, "mcnemar": {"a_only_correct": 50, "b_only_correct": 34, "p_value": 0.10113634213880449}} |

## 4_categories

manual_status: reconciled worksheets

scope: Agreement compares the two original worksheets on 50 shared questions before reconciliation. Reviewer independence is unverified.

raw_agreement: 0.84

cohen_kappa: 0.8026640355204736

| label_source | system | category | n | em | f1 |
| --- | --- | --- | --- | --- | --- |
| heuristic | A | arithmetic | 305 | 16.721311475409838 | 16.84262295081967 |
| heuristic | A | compare/superlative | 747 | 76.03748326639892 | 77.93842034805891 |
| heuristic | A | count | 640 | 62.34375 | 62.3765625 |
| heuristic | A | lookup | 642 | 57.00934579439252 | 59.6588785046729 |
| heuristic | A | multi-step | 141 | 4.25531914893617 | 4.702127659574468 |
| heuristic | A | ordering | 270 | 73.33333333333333 | 74.11851851851851 |
| heuristic | A | other | 51 | 45.09803921568628 | 63.294117647058826 |
| heuristic | B | arithmetic | 305 | 15.081967213114755 | 15.40655737704918 |
| heuristic | B | compare/superlative | 747 | 77.37617135207496 | 79.095046854083 |
| heuristic | B | count | 640 | 61.5625 | 61.58125 |
| heuristic | B | lookup | 642 | 56.85358255451713 | 59.700934579439256 |
| heuristic | B | multi-step | 141 | 3.5460992907801416 | 3.801418439716312 |
| heuristic | B | ordering | 270 | 73.33333333333333 | 74.61851851851851 |
| heuristic | B | other | 51 | 33.333333333333336 | 56.90196078431372 |
| heuristic | C | arithmetic | 305 | 16.721311475409838 | 16.84262295081967 |
| heuristic | C | compare/superlative | 747 | 74.43105756358769 | 76.21419009370817 |
| heuristic | C | count | 640 | 62.8125 | 62.8453125 |
| heuristic | C | lookup | 642 | 57.00934579439252 | 59.6588785046729 |
| heuristic | C | multi-step | 141 | 4.25531914893617 | 4.702127659574468 |
| heuristic | C | ordering | 270 | 70.74074074074075 | 71.95925925925926 |
| heuristic | C | other | 51 | 45.09803921568628 | 63.294117647058826 |
| worksheet | A | arithmetic | 22 | 4.545454545454546 | 5.045454545454546 |
| worksheet | A | compare/superlative | 37 | 81.08108108108108 | 81.08108108108108 |
| worksheet | A | count | 34 | 76.47058823529412 | 76.47058823529412 |
| worksheet | A | lookup | 32 | 56.25 | 63.59375000000001 |
| worksheet | A | multi-step | 8 | 25.0 | 25.0 |
| worksheet | A | ordering | 15 | 86.66666666666667 | 91.13333333333334 |
| worksheet | A | other | 2 | 0.0 | 0.0 |
| worksheet | B | arithmetic | 22 | 9.090909090909092 | 9.681818181818182 |
| worksheet | B | compare/superlative | 37 | 72.97297297297297 | 72.97297297297297 |
| worksheet | B | count | 34 | 64.70588235294117 | 64.70588235294117 |
| worksheet | B | lookup | 32 | 59.375 | 68.8125 |
| worksheet | B | multi-step | 8 | 25.0 | 25.0 |
| worksheet | B | ordering | 15 | 86.66666666666667 | 91.13333333333334 |
| worksheet | B | other | 2 | 100.0 | 100.0 |
| worksheet | C | arithmetic | 22 | 4.545454545454546 | 5.045454545454546 |
| worksheet | C | compare/superlative | 37 | 81.08108108108108 | 81.08108108108108 |
| worksheet | C | count | 34 | 79.41176470588235 | 79.41176470588235 |
| worksheet | C | lookup | 32 | 56.25 | 63.59375000000001 |
| worksheet | C | multi-step | 8 | 25.0 | 25.0 |
| worksheet | C | ordering | 15 | 86.66666666666667 | 91.13333333333334 |
| worksheet | C | other | 2 | 0.0 | 0.0 |

## 5_templates

status: complete

scope: matched includes executor abstentions; routed includes only C answers; coverage denominator is all gold questions

| template_id | subset | system | matched_n | routed_n | routing_rate_within_template | coverage | n | em | f1 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| T1 | matched | A | 173 | 155 | 0.8959537572254336 | 0.06187410586552217 | 173 | 91.32947976878613 | 91.76300578034682 |
| T1 | matched | B | 173 | 155 | 0.8959537572254336 | 0.06187410586552217 | 173 | 91.90751445086705 | 92.29479768786126 |
| T1 | matched | C | 173 | 155 | 0.8959537572254336 | 0.06187410586552217 | 173 | 86.1271676300578 | 86.51445086705202 |
| T1 | routed | A | 173 | 155 | 0.8959537572254336 | 0.05543633762517883 | 155 | 90.3225806451613 | 90.80645161290323 |
| T1 | routed | B | 173 | 155 | 0.8959537572254336 | 0.05543633762517883 | 155 | 90.96774193548387 | 91.39999999999999 |
| T1 | routed | C | 173 | 155 | 0.8959537572254336 | 0.05543633762517883 | 155 | 84.51612903225806 | 84.94838709677418 |
| T2 | matched | A | 36 | 32 | 0.8888888888888888 | 0.012875536480686695 | 36 | 86.11111111111111 | 92.05555555555556 |
| T2 | matched | B | 36 | 32 | 0.8888888888888888 | 0.012875536480686695 | 36 | 88.88888888888889 | 90.75 |
| T2 | matched | C | 36 | 32 | 0.8888888888888888 | 0.012875536480686695 | 36 | 77.77777777777777 | 81.5 |
| T2 | routed | A | 36 | 32 | 0.8888888888888888 | 0.011444921316165951 | 32 | 84.375 | 91.0625 |
| T2 | routed | B | 36 | 32 | 0.8888888888888888 | 0.011444921316165951 | 32 | 87.5 | 89.59375 |
| T2 | routed | C | 36 | 32 | 0.8888888888888888 | 0.011444921316165951 | 32 | 75.0 | 79.1875 |
| T3 | matched | A | 43 | 37 | 0.8604651162790697 | 0.015379113018597998 | 43 | 88.37209302325581 | 89.93023255813954 |
| T3 | matched | B | 43 | 37 | 0.8604651162790697 | 0.015379113018597998 | 43 | 86.04651162790698 | 87.6046511627907 |
| T3 | matched | C | 43 | 37 | 0.8604651162790697 | 0.015379113018597998 | 43 | 72.09302325581395 | 76.37209302325583 |
| T3 | routed | A | 43 | 37 | 0.8604651162790697 | 0.013233190271816882 | 37 | 86.48648648648648 | 88.29729729729729 |
| T3 | routed | B | 43 | 37 | 0.8604651162790697 | 0.013233190271816882 | 37 | 83.78378378378379 | 85.5945945945946 |
| T3 | routed | C | 43 | 37 | 0.8604651162790697 | 0.013233190271816882 | 37 | 67.56756756756756 | 72.54054054054055 |
| T4 | matched | A | 189 | 90 | 0.47619047619047616 | 0.06759656652360516 | 189 | 72.48677248677248 | 72.48677248677248 |
| T4 | matched | B | 189 | 90 | 0.47619047619047616 | 0.06759656652360516 | 189 | 69.31216931216932 | 69.31216931216932 |
| T4 | matched | C | 189 | 90 | 0.47619047619047616 | 0.06759656652360516 | 189 | 74.60317460317461 | 74.60317460317461 |
| T4 | routed | A | 189 | 90 | 0.47619047619047616 | 0.032188841201716736 | 90 | 77.77777777777777 | 77.77777777777777 |
| T4 | routed | B | 189 | 90 | 0.47619047619047616 | 0.032188841201716736 | 90 | 74.44444444444444 | 74.44444444444444 |
| T4 | routed | C | 189 | 90 | 0.47619047619047616 | 0.032188841201716736 | 90 | 82.22222222222223 | 82.22222222222223 |
| T5 | matched | A | 6 | 0 | 0.0 | 0.002145922746781116 | 6 | 66.66666666666667 | 66.66666666666667 |
| T5 | matched | B | 6 | 0 | 0.0 | 0.002145922746781116 | 6 | 50.0 | 50.0 |
| T5 | matched | C | 6 | 0 | 0.0 | 0.002145922746781116 | 6 | 66.66666666666667 | 66.66666666666667 |
| T5 | routed | A | 6 | 0 | 0.0 | 0.0 | 0 | — | — |
| T5 | routed | B | 6 | 0 | 0.0 | 0.0 | 0 | — | — |
| T5 | routed | C | 6 | 0 | 0.0 | 0.0 | 0 | — | — |
| T7 | matched | A | 14 | 9 | 0.6428571428571429 | 0.005007153075822604 | 14 | 57.142857142857146 | 57.142857142857146 |
| T7 | matched | B | 14 | 9 | 0.6428571428571429 | 0.005007153075822604 | 14 | 50.0 | 50.0 |
| T7 | matched | C | 14 | 9 | 0.6428571428571429 | 0.005007153075822604 | 14 | 50.0 | 50.0 |
| T7 | routed | A | 14 | 9 | 0.6428571428571429 | 0.003218884120171674 | 9 | 44.44444444444444 | 44.44444444444444 |
| T7 | routed | B | 14 | 9 | 0.6428571428571429 | 0.003218884120171674 | 9 | 44.44444444444444 | 44.44444444444444 |
| T7 | routed | C | 14 | 9 | 0.6428571428571429 | 0.003218884120171674 | 9 | 33.333333333333336 | 33.333333333333336 |

## 6_extraction

| split | matched | predicted | gold | precision | recall | f1 | scale | field_accuracy |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| dev | 70 | 70 | 72 | 1.0 | 0.9722222222222222 | 0.9859154929577465 | fraction | {"event_type": 1.0, "yards": 1.0, "scorer": 1.0, "passer": 1.0, "quarter": 1.0, "order": 0.9714285714285714, "sent_idx": 1.0} |
| test | 111 | 114 | 167 | 0.9736842105263158 | 0.6646706586826348 | 0.7900355871886121 | fraction | {"event_type": 1.0, "yards": 1.0, "scorer": 1.0, "passer": 1.0, "quarter": 0.972972972972973, "order": 0.7747747747747747, "sent_idx": 0.9369369369369369} |

## 7_oracles

C_oracle_status: provided

router_oracle_note: Independent per-question maxima for EM/F1; an upper bound, not a deployable router.

| system | n | em | f1 |
| --- | --- | --- | --- |
| Router-oracle | 2796 | 58.8340486409156 | 60.34263233190272 |
| C (oracle passages) | 317 | 56.15141955835962 | 57.66876971608833 |
| C-oracle | 317 | 58.04416403785489 | 59.5615141955836 |

## 8_errors

scope: AI review of 30 sampled routed C exact-match errors, one primary label per ID

| label | count |
| --- | --- |
| missing record | 26 |
| name mismatch | 2 |
| spurious record | 1 |
| wrong field value | 1 |

## 9_hypothesis_subsets

scope: Primary answer types. Spans include single and multiple spans. Routing is defined by C.

| subset | system | n | em | f1 | em_difference_vs_A | f1_difference_vs_A |
| --- | --- | --- | --- | --- | --- | --- |
| H2 numeric | A | 1788 | 49.608501118568235 | 49.724272930648766 | 0.0 | 0.0 |
| H2 numeric | B | 1788 | 49.10514541387025 | 49.238255033557046 | -0.503355704697988 | -0.4860178970917204 |
| H2 numeric | C | 1788 | 49.49664429530201 | 49.6079418344519 | -0.1118568232662227 | -0.11633109619686621 |
| H2 routed numeric | A | 243 | 83.95061728395062 | 83.98353909465021 | 0.0 | 0.0 |
| H2 routed numeric | B | 243 | 83.1275720164609 | 83.1275720164609 | -0.823045267489718 | -0.855967078189309 |
| H2 routed numeric | C | 243 | 83.1275720164609 | 83.1275720164609 | -0.823045267489718 | -0.855967078189309 |
| H4 heuristic lookup spans | A | 281 | 68.68327402135232 | 74.45195729537366 | 0.0 | 0.0 |
| H4 heuristic lookup spans | B | 281 | 69.3950177935943 | 75.29537366548043 | 0.7117437722419879 | 0.8434163701067661 |
| H4 heuristic lookup spans | C | 281 | 68.68327402135232 | 74.45195729537366 | 0.0 | 0.0 |
| H4 reviewed lookup spans | A | 21 | 42.857142857142854 | 54.04761904761905 | 0.0 | 0.0 |
| H4 reviewed lookup spans | B | 21 | 52.38095238095238 | 66.76190476190476 | 9.523809523809526 | 12.714285714285708 |
| H4 reviewed lookup spans | C | 21 | 42.857142857142854 | 54.04761904761905 | 0.0 | 0.0 |
