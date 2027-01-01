# Toyota Smarthome proposal · approval pending

Only RGB filenames and container metadata were read. No Toyota pose extraction, training or evaluation. Use the official cross-subject test participants 02, 10, 11, 14, 16, 18 and 20. All 31 classes at each of 480 and 640 require fresh YOLO poses. The source is the RGB directory, including 79 test videos absent from the prior skeleton metadata. Repeated views count as camera-hours and correlated clips, not independent episodes. Historic activity work has inspected this split. Freeze all alert policies before testing.

| activity | 1 | 2 | 3 | 4 | 5 | 6 | 7 | clips | hours | short |
|---|---|---|---|---|---|---|---|---|---|---|
| Cook.Cleandishes | 0 | 0 | 73 | 0 | 0 | 34 | 26 | 133 | 0.873 | 0 |
| Cook.Cleanup | 0 | 0 | 56 | 0 | 0 | 40 | 11 | 107 | 0.674 | 3 |
| Cook.Cut | 0 | 0 | 12 | 0 | 0 | 22 | 34 | 68 | 0.585 | 2 |
| Cook.Stir | 0 | 0 | 72 | 0 | 0 | 61 | 66 | 199 | 0.446 | 6 |
| Cook.Usestove | 0 | 0 | 6 | 0 | 0 | 10 | 2 | 18 | 0.04 | 1 |
| Cutbread | 13 | 7 | 0 | 0 | 0 | 0 | 0 | 20 | 0.104 | 0 |
| Drink.Frombottle | 12 | 26 | 10 | 33 | 41 | 9 | 1 | 132 | 0.202 | 1 |
| Drink.Fromcan | 24 | 11 | 3 | 38 | 38 | 4 | 1 | 119 | 0.17 | 1 |
| Drink.Fromcup | 120 | 94 | 71 | 168 | 203 | 67 | 24 | 747 | 1.17 | 3 |
| Drink.Fromglass | 0 | 0 | 0 | 0 | 6 | 0 | 0 | 6 | 0.005 | 1 |
| Eat.Attable | 137 | 116 | 0 | 0 | 0 | 0 | 0 | 253 | 0.361 | 49 |
| Eat.Snack | 1 | 2 | 15 | 13 | 5 | 12 | 4 | 52 | 0.065 | 14 |
| Enter | 2 | 0 | 25 | 44 | 20 | 13 | 29 | 133 | 0.191 | 9 |
| Getup | 66 | 29 | 0 | 113 | 109 | 0 | 0 | 317 | 0.198 | 195 |
| Laydown | 0 | 0 | 0 | 34 | 31 | 0 | 0 | 65 | 0.085 | 3 |
| Leave | 2 | 0 | 18 | 40 | 16 | 12 | 19 | 107 | 0.147 | 11 |
| Makecoffee.Pourgrains | 0 | 0 | 10 | 0 | 0 | 11 | 0 | 21 | 0.032 | 1 |
| Makecoffee.Pourwater | 0 | 0 | 12 | 0 | 0 | 13 | 2 | 27 | 0.055 | 0 |
| Maketea.Boilwater | 0 | 0 | 10 | 0 | 0 | 6 | 0 | 16 | 0.091 | 0 |
| Maketea.Insertteabag | 0 | 0 | 12 | 0 | 0 | 6 | 2 | 20 | 0.052 | 1 |
| Pour.Frombottle | 24 | 10 | 2 | 29 | 27 | 12 | 0 | 104 | 0.129 | 3 |
| Pour.Fromcan | 3 | 4 | 0 | 12 | 4 | 0 | 0 | 23 | 0.026 | 0 |
| Pour.Fromkettle | 0 | 0 | 12 | 0 | 0 | 15 | 1 | 28 | 0.042 | 0 |
| Readbook | 35 | 76 | 0 | 112 | 107 | 0 | 4 | 334 | 5.897 | 1 |
| Sitdown | 90 | 46 | 0 | 154 | 149 | 0 | 0 | 439 | 0.271 | 230 |
| Takepills | 19 | 14 | 14 | 34 | 44 | 10 | 3 | 138 | 0.351 | 2 |
| Uselaptop | 40 | 21 | 0 | 56 | 61 | 0 | 0 | 178 | 1.999 | 0 |
| Usetablet | 3 | 0 | 0 | 7 | 5 | 0 | 0 | 15 | 0.306 | 0 |
| Usetelephone | 19 | 12 | 8 | 42 | 48 | 11 | 7 | 147 | 0.99 | 0 |
| Walk | 14 | 129 | 146 | 185 | 369 | 183 | 211 | 1237 | 1.52 | 178 |
| WatchTV | 0 | 0 | 0 | 32 | 198 | 0 | 0 | 230 | 2.385 | 5 |
| Total | 624 | 597 | 587 | 1146 | 1481 | 551 | 447 | 5433 | 19.461 | 720 |

Short means ≤2 seconds. Total test duration is 19.461 camera-hours, with at most 16.489 hours after the initial window per clip before pose losses. Reset state at clip boundaries. Do not call unscorable clips successful negatives. Report raw hours, eligible hours, actual scored hours, unreachable confirmations and missing poses separately. Do not concatenate unrelated clips.

## Options and cost

| scope | size | clips | seconds | hours | short | samples | estimate_hours | budget_hours |
|---|---|---|---|---|---|---|---|---|
| all test | 480 | 5433 | 70060.5 | 19.461 | 720 | 562627 | 10.312 | 13.405 |
| all test | 640 | 5433 | 70060.5 | 19.461 | 720 | 562627 | 14.677 | 19.081 |
| six test | 480 | 2298 | 8683.4 | 2.412 | 626 | 70385 | 1.29 | 1.677 |
| six test | 640 | 2298 | 8683.4 | 2.412 | 626 | 70385 | 1.836 | 2.387 |
| six development | 480 | 4762 | 20658.0 | 5.738 | 1059 | 167171 | 3.064 | 3.983 |
| six development | 640 | 4762 | 20658.0 | 5.738 | 1059 | 167171 | 4.361 | 5.669 |

The six-class option includes every test clip of Sitdown, Getup, Laydown, Walk, Enter and Leave. It prioritizes posture transitions but misses long sedentary activity. Full testing would be more informative about background false alerts. Wall time is projected from this PC's measured mean per-frame latency at 8 sampled frames/s, with a 30% planning allowance in budget_hours. Toyota decoding costs, I/O and system load can differ. Each resolution needs its own run.

1. Freeze a size and policy from the development grid first. Fit a development-only fall reference. Include the separate fallen-state forest if required. No Toyota test data for selection.
2. Separately train an otherwise identical augmented arm using only Toyota 03, 04, 06, 07, 09, 12, 13, 15, 17, 19, 25. Start with the six classes. Keep camera views together by participant, preserve the fall positives and balance negative mass across sources and subjects. No Toyota subject overlap. Check fall sensitivity with outer development folds before either arm sees the Toyota test set.
3. After approval, evaluate the frozen arms on the same test clips once. Every alert is false. Report by class and camera, alert counts, affected clips, alerts per clip, alerts per camera-hour and per monitored hour. Use exact 95% Clopper–Pearson intervals on affected fractions and exact 95% Poisson count intervals divided by exposure for rates. Supplement with participant-cluster intervals because cameras overlap, and flag tiny classes. A subset run spends those test examples. Do not tune on them before extending coverage.
