# Activity baseline review

The primary comparison uses five subject-grouped folds across 10,409 eligible development clips. No new official test predictions were made. Historical test results (62.66% accuracy, 0.3870 macro-F1, 41.72% mean recall) are vulnerable to optimism from repeated evaluation. They are unsuitable for estimating a change from this different protocol.

Crossfit_weights is the primary descriptive result. The blend applied to a fold excluded that fold from weight selection, while the base models used to select those weights can have seen its subjects in their training folds. Fully nested model selection would require additional fits. The refit_all row uses weights chosen on the entire out-of-fold table and is optimistic. All weights maximize pooled macro-F1. No deployment weights were changed. See protocol.md for training choices and limitations.

| model | fold | clips | accuracy | macro_f1 | mean_recall |
|---|---|---|---|---|---|
| V4 | pooled | 10409 | 0.573 | 0.307 | 0.330 |
| V12 | pooled | 10409 | 0.602 | 0.390 | 0.407 |
| V14 | pooled | 10409 | 0.607 | 0.379 | 0.392 |
| refit_all | pooled | 10409 | 0.632 | 0.400 | 0.414 |
| crossfit_weights | pooled | 10409 | 0.628 | 0.396 | 0.407 |

## Fold spread

| model | fold | clips | accuracy | macro_f1 | mean_recall |
|---|---|---|---|---|---|
| crossfit_weights | 0 | 2087 | 0.586 | 0.332 | 0.386 |
| crossfit_weights | 1 | 1933 | 0.674 | 0.386 | 0.399 |
| crossfit_weights | 2 | 1858 | 0.581 | 0.371 | 0.419 |
| crossfit_weights | 3 | 2630 | 0.630 | 0.402 | 0.404 |
| crossfit_weights | 4 | 1901 | 0.671 | 0.451 | 0.455 |

| statistic | accuracy | macro_f1 | mean_recall |
|---|---|---|---|
| mean | 0.628 | 0.388 | 0.413 |
| std | 0.045 | 0.043 | 0.026 |
| min | 0.581 | 0.332 | 0.386 |
| max | 0.674 | 0.451 | 0.455 |

Mean per-class accuracy is macro recall. Fold metrics use a fixed 31-class denominator, counting absent classes as zero. Fold standard deviation is sample SD, with only five groups. Pooled metrics give one vote per eligible source clip. No augmentation creates additional evaluation units.

## Weights from development predictions

| scope | V4 | V12 | V14 | macro_f1 |
|---|---|---|---|---|
| all | 0.300 | 0.400 | 0.300 | 0.400 |
| exclude_0 | 0.300 | 0.400 | 0.300 | 0.413 |
| exclude_1 | 0.200 | 0.400 | 0.400 | 0.398 |
| exclude_2 | 0.300 | 0.350 | 0.350 | 0.404 |
| exclude_3 | 0.200 | 0.400 | 0.400 | 0.400 |
| exclude_4 | 0.250 | 0.450 | 0.300 | 0.390 |

The macro-F1 in the search table is measured on the selection rows. Only pooled and fold metrics above describe applied predictions.

## Camera views

| camera | clips | subjects | accuracy |
|---|---|---|---|
| 1 | 1248 | 10 | 0.598 |
| 2 | 1304 | 9 | 0.673 |
| 3 | 1116 | 10 | 0.597 |
| 4 | 2060 | 11 | 0.649 |
| 5 | 2656 | 11 | 0.617 |
| 6 | 1431 | 11 | 0.578 |
| 7 | 594 | 10 | 0.746 |

View differences can reflect class and subject mix. The subgroup comparisons below are descriptive.

## Class results

RELIABLE requires precision and recall at least 0.70, F1 at least 0.75, at least 50 clips and at least four subjects. UNCERTAIN covers other measured classes with at least 25 clips and four subjects. DATA-LIMITED takes precedence below either support threshold. UNTESTED means no eligible observations. These labels describe this development evaluation only. They confer no fall-alert authority.

| activity | clips | subjects | precision | recall | f1 | status |
|---|---|---|---|---|---|---|
| Drink.Fromglass | 59 | 5 | 0.000 | 0.000 | 0.000 | UNCERTAIN |
| Pour.Fromcan | 36 | 7 | 0.000 | 0.000 | 0.000 | UNCERTAIN |
| Usetablet | 34 | 4 | 0.000 | 0.000 | 0.000 | UNCERTAIN |
| Drink.Fromcan | 206 | 9 | 0.080 | 0.034 | 0.048 | UNCERTAIN |
| Makecoffee.Pourgrains | 42 | 11 | 0.083 | 0.048 | 0.061 | UNCERTAIN |
| Maketea.Insertteabag | 32 | 10 | 0.100 | 0.094 | 0.097 | UNCERTAIN |
| Eat.Snack | 159 | 11 | 0.210 | 0.107 | 0.142 | UNCERTAIN |
| Takepills | 205 | 11 | 0.286 | 0.166 | 0.210 | UNCERTAIN |
| Cutbread | 25 | 9 | 0.188 | 0.240 | 0.211 | UNCERTAIN |
| Pour.Fromkettle | 68 | 11 | 0.173 | 0.324 | 0.226 | UNCERTAIN |
| Cook.Usestove | 78 | 4 | 0.444 | 0.154 | 0.229 | UNCERTAIN |
| Maketea.Boilwater | 46 | 11 | 0.255 | 0.283 | 0.268 | UNCERTAIN |
| Uselaptop | 217 | 11 | 0.341 | 0.263 | 0.297 | UNCERTAIN |
| Cook.Cut | 94 | 9 | 0.284 | 0.351 | 0.314 | UNCERTAIN |
| Drink.Frombottle | 205 | 9 | 0.300 | 0.332 | 0.315 | UNCERTAIN |
| Pour.Frombottle | 172 | 11 | 0.404 | 0.331 | 0.364 | UNCERTAIN |
| Readbook | 604 | 11 | 0.370 | 0.363 | 0.366 | UNCERTAIN |
| WatchTV | 475 | 11 | 0.365 | 0.396 | 0.380 | UNCERTAIN |
| Usetelephone | 302 | 11 | 0.430 | 0.424 | 0.427 | UNCERTAIN |
| Eat.Attable | 364 | 10 | 0.457 | 0.519 | 0.486 | UNCERTAIN |
| Cook.Cleanup | 254 | 11 | 0.494 | 0.488 | 0.491 | UNCERTAIN |
| Makecoffee.Pourwater | 46 | 11 | 0.518 | 0.630 | 0.569 | UNCERTAIN |
| Cook.Stir | 345 | 10 | 0.601 | 0.559 | 0.580 | UNCERTAIN |
| Drink.Fromcup | 1396 | 11 | 0.601 | 0.599 | 0.600 | UNCERTAIN |
| Cook.Cleandishes | 245 | 10 | 0.570 | 0.714 | 0.634 | UNCERTAIN |
| Enter | 303 | 11 | 0.714 | 0.792 | 0.751 | RELIABLE |
| Leave | 284 | 11 | 0.756 | 0.831 | 0.792 | RELIABLE |
| Laydown | 111 | 10 | 0.765 | 0.910 | 0.831 | RELIABLE |
| Getup | 514 | 11 | 0.817 | 0.887 | 0.851 | RELIABLE |
| Sitdown | 673 | 11 | 0.805 | 0.914 | 0.856 | RELIABLE |
| Walk | 2815 | 11 | 0.858 | 0.880 | 0.869 | RELIABLE |

## Error review

The leading confusions below are counts. CONTEXT indicates that scene, furniture, activity phase or location could help. HAND/OBJECT indicates missing hand details or object identity. DATA indicates inadequate class support. These are hypotheses. Errors with opposite movements can also arise from timing or occlusion. The skeleton-only V4 pair score compares just the two class probabilities, averaging the correct ordering rate in each direction. Below 0.65 is a flag for poor pose separation in this model. It cannot establish intrinsic inseparability. V12 and V14 already include some object information.

For each weak class, the comparisons show the maximum and minimum recall among groups with at least ten clips. Length is measured from MP4 headers. Motion is mean resampled 3D joint path length per source second. Instability is median coefficient of variation of eight limb lengths within a clip. These three comparisons split at each class median. Low quality means fewer than 80% usable frames. Speed and jitter can affect one another, and subject or view may confound each association. Missing comparisons mean inadequate support. See strata.csv, pair_evidence.csv and confusion.csv for details.

### Drink.Fromglass
59 clips across 5 subjects. F1 0.000. Leading errors include Drink.Fromcup 36 (HAND/OBJECT). Pour.Fromkettle 8 (HAND/OBJECT). Makecoffee.Pourwater 4 (HAND/OBJECT).
Against Drink.Fromcup, pose-only pair accuracy was 49.7% and ensemble pair accuracy was 49.0%. The skeleton model separated this pair poorly.
Limited support makes the estimate sensitive to individual recordings or subjects.
Camera groups ranged from 0.0% (2, n=10) to 0.0% (6, n=11).
Length groups ranged from 0.0% (higher, n=29) to 0.0% (lower, n=30).
Quality comparison has insufficient support.
Motion groups ranged from 0.0% (higher, n=29) to 0.0% (lower, n=30).
Instability groups ranged from 0.0% (higher, n=29) to 0.0% (lower, n=30).

### Pour.Fromcan
36 clips across 7 subjects. F1 0.000. Leading errors include Eat.Attable 9 (CONTEXT). Pour.Frombottle 8 (HAND/OBJECT). Drink.Fromcup 4 (HAND/OBJECT).
Against Eat.Attable, pose-only pair accuracy was 79.0% and ensemble pair accuracy was 69.6%. The two-way result alone does not support claiming the classes are inseparable.
Limited support makes the estimate sensitive to individual recordings or subjects.
Camera groups ranged from 0.0% (1, n=12) to 0.0% (2, n=10).
Length groups ranged from 0.0% (higher, n=18) to 0.0% (lower, n=18).
Quality comparison has insufficient support.
Motion groups ranged from 0.0% (higher, n=18) to 0.0% (lower, n=18).
Instability groups ranged from 0.0% (higher, n=18) to 0.0% (lower, n=18).

### Usetablet
34 clips across 4 subjects. F1 0.000. Leading errors include Readbook 10 (CONTEXT). Sitdown 6 (CONTEXT). Eat.Attable 4 (CONTEXT).
Against Readbook, pose-only pair accuracy was 49.8% and ensemble pair accuracy was 49.9%. The skeleton model separated this pair poorly.
Limited support makes the estimate sensitive to individual recordings or subjects.
Camera groups ranged from 0.0% (1, n=10) to 0.0% (5, n=10).
Length groups ranged from 0.0% (higher, n=17) to 0.0% (lower, n=17).
Quality comparison has insufficient support.
Motion groups ranged from 0.0% (higher, n=17) to 0.0% (lower, n=17).
Instability groups ranged from 0.0% (higher, n=17) to 0.0% (lower, n=17).

### Drink.Fromcan
206 clips across 9 subjects. F1 0.048. Leading errors include Drink.Fromcup 119 (HAND/OBJECT). Drink.Frombottle 31 (HAND/OBJECT). WatchTV 11 (CONTEXT).
Against Drink.Fromcup, pose-only pair accuracy was 50.6% and ensemble pair accuracy was 50.8%. The skeleton model separated this pair poorly.
Camera groups ranged from 0.0% (1, n=25) to 9.7% (2, n=31).
Length groups ranged from 1.9% (lower, n=103) to 4.9% (higher, n=103).
Quality comparison has insufficient support.
Motion groups ranged from 1.9% (lower, n=103) to 4.9% (higher, n=103).
Instability groups ranged from 2.9% (lower, n=103) to 3.9% (higher, n=103).

### Makecoffee.Pourgrains
42 clips across 11 subjects. F1 0.061. Leading errors include Pour.Fromkettle 10 (HAND/OBJECT). Cook.Stir 9 (HAND/OBJECT). Makecoffee.Pourwater 4 (HAND/OBJECT).
Against Pour.Fromkettle, pose-only pair accuracy was 48.9% and ensemble pair accuracy was 59.4%. The skeleton model separated this pair poorly.
Limited support makes the estimate sensitive to individual recordings or subjects.
Camera groups ranged from 0.0% (6, n=22) to 10.0% (3, n=20).
Length groups ranged from 0.0% (lower, n=21) to 9.5% (higher, n=21).
Quality comparison has insufficient support.
Motion groups ranged from 0.0% (higher, n=21) to 9.5% (lower, n=21).
Instability groups ranged from 0.0% (higher, n=21) to 9.5% (lower, n=21).

### Maketea.Insertteabag
32 clips across 10 subjects. F1 0.097. Leading errors include Cook.Stir 9 (HAND/OBJECT). Pour.Fromkettle 6 (HAND/OBJECT). Drink.Fromcup 3 (HAND/OBJECT).
Against Cook.Stir, pose-only pair accuracy was 45.6% and ensemble pair accuracy was 57.8%. The skeleton model separated this pair poorly.
Limited support makes the estimate sensitive to individual recordings or subjects.
Camera groups ranged from 0.0% (3, n=14) to 17.6% (6, n=17).
Length groups ranged from 6.7% (higher, n=15) to 11.8% (lower, n=17).
Quality comparison has insufficient support.
Motion groups ranged from 0.0% (lower, n=16) to 18.8% (higher, n=16).
Instability groups ranged from 6.2% (lower, n=16) to 12.5% (higher, n=16).

### Eat.Snack
159 clips across 11 subjects. F1 0.142. Leading errors include Drink.Fromcup 52 (CONTEXT). Eat.Attable 14 (CONTEXT). Walk 10 (CONTEXT).
Against Drink.Fromcup, pose-only pair accuracy was 53.3% and ensemble pair accuracy was 60.2%. The skeleton model separated this pair poorly.
Camera groups ranged from 0.0% (1, n=10) to 26.7% (6, n=45).
Length groups ranged from 5.1% (higher, n=79) to 16.2% (lower, n=80).
Quality comparison has insufficient support.
Motion groups ranged from 10.1% (higher, n=79) to 11.2% (lower, n=80).
Instability groups ranged from 10.0% (lower, n=80) to 11.4% (higher, n=79).

### Takepills
205 clips across 11 subjects. F1 0.210. Leading errors include Readbook 24 (CONTEXT). Walk 24 (CONTEXT). Usetelephone 22 (HAND/OBJECT).
Against Readbook, pose-only pair accuracy was 76.0% and ensemble pair accuracy was 76.5%. The two-way result alone does not support claiming the classes are inseparable.
Camera groups ranged from 0.0% (1, n=17) to 22.2% (2, n=27).
Length groups ranged from 15.7% (higher, n=102) to 17.5% (lower, n=103).
Quality groups ranged from 0.0% (low, n=11) to 17.5% (high, n=194).
Motion groups ranged from 13.7% (higher, n=102) to 19.4% (lower, n=103).
Instability groups ranged from 11.8% (higher, n=102) to 21.4% (lower, n=103).

### Cutbread
25 clips across 9 subjects. F1 0.211. Leading errors include Eat.Attable 5 (CONTEXT). Pour.Frombottle 3 (HAND/OBJECT). Readbook 3 (CONTEXT).
Against Eat.Attable, pose-only pair accuracy was 91.3% and ensemble pair accuracy was 87.2%. The two-way result alone does not support claiming the classes are inseparable.
Limited support makes the estimate sensitive to individual recordings or subjects.
Camera groups ranged from 14.3% (2, n=14) to 36.4% (1, n=11).
Length groups ranged from 23.1% (lower, n=13) to 25.0% (higher, n=12).
Quality comparison has insufficient support.
Motion groups ranged from 8.3% (higher, n=12) to 38.5% (lower, n=13).
Instability groups ranged from 8.3% (higher, n=12) to 38.5% (lower, n=13).

### Pour.Fromkettle
68 clips across 11 subjects. F1 0.226. Leading errors include Cook.Stir 16 (HAND/OBJECT). Drink.Fromcup 8 (HAND/OBJECT). Makecoffee.Pourwater 7 (HAND/OBJECT).
Against Cook.Stir, pose-only pair accuracy was 59.7% and ensemble pair accuracy was 70.9%. The skeleton model separated this pair poorly.
Camera groups ranged from 25.9% (3, n=27) to 37.5% (6, n=40).
Length groups ranged from 17.6% (higher, n=34) to 47.1% (lower, n=34).
Quality comparison has insufficient support.
Motion groups ranged from 29.4% (lower, n=34) to 35.3% (higher, n=34).
Instability groups ranged from 29.4% (higher, n=34) to 35.3% (lower, n=34).

### Cook.Usestove
78 clips across 4 subjects. F1 0.229. Leading errors include Cook.Cleanup 27 (HAND/OBJECT). Cook.Stir 10 (HAND/OBJECT). Cook.Cleandishes 8 (HAND/OBJECT).
Against Cook.Cleanup, pose-only pair accuracy was 63.7% and ensemble pair accuracy was 70.4%. The skeleton model separated this pair poorly.
Limited support makes the estimate sensitive to individual recordings or subjects.
Camera groups ranged from 10.3% (3, n=29) to 20.0% (6, n=45).
Length groups ranged from 10.0% (lower, n=40) to 21.1% (higher, n=38).
Quality comparison has insufficient support.
Motion groups ranged from 15.4% (higher, n=39) to 15.4% (lower, n=39).
Instability groups ranged from 12.8% (lower, n=39) to 17.9% (higher, n=39).

### Maketea.Boilwater
46 clips across 11 subjects. F1 0.268. Leading errors include Cook.Cleandishes 14 (HAND/OBJECT). Cook.Cleanup 6 (HAND/OBJECT). Cook.Cut 3 (HAND/OBJECT).
Against Cook.Cleandishes, pose-only pair accuracy was 60.4% and ensemble pair accuracy was 66.4%. The skeleton model separated this pair poorly.
Limited support makes the estimate sensitive to individual recordings or subjects.
Camera groups ranged from 25.9% (6, n=27) to 31.6% (3, n=19).
Length groups ranged from 17.4% (lower, n=23) to 39.1% (higher, n=23).
Quality comparison has insufficient support.
Motion groups ranged from 26.1% (higher, n=23) to 30.4% (lower, n=23).
Instability groups ranged from 26.1% (lower, n=23) to 30.4% (higher, n=23).

### Uselaptop
217 clips across 11 subjects. F1 0.297. Leading errors include Readbook 71 (CONTEXT). WatchTV 33 (CONTEXT). Sitdown 18 (CONTEXT).
Against Readbook, pose-only pair accuracy was 54.4% and ensemble pair accuracy was 61.3%. The skeleton model separated this pair poorly.
Camera groups ranged from 16.1% (2, n=31) to 41.1% (4, n=73).
Length groups ranged from 13.8% (lower, n=109) to 38.9% (higher, n=108).
Quality groups ranged from 25.5% (high, n=204) to 38.5% (low, n=13).
Motion groups ranged from 17.6% (higher, n=108) to 34.9% (lower, n=109).
Instability groups ranged from 25.0% (higher, n=108) to 27.5% (lower, n=109).

### Cook.Cut
94 clips across 9 subjects. F1 0.314. Leading errors include Cook.Cleandishes 21 (HAND/OBJECT). Cook.Stir 13 (HAND/OBJECT). Cook.Cleanup 4 (HAND/OBJECT).
Against Cook.Cleandishes, pose-only pair accuracy was 65.9% and ensemble pair accuracy was 76.2%. The two-way result alone does not support claiming the classes are inseparable.
Camera groups ranged from 21.1% (3, n=19) to 44.4% (6, n=54).
Length groups ranged from 29.8% (lower, n=47) to 40.4% (higher, n=47).
Quality groups ranged from 35.1% (high, n=77) to 35.3% (low, n=17).
Motion groups ranged from 27.7% (higher, n=47) to 42.6% (lower, n=47).
Instability groups ranged from 21.3% (higher, n=47) to 48.9% (lower, n=47).

### Drink.Frombottle
205 clips across 9 subjects. F1 0.315. Leading errors include Drink.Fromcup 61 (HAND/OBJECT). Drink.Fromcan 15 (HAND/OBJECT). WatchTV 13 (CONTEXT).
Against Drink.Fromcup, pose-only pair accuracy was 57.5% and ensemble pair accuracy was 70.8%. The skeleton model separated this pair poorly.
Camera groups ranged from 10.5% (1, n=19) to 41.9% (5, n=86).
Length groups ranged from 17.8% (higher, n=101) to 48.1% (lower, n=104).
Quality comparison has insufficient support.
Motion groups ranged from 27.5% (higher, n=102) to 38.8% (lower, n=103).
Instability groups ranged from 22.5% (higher, n=102) to 43.7% (lower, n=103).

### Pour.Frombottle
172 clips across 11 subjects. F1 0.364. Leading errors include Getup 20 (CONTEXT). Sitdown 13 (CONTEXT). Drink.Fromcup 12 (HAND/OBJECT).
Against Getup, pose-only pair accuracy was 90.6% and ensemble pair accuracy was 91.0%. The two-way result alone does not support claiming the classes are inseparable.
Camera groups ranged from 7.4% (1, n=27) to 50.0% (4, n=58).
Length groups ranged from 28.6% (higher, n=84) to 37.5% (lower, n=88).
Quality comparison has insufficient support.
Motion groups ranged from 30.2% (higher, n=86) to 36.0% (lower, n=86).
Instability groups ranged from 24.4% (higher, n=86) to 41.9% (lower, n=86).

### Readbook
604 clips across 11 subjects. F1 0.366. Leading errors include WatchTV 123 (CONTEXT). Eat.Attable 57 (CONTEXT). Uselaptop 53 (CONTEXT).
Against WatchTV, pose-only pair accuracy was 63.8% and ensemble pair accuracy was 67.7%. The skeleton model separated this pair poorly.
Camera groups ranged from 0.0% (7, n=15) to 53.3% (4, n=195).
Length groups ranged from 29.8% (lower, n=302) to 42.7% (higher, n=302).
Quality groups ranged from 26.7% (low, n=45) to 37.0% (high, n=559).
Motion groups ranged from 27.2% (higher, n=302) to 45.4% (lower, n=302).
Instability groups ranged from 31.5% (higher, n=302) to 41.1% (lower, n=302).

### WatchTV
475 clips across 11 subjects. F1 0.380. Leading errors include Readbook 92 (CONTEXT). Drink.Fromcup 58 (CONTEXT). Walk 27 (CONTEXT).
Against Readbook, pose-only pair accuracy was 63.8% and ensemble pair accuracy was 67.7%. The skeleton model separated this pair poorly.
Camera groups ranged from 4.8% (4, n=124) to 51.9% (5, n=351).
Length groups ranged from 34.6% (higher, n=237) to 44.5% (lower, n=238).
Quality groups ranged from 31.8% (low, n=44) to 40.4% (high, n=431).
Motion groups ranged from 33.2% (lower, n=238) to 46.0% (higher, n=237).
Instability groups ranged from 34.5% (lower, n=238) to 44.7% (higher, n=237).

### Usetelephone
302 clips across 11 subjects. F1 0.427. Leading errors include Walk 60 (CONTEXT). Drink.Fromcup 23 (HAND/OBJECT). Readbook 20 (CONTEXT).
Against Walk, pose-only pair accuracy was 79.8% and ensemble pair accuracy was 84.1%. The two-way result alone does not support claiming the classes are inseparable.
Camera groups ranged from 16.7% (6, n=12) to 47.3% (5, n=91).
Length groups ranged from 31.8% (lower, n=151) to 53.0% (higher, n=151).
Quality groups ranged from 34.5% (low, n=29) to 43.2% (high, n=273).
Motion groups ranged from 41.1% (lower, n=151) to 43.7% (higher, n=151).
Instability groups ranged from 33.8% (lower, n=151) to 51.0% (higher, n=151).

### Eat.Attable
364 clips across 10 subjects. F1 0.486. Leading errors include Drink.Fromcup 77 (CONTEXT). Readbook 53 (CONTEXT). Cook.Stir 15 (CONTEXT).
Against Drink.Fromcup, pose-only pair accuracy was 86.5% and ensemble pair accuracy was 83.0%. The two-way result alone does not support claiming the classes are inseparable.
Camera groups ranged from 42.6% (2, n=141) to 57.8% (1, n=223).
Length groups ranged from 45.9% (lower, n=183) to 58.0% (higher, n=181).
Quality comparison has insufficient support.
Motion groups ranged from 37.4% (higher, n=182) to 66.5% (lower, n=182).
Instability groups ranged from 38.5% (higher, n=182) to 65.4% (lower, n=182).

### Cook.Cleanup
254 clips across 11 subjects. F1 0.491. Leading errors include Walk 64 (CONTEXT). Cook.Cleandishes 28 (HAND/OBJECT). Cook.Cut 7 (HAND/OBJECT).
Against Walk, pose-only pair accuracy was 79.2% and ensemble pair accuracy was 83.6%. The two-way result alone does not support claiming the classes are inseparable.
Camera groups ranged from 25.0% (7, n=16) to 52.1% (3, n=119).
Length groups ranged from 37.8% (lower, n=127) to 59.8% (higher, n=127).
Quality groups ranged from 42.9% (low, n=49) to 50.2% (high, n=205).
Motion groups ranged from 43.3% (higher, n=127) to 54.3% (lower, n=127).
Instability groups ranged from 44.9% (lower, n=127) to 52.8% (higher, n=127).

### Makecoffee.Pourwater
46 clips across 11 subjects. F1 0.569. Leading errors include Drink.Fromcup 7 (HAND/OBJECT). Pour.Fromkettle 4 (HAND/OBJECT). Cook.Stir 4 (HAND/OBJECT).
Against Drink.Fromcup, pose-only pair accuracy was 87.6% and ensemble pair accuracy was 87.9%. The two-way result alone does not support claiming the classes are inseparable.
Limited support makes the estimate sensitive to individual recordings or subjects.
Camera groups ranged from 56.0% (6, n=25) to 71.4% (3, n=21).
Length groups ranged from 43.5% (lower, n=23) to 82.6% (higher, n=23).
Quality comparison has insufficient support.
Motion groups ranged from 56.5% (higher, n=23) to 69.6% (lower, n=23).
Instability groups ranged from 52.2% (higher, n=23) to 73.9% (lower, n=23).

### Cook.Stir
345 clips across 10 subjects. F1 0.580. Leading errors include Cook.Cut 36 (HAND/OBJECT). Pour.Fromkettle 30 (HAND/OBJECT). Walk 19 (CONTEXT).
Against Cook.Cut, pose-only pair accuracy was 77.8% and ensemble pair accuracy was 81.8%. The two-way result alone does not support claiming the classes are inseparable.
Camera groups ranged from 41.4% (3, n=116) to 76.3% (7, n=93).
Length groups ranged from 54.9% (lower, n=173) to 57.0% (higher, n=172).
Quality groups ranged from 54.9% (high, n=306) to 64.1% (low, n=39).
Motion groups ranged from 49.1% (lower, n=173) to 62.8% (higher, n=172).
Instability groups ranged from 42.8% (lower, n=173) to 69.2% (higher, n=172).

### Drink.Fromcup
1396 clips across 11 subjects. F1 0.600. Leading errors include Eat.Attable 93 (CONTEXT). WatchTV 87 (CONTEXT). Drink.Frombottle 58 (HAND/OBJECT).
Against Eat.Attable, pose-only pair accuracy was 86.5% and ensemble pair accuracy was 83.0%. The two-way result alone does not support claiming the classes are inseparable.
Camera groups ranged from 28.1% (7, n=32) to 86.6% (2, n=224).
Length groups ranged from 59.6% (higher, n=688) to 60.2% (lower, n=708).
Quality groups ranged from 16.9% (low, n=65) to 62.0% (high, n=1331).
Motion groups ranged from 56.0% (higher, n=698) to 63.8% (lower, n=698).
Instability groups ranged from 55.2% (higher, n=698) to 64.6% (lower, n=698).

### Cook.Cleandishes
245 clips across 10 subjects. F1 0.634. Leading errors include Cook.Cleanup 25 (HAND/OBJECT). Walk 19 (CONTEXT). Maketea.Boilwater 10 (HAND/OBJECT).
Against Cook.Cleanup, pose-only pair accuracy was 74.5% and ensemble pair accuracy was 82.1%. The two-way result alone does not support claiming the classes are inseparable.
Camera groups ranged from 49.0% (6, n=96) to 85.9% (3, n=149).
Length groups ranged from 57.7% (lower, n=123) to 85.2% (higher, n=122).
Quality comparison has insufficient support.
Motion groups ranged from 55.7% (higher, n=122) to 87.0% (lower, n=123).
Instability groups ranged from 58.2% (higher, n=122) to 84.6% (lower, n=123).

## Exclusions

| activity | development | test |
|---|---|---|
| Cook.Cleandishes | 0 | 0 |
| Cook.Cleanup | 9 | 0 |
| Cook.Cut | 7 | 1 |
| Cook.Stir | 9 | 2 |
| Cook.Usestove | 0 | 1 |
| Cutbread | 0 | 0 |
| Drink.Frombottle | 1 | 2 |
| Drink.Fromcan | 0 | 2 |
| Drink.Fromcup | 23 | 35 |
| Drink.Fromglass | 0 | 0 |
| Eat.Attable | 0 | 0 |
| Eat.Snack | 0 | 4 |
| Enter | 6 | 2 |
| Getup | 1 | 1 |
| Laydown | 5 | 2 |
| Leave | 20 | 7 |
| Makecoffee.Pourgrains | 0 | 0 |
| Makecoffee.Pourwater | 0 | 0 |
| Maketea.Boilwater | 0 | 0 |
| Maketea.Insertteabag | 0 | 0 |
| Pour.Frombottle | 0 | 1 |
| Pour.Fromcan | 0 | 0 |
| Pour.Fromkettle | 2 | 0 |
| Readbook | 2 | 0 |
| Sitdown | 4 | 2 |
| Takepills | 0 | 0 |
| Uselaptop | 0 | 2 |
| Usetablet | 0 | 0 |
| Usetelephone | 0 | 1 |
| Walk | 13 | 6 |
| WatchTV | 6 | 2 |

108 development and 73 official-test clips had fewer than ten usable frames. An activity recognizer should abstain on insufficient input. It must never hold up an alert.

See safety.md for A5, A4, the hard-negative challenge and Job B. No A6 experiments, model deployment or integration were performed.
