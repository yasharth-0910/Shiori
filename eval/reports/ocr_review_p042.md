# OCR-read answers are Needs review (P-042, D-146)

Date: 2026-12-17. Rules only, engine from the OCR pack. For each document the states are Verified / Needs review / Not found over its applicable fields, by the app's own `stateOf`: as shown now, and with the OCR flag cleared (what v0.3.0 showed). Counts only; no document text.

Check per document: every field that went from Verified to Needs review cites an OCR sentence, and nothing else changed state.

| document | license | type | pages | OCR pages | fields citing OCR | now V / NR / NF | before V / NR / NF | Verified to Needs review | other changes | check holds |
|---|---|---|---|---|---|---|---|---|---|---|
| 01204a43 | restricted | notice | 7 | 1 | 0 | 6 / 2 / 15 | 6 / 2 / 15 | 0 | 0 | yes |
| 12e3ac14 | restricted | spec | 4 | 4 | 1 | 0 / 1 / 5 | 1 / 0 / 5 | 1 | 0 | yes |
| 4c51f1da | restricted | other | 4 | 4 | 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 | 0 | yes |
| 6df340ac | restricted | bid_instructions | 1 | 1 | 0 | 0 / 0 / 21 | 0 / 0 / 21 | 0 | 0 | yes |
| 7c76af66 | unknown | bid_instructions | 11 | 11 | 2 | 0 / 2 / 19 | 2 / 0 / 19 | 2 | 0 | yes |
| aeedf544 | restricted | spec | 5 | 5 | 2 | 0 / 2 / 4 | 2 / 0 / 4 | 2 | 0 | yes |
| e102e3ce | restricted | other | 5 | 5 | 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 | 0 | yes |
| e81e9338 | restricted | bid_instructions | 11 | 1 | 0 | 4 / 2 / 15 | 4 / 2 / 15 | 0 | 0 | yes |
| 2fe05a00 (file given) | open (image-only copy made from an open notice) | notice | 4 | 4 | 11 | 0 / 10 / 12 | 7 / 3 / 12 | 7 | 0 | yes |
