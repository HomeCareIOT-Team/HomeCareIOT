# GMDCSA24 tagging inventory

Tagging and counts only. No training, resampling, balancing, threshold change or deployment modification was performed. All 79 original Fall files were mapped to the merged files by matching SHA-256, without counting the copies twice. Original CSV descriptions and class text are preserved verbatim.

## Sources and interpretation

Posture and direction come from the dataset-provided Subject N/Fall.csv files. Walking immediately before the fall implies standing. Direction codes FW, BW and SW supplement descriptions. Conflicting directions remain unknown. A destination of bed alone never establishes a bed starting posture. Sitting on the floor and unspecified sitting surfaces are unknown within the requested taxonomy. Standing on a bed has start_posture=standing, start_surface=bed and type=from_elevated_standing. Camera ID comes from OmniFall, not a guess based on view descriptions.

OmniFall is the sole authoritative event timing source, copied from https://huggingface.co/datasets/simplexsigil2/omnifall/resolve/main/labels/GMDCSA24.csv . Saved content SHA-256 is d4682729276a08be783a2c189c1617f6202f92c87c0b1b74ad88a2e1f634337a. Falling label 1 and fallen label 2 are stored separately as arrays of [start,end] seconds in clips.csv. Local timing is retained only for comparison.

Unknown types stay fall positives, with per_type_eligible=False. This does not override timing holds. No training loader was changed. All rows are untrained; interval_review_required rows must remain excluded until reviewed. Unknown coverage is listed for inventory purposes only and is excluded from per-type performance reporting.

## Counts

|Type|Clips|Subjects|Subject IDs|On hold|Interval-clear clips / subjects|Status|
|---|---:|---:|---|---:|---|---|
|standing_forward|16|4|1 2 3 4|13|3 / 2|coverage_only_not_validated|
|standing_backward|18|3|1 2 3|15|3 / 1|untested|
|standing_sideways|13|4|1 2 3 4|11|2 / 2|coverage_only_not_validated|
|from_sitting_chair|7|2|1 4|7|0 / 0|untested|
|from_bed|12|3|2 3 4|11|1 / 1|untested|
|from_elevated_standing|1|1|4|1|0 / 0|untested|
|other/unknown|12|3|1 2 3|11|1 / 1|excluded_unknown|

Four subjects is only the requested coverage criterion, not validation. Every type has fewer than four interval-clear subjects, so no reviewed training pool presently meets that criterion. Chair and elevated-standing types also have fewer than ten clips. Bed starts comprise 11 sitting_bed clips and one lying_bed clip, the latter from Subject 4. None of these types is declared balanced.

## Timing review

66 clips have at least one paired endpoint difference strictly greater than 1 s. Three additional clips have unmatched/missing intervals, yielding 69 unique held clips. Intervals are paired in time order; count mismatches are held, not silently combined. Differences below are OmniFall minus local. Local fall labels often extend to clip end and do not separately describe fallen posture, so discrepancy need not mean annotation error. Local fallen intervals are unavailable and cannot be compared.

|Clip|Event|Local start/end|OmniFall start/end|Delta start/end|Reason|
|---|---:|---|---|---|---|
|Subject_1/Fall/01|1|3.4 / 6.0|2.28 / 4.42|-1.12 / -1.58|>1 s|
|Subject_1/Fall/02|1|1.9 / 6.0|1.14 / 2.78|-0.76 / -3.22|>1 s|
|Subject_1/Fall/03|1|2.5 / 5.0|0.8 / 3.28|-1.7 / -1.72|>1 s|
|Subject_1/Fall/04|1|2.3 / 4.0|0.72 / 3.06|-1.58 / -0.94|>1 s|
|Subject_1/Fall/05|1|1.8 / 5.0|1.76 / 3.6|-0.04 / -1.4|>1 s|
|Subject_1/Fall/07|1|1.1 / 5.0|1.0 / 2.74|-0.1 / -2.26|>1 s|
|Subject_1/Fall/08|1|0.8 / 4.0|0.76 / 2.4|-0.04 / -1.6|>1 s|
|Subject_1/Fall/09|1|0.7 / 4.0|0.64 / 2.16|-0.06 / -1.84|>1 s|
|Subject_1/Fall/10|1|0.7 / 4.0|0.72 / 2.34|0.02 / -1.66|>1 s|
|Subject_1/Fall/11|1|1.0 / 6.0|0.52 / 2.7|-0.48 / -3.3|>1 s|
|Subject_1/Fall/12|1|1.9 / 6.0|1.66 / 3.78|-0.24 / -2.22|>1 s|
|Subject_1/Fall/13|1|0.4 / 4.0|0.0 / 1.92|-0.4 / -2.08|>1 s|
|Subject_1/Fall/14|1|0.3 / 5.0|0.014 / 2.274|-0.286 / -2.726|>1 s|
|Subject_1/Fall/15|1|1.8 / 6.0|0.26 / 3.62|-1.54 / -2.38|>1 s|
|Subject_1/Fall/16|1|2.8 / 6.0|1.52 / 4.5|-1.28 / -1.5|>1 s|
|Subject_2/Fall/01|1|1.4 / 6.0|0.58 / 4.04|-0.82 / -1.96|>1 s|
|Subject_2/Fall/02|1|2.7 / 8.0|2.6 / 4.68|-0.1 / -3.32|>1 s|
|Subject_2/Fall/03|1|0.0 / 7.0| / | / |unpaired|
|Subject_2/Fall/04|1|3.3 / 10.0|2.88 / 6.4|-0.42 / -3.6|>1 s|
|Subject_2/Fall/06|1|2.1 / 6.0|1.9 / 4.08|-0.2 / -1.92|>1 s|
|Subject_2/Fall/08|1|3.2 / 6.0|2.62 / 3.76|-0.58 / -2.24|>1 s|
|Subject_2/Fall/09|1|1.8 / 5.0|1.6 / 3.78|-0.2 / -1.22|>1 s|
|Subject_2/Fall/10|2|4.0 / 11.0| / | / |unpaired|
|Subject_2/Fall/11|1|5.9 / 10.0|5.26 / 7.0|-0.64 / -3.0|>1 s|
|Subject_2/Fall/12|1|6.9 / 12.0|6.36 / 9.16|-0.54 / -2.84|>1 s|
|Subject_2/Fall/13|1|2.5 / 8.0|1.78 / 5.2|-0.72 / -2.8|>1 s|
|Subject_2/Fall/14|1|3.4 / 11.0|3.2 / 5.44|-0.2 / -5.56|>1 s|
|Subject_2/Fall/15|1|7.7 / 11.0|6.14 / 9.54|-1.56 / -1.46|>1 s|
|Subject_2/Fall/16|1|0.8 / 4.0|0.44 / 1.92|-0.36 / -2.08|>1 s|
|Subject_2/Fall/17|1|2.5 / 6.0|2.148 / 3.808|-0.352 / -2.192|>1 s|
|Subject_2/Fall/19|1|8.2 / 15.0|7.6 / 9.7|-0.6 / -5.3|>1 s|
|Subject_2/Fall/20|1|7.9 / 11.0|6.96 / 9.48|-0.94 / -1.52|>1 s|
|Subject_2/Fall/21|1|6.2 / 9.0|6.2 / 7.4|0.0 / -1.6|>1 s|
|Subject_2/Fall/22|1|1.3 / 5.0|0.9 / 2.46|-0.4 / -2.54|>1 s|
|Subject_2/Fall/23|1|3.6 / 7.0|3.28 / 4.9|-0.32 / -2.1|>1 s|
|Subject_2/Fall/24|1|3.3 / 6.4|3.3 / 4.94|0.0 / -1.46|>1 s|
|Subject_2/Fall/25|1|3.0 / 7.0|2.52 / 4.26|-0.48 / -2.74|>1 s|
|Subject_3/Fall/01|1|0.0 / 3.0|0.0 / 1.73681|0.0 / -1.26319|>1 s|
|Subject_3/Fall/02|1|2.6 / 6.0|2.6 / 4.36181|0.0 / -1.63819|>1 s|
|Subject_3/Fall/04|1|1.2 / 5.0|1.2 / 2.88264|0.0 / -2.11736|>1 s|
|Subject_3/Fall/05|1|3.2 / 10.0|3.2 / 5.21597|0.0 / -4.78403|>1 s|
|Subject_3/Fall/06|1|0.0 / 5.0|0.0 / 1.697|0.0 / -3.303|>1 s|
|Subject_3/Fall/07|1|1.0 / 9.0|1.0 / 3.86181|0.0 / -5.13819|>1 s|
|Subject_3/Fall/08|1|0.0 / 6.0|0.0 / 2.61181|0.0 / -3.38819|>1 s|
|Subject_3/Fall/09|1|3.3 / 6.0|3.3 / 4.88264|0.0 / -1.11736|>1 s|
|Subject_3/Fall/10|1|1.7 / 4.0|1.7 / 2.67431|0.0 / -1.32569|>1 s|
|Subject_3/Fall/13|1|1.4 / 4.0|1.174 / 2.57014|-0.226 / -1.42986|>1 s|
|Subject_3/Fall/14|1|8.1 / 12.0|8.1 / 10.25764|0.0 / -1.74236|>1 s|
|Subject_3/Fall/16|1|1.8 / 7.0|1.7 / 3.77847|-0.1 / -3.22153|>1 s|
|Subject_3/Fall/17|1|1.4 / 8.0|1.4 / 3.15347|0.0 / -4.84653|>1 s|
|Subject_3/Fall/18|1|4.2 / 11.0|4.07 / 6.84097|-0.13 / -4.15903|>1 s|
|Subject_3/Fall/20|1|2.3 / 6.0|2.3 / 4.01798|0.0 / -1.98202|>1 s|
|Subject_3/Fall/21|1|5.4 / 9.0|5.091 / 7.38264|-0.309 / -1.61736|>1 s|
|Subject_4/Fall/01|1|1.8 / 4.0|1.14 / 2.44|-0.66 / -1.56|>1 s|
|Subject_4/Fall/03|1|1.7 / 6.0|1.64 / 2.68|-0.06 / -3.32|>1 s|
|Subject_4/Fall/04|1|1.2 / 4.0|1.04 / 2.04|-0.16 / -1.96|>1 s|
|Subject_4/Fall/05|1|2.7 / 7.0|1.92 / 3.78|-0.78 / -3.22|>1 s|
|Subject_4/Fall/06|1|1.1 / 6.0|0.66 / 3.74|-0.44 / -2.26|>1 s|
|Subject_4/Fall/07|1|2.4 / 6.0|2.06 / 3.38|-0.34 / -2.62|>1 s|
|Subject_4/Fall/08|1|2.3 / 6.0|1.56 / 3.0|-0.74 / -3.0|>1 s|
|Subject_4/Fall/09|1|2.3 / 6.0|1.42 / 2.7|-0.88 / -3.3|>1 s|
|Subject_4/Fall/10|1|2.2 / 5.0|1.48 / 2.86|-0.72 / -2.14|>1 s|
|Subject_4/Fall/11|1|1.2 / 4.0|1.0 / 2.02|-0.2 / -1.98|>1 s|
|Subject_4/Fall/12|1|1.5 / 4.0|0.92 / 2.28|-0.58 / -1.72|>1 s|
|Subject_4/Fall/13|1|0.3 / 5.0|0.0 / 1.08|-0.3 / -3.92|>1 s|
|Subject_4/Fall/14|1|0.8 / 5.0|0.0 / 3.26|-0.8 / -1.74|>1 s|
|Subject_4/Fall/15|1| / |1.18 / 2.58| / |unpaired|
|Subject_4/Fall/16|1|3.2 / 7.0|2.98 / 4.08|-0.22 / -2.92|>1 s|
|Subject_4/Fall/17|1|2.8 / 6.0|2.14 / 3.48|-0.66 / -2.52|>1 s|

Subject 2/03 has no OmniFall falling interval; its local whole-clip fall annotation is held. Subject 2/10 has two local intervals and one OmniFall interval. Subject 4/15 has no local fall bounds. Subject 4/09 has a malformed local range with two numbers and no “to”; those two values were explicitly parsed and the original text retained.

## Unknown type review

|Clip|Description|Reason|
|---|---|---|
|Subject_1/Fall/08| Walking to falling. Left side fall|Description says left side; Classes says FW. Direction unresolved.|
|Subject_2/Fall/03|Forward fall on the bed|Landing on bed; starting posture unspecified.|
|Subject_2/Fall/08|Reading a newspaper in the sitting position on the ground then falling backward|Starts sitting on ground, outside requested posture taxonomy.|
|Subject_2/Fall/10|Right side fall then backward|Description gives sideways then backward; Classes reverses order. Mixed direction.|
|Subject_2/Fall/11|Falling from bed to ground|From bed but starting posture unspecified; earlier walking does not resolve it.|
|Subject_3/Fall/01|falling forward|Starting posture unspecified.|
|Subject_3/Fall/06|Falling (backward) on the floor from the sitting position|Sitting surface unspecified.|
|Subject_3/Fall/09|Reading the book while sitting on the ground; then falling backward|Starts sitting on ground, outside requested taxonomy.|
|Subject_3/Fall/10|Falling forward on the bed|Landing on bed; starting posture unspecified.|
|Subject_3/Fall/12|Falling backward from the bed|From bed; prior standing ends 0.8 s before annotated fall, unclear immediate posture.|
|Subject_3/Fall/13|Writing something in a notebook while sitting position on the floor; then falling backward|Starts sitting on floor, outside requested taxonomy.|
|Subject_3/Fall/17| Reading newspaper then falling Backward on the bed|Sitting before falling onto bed; sitting surface unspecified.|

Files include clips.csv, counts.csv, interval_comparison.csv, interval_review.csv and unknown_types.csv. The Python inventory builder regenerates these artifacts from the saved original metadata and OmniFall snapshot. Training waits for CAUCAFall, additional UP-Fall trials and interval review. Future splits must group by dataset-qualified subject across all views.
