# OmniFall offline label archive

Archived 2026-12-26 UTC from [simplexsigil2/omnifall](https://huggingface.co/datasets/simplexsigil2/omnifall/tree/83572a37b9e3081df8c06a56874b1d1f2a19386c). The verified archive revision is `83572a37b9e3081df8c06a56874b1d1f2a19386c`. Earlier reports cited mutable main URLs, so the original revision at access time is unknown.

| Local file | Upstream path | Data rows | SHA-256 of exact bytes |
|---|---|---:|---|
| CAUCAFall.csv | labels/caucafall.csv | 258 | 7283def2b2aa80f4b6004ce59262114ef9e4dca22601f8f0afa37983d1286c9e |
| up_fall.csv | labels/up_fall.csv | 2426 | bba56601ebae9c899ac74e0adb53bc0ff6962463e0b9fadbfdbe4e528e8f6e24 |
| GMDCSA24.csv | labels/GMDCSA24.csv | 458 | d4682729276a08be783a2c189c1617f6202f92c87c0b1b74ad88a2e1f634337a |
| README.md | README.md | — | 38ebf62fd7b9a9d90831a6db77be2b715104d4ce9d807c9bf9b639ac9b31aea7 |

The upstream README is the class mapping and contains the attribution and license information. It is preserved verbatim. Both prior local files matched the pinned revision byte for byte. Local creation timestamps below are filesystem evidence and may differ from original access times.

- GMDCSA24 was downloaded as a CSV and read with Python csv at `C:\Users\DELL\OneDrive\Desktop\HomeCareIOT\outputs\fall_type_inventory\omnifall_GMDCSA24.csv` (created 2026-12-24 17:46:31 UTC). The original inventory report also records this hash.
- The dataset card was downloaded directly to `C:\Users\DELL\OneDrive\Desktop\HomeCareIOT\outputs\omnifall_readme_audit.md` (created 2026-12-25 00:00:56 UTC).
- UP-Fall was cited in outputs/upfall/README.md and outputs/upfall320/REPORT.md. The scripts use embedded pilot intervals. No earlier local full CSV or exact historical retrieval method was established. This archive downloaded the full CSV directly at the pinned revision. Subject 1 Activity 1 Trial 1 matches both cameras exactly for fall (2.894–4.994 s) and fallen (4.994–9.874 s). Timing relative to the first PNG was consistent for that trial. The CSV does not establish a universal time origin.
- No evidence of OmniFall split files, the omnifall Python package or Hugging Face datasets loaders in the examined fall workflows. The subject folds were constructed locally.

CAUCAFall was downloaded directly on 2026-12-26 UTC at the same pinned revision. It covers 100 distinct video paths. Folder names within the version 4 ZIP differ from the annotation paths. See part1/inventory.csv for the crosswalk.

## Offline use

From the project root, pass `--labels omnifall_labels/up_fall.csv` to upfall_batch.py. For GMDCSA24, retain the existing inventory CSV at the path above or restore it there from this archive if it is missing. The inventory and end-time scripts read that original path. Preserve the archive bytes when moving between machines. Check hashes with `Get-FileHash .\omnifall_labels\*.csv, .\omnifall_labels\README.md` in PowerShell.

The UP-Fall phase overlays, falling frame counts, lying-phase detection and lighting analyses use these labels. Raw timestamps and pose extraction come from the input data. GMDCSA24 intervals and camera IDs drive the interval review, eligibility and holds, onset offsets, retention labels, event scoring smoke check and mirror audit sample selection. The pose onset estimate itself comes from motion. Fall types come from local descriptions. Mirror differences come from feature computations. The inventory uses 1 for fall and 2 for fallen. The retention audit also checks 3, 5, 10 and 11 for hard negatives. The archive covers label dependencies only. Original media, local scenario CSVs, pose traces and scripts remain separate.
