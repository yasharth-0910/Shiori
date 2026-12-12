# Translation bake-off (P-023)

Date 2026-12-12. MacBook Air M4, 24 GB. llama-server `version: 1.0.0-dev (build 12651, commit f5e6915c2)` (the pinned build in `packaging/build/llama/macos-arm64`). Dev only, open-license documents only, no cloud call.

## Sentences

- Cited set: 440 distinct cited sentences in the 37 open dev documents (rules citations plus the list-field citations kept in the v0.2.0 dev baseline trace); a seeded sample of 200 (seed 20261212). CPU-only speed runs use the first 30 of the sample.
- Reference set: 21 sentences of 12f50d06 (open, dev) that line up with a Gemini JA/EN line at similarity 0.9 or more. Gemini is silver (D-96: evaluation reference only), and 12f50d06 has no cited sentence, so chrF does not cover the cited set. The four other open dev documents with a Gemini report (batch 01) have English only, no JA lines to align to.

## Speed and memory

| Model | Size on disk | Backend | Sentences | Seconds per sentence (mean / median) | Load seconds | Peak memory footprint | Max RSS |
|---|---|---|---|---|---|---|---|
| Qwen3.5-9B Q4_K_M (app) | 5,417 MiB | metal | 221 | 3.81 / 2.98 | 4.1 | 8,414 MiB | 7,447 MiB |
| Qwen3.5-9B Q4_K_M (app) | 5,417 MiB | cpu | 30 | 8.06 / 7.08 | 9.6 | 7,294 MiB | 9,668 MiB |
| CAT-Translate-1.4b Q8_0 | 1,429 MiB | metal | 221 | 0.67 / 0.54 | 1.5 | 1,417 MiB | 2,831 MiB |
| CAT-Translate-1.4b Q8_0 | 1,429 MiB | cpu | 30 | 0.81 / 0.65 | 2.0 | 1,824 MiB | 3,111 MiB |
| CAT-Translate-3.3b Q8_0 | 3,403 MiB | metal | 221 | 1.75 / 1.34 | 2.5 | 2,690 MiB | 6,043 MiB |
| CAT-Translate-3.3b Q8_0 | 3,403 MiB | cpu | 30 | 2.16 / 1.75 | 4.6 | 4,168 MiB | 7,387 MiB |
| C3TR-Adapter Q4_K_M (Gemma 2 9B) | 5,494 MiB | metal | 221 | 6.16 / 5.24 | 4.6 | 3,618 MiB | 7,309 MiB |
| C3TR-Adapter Q4_K_M (Gemma 2 9B) | 5,494 MiB | cpu | 30 | 12.78 / 11.61 | 15.2 | 7,488 MiB | 10,271 MiB |

Seconds are wall time per request, prompt and answer, one request at a time. Peak memory is the whole llama-server process (`/usr/bin/time -l`), weights memory-mapped as the app loads them (llama-server's default). Max RSS counts the mapped weight pages that are resident; the peak footprint counts private and GPU memory and leaves clean mapped pages out, so neither alone is the whole cost. On CPU the footprint includes the CPU backend's repacked copy of the weights. Qwen runs with the app's flags (context 16384), the candidates with context 4096, so part of Qwen's footprint is its larger KV cache.

## Quality

| Model | chrF on reference set | Numbers check failed (cited) | Added numbers (cited) | Wrong year (cited) | Extra text (cited) | Japanese left (cited) | Errors |
|---|---|---|---|---|---|---|---|
| Qwen3.5-9B Q4_K_M (app) | 64.2 (n=21) | 14 of 200 | 4 of 200 | 0 of 200 | 0 of 200 | 1 of 200 | 0 |
| CAT-Translate-1.4b Q8_0 | 54.7 (n=21) | 23 of 200 | 9 of 200 | 2 of 200 | 10 of 200 | 15 of 200 | 0 |
| CAT-Translate-3.3b Q8_0 | 65.0 (n=21) | 28 of 200 | 33 of 200 | 1 of 200 | 1 of 200 | 0 of 200 | 0 |
| C3TR-Adapter Q4_K_M (Gemma 2 9B) | 56.0 (n=21) | 58 of 200 | 44 of 200 | 41 of 200 | 0 of 200 | 0 of 200 | 0 |

These are automatic flags, not error counts: the hand-checked counts are in Notes.

- Numbers check failed: the app's own check (`shiori_core.translate.numbers_match`): a number in the Japanese with no matching spelling in the English (era years may be Gregorian, months may be names, 万/千/億 may be multiplied out). Run on the Japanese with commas inside numbers dropped and 100分のN read as N%, which the app's check cannot read (it fails a correct 21,200 thousand yen for ２１，２００千円).
- Added numbers: a number in the English that no number in the Japanese accounts for (clock minutes such as :00 not counted).
- Wrong year: an added number that is a year (1900 to 2099), almost always an era year converted wrongly (令和8年 written 2023).
- Extra text: a note or label, a template token, the same paragraph twice, or the Japanese echoed next to the English. Qwen answers inside a JSON schema, so text outside the translation cannot reach the app; the candidates' raw output is checked as it came back.
- Japanese left: more than 30% of the letters in the answer are kana or kanji (a kept person name is less).
- Qwen gets the app's glossary, date and placeholder rules; the candidates get only their card's prompt. That is the comparison asked for (what each would do as shipped), not a like-for-like prompt test.

## Side by side (10 examples, open documents only)

### 1. `12f50d06` p1_s9
- JA: 本事業における担当職員は、業務課 岩﨑とする。
- Gemini reference: The staff member in charge of this project shall be Iwasaki of the Operations Division.
- Qwen3.5-9B Q4_K_M (app): The responsible staff member for this project shall be Iwasaki from the Operations Section.
- CAT-Translate-1.4b Q8_0: The person in charge of this project is Iwasaki from the Operations Department.
- CAT-Translate-3.3b Q8_0: The staff member responsible for this project is Iwasaki from the Operations Department.
- C3TR-Adapter Q4_K_M (Gemma 2 9B): The officer in charge of this project is Mr. Iwasaki of the Operations Section.

### 2. `12f50d06` p1_s10
- JA: ７ 届出手続等
- Gemini reference: 7 Notification Procedures, etc.
- Qwen3.5-9B Q4_K_M (app): 7 Submission procedures, etc.
- CAT-Translate-1.4b Q8_0: 7. Notification procedures etc.
- CAT-Translate-3.3b Q8_0: 7 Notification procedures, etc.
- C3TR-Adapter Q4_K_M (Gemma 2 9B): 7. Delivery of Documents

### 3. `12f50d06` p2_s2
- JA: 事業内容
- Gemini reference: Project Contents
- Qwen3.5-9B Q4_K_M (app): Business Content
- CAT-Translate-1.4b Q8_0: 事業内容 ---
- CAT-Translate-3.3b Q8_0: Business contents
- C3TR-Adapter Q4_K_M (Gemma 2 9B): Business Description

### 4. `12f50d06` p1_s4
- JA: ３ 事業箇所 和歌山県動物愛護センター（海草郡紀美野町国木原372番地）
- Gemini reference: 3 Project Location: Wakayama Prefectural Animal Welfare Center (372 Kunigihara, Kimino-cho, Kaiso-gun)
- Qwen3.5-9B Q4_K_M (app): 3 Business Location Wakayama Prefecture Animal Protection Center (372-1 Kogihara, Kimino Town, Kaikyo District, Wakayama Prefecture)
- CAT-Translate-1.4b Q8_0: 3 Project Location: Wakayama Prefecture Animal Welfare Center (372 Kimino Town Kunikihara, Kaigan-Gun)
- CAT-Translate-3.3b Q8_0: 3. Project Location: Wakayama Prefecture Animal Welfare Center (372 Kunikihara, Kimino Town, Kaisō District)
- C3TR-Adapter Q4_K_M (Gemma 2 9B): 3. Business location: Wakayama Prefectural Animal Protection Center (372-1, Kunikihara, Kimino-cho, Wakayama Prefecture)

### 5. `01e953d8` p3_s30
- JA: 持参又は郵送（FAX 不可）により上記の期限必着にて提出し、郵送の場合は、必ず電話連絡し受領確認を行うこと。
- Qwen3.5-9B Q4_K_M (app): Submit the above by hand delivery or by mail (FAX not permitted) so that it arrives by the specified deadline; in the case of mail delivery, be sure to make a phone call to confirm receipt.
- CAT-Translate-1.4b Q8_0: Please submit the document bybringing it to the office or by mailing (fax not acceptable) by the specified deadline. If submitting by mail, be sure to contact the office by phone to confirm receipt.
- CAT-Translate-3.3b Q8_0: Submit by bringing it in person or by mail (faxes not accepted) by the above deadline, and if you send it by mail, be sure to make a phone call to confirm receipt.
- C3TR-Adapter Q4_K_M (Gemma 2 9B): Please submit the documents by hand or by mail (FAX is not accepted) by the deadline above. If you submit by mail, please call to confirm receipt.

### 6. `d4000027` p6_s1
- JA: （サ）３の（８）に掲げる契約を履行したことを証明する書類の写し（契約書、仕様書等の所要部分の写し、完了検査通知書又は履行（完了）証明書の写し等）
- Qwen3.5-9B Q4_K_M (app): (S) 3(8) 列挙契約の履行を証明する書類の写し（契約書、仕様書等の所要部分の写し、完了検査通知書又は履行（完了）証明書の写し等）
- CAT-Translate-1.4b Q8_0: (S) A copy of the document that proves that the contract set out in item (8) of Section 3 has been fulfilled (such documents include a copy of the contract document, specifications, etc., the notification of the completion examination, or a copy of the performance (completion) certificate, etc.).
- CAT-Translate-3.3b Q8_0: A copy of the document certifying that the contract listed in (8) of item (3) has been performed (a copy of the required portion of the contract document, specification, etc., a copy of the completion inspection notice, or a copy of the performance (completion) certificate, etc.)
- C3TR-Adapter Q4_K_M (Gemma 2 9B): (Sa)3(8) Proof of performance of the contract (copies of the contract, specifications, etc., required portions, completion inspection notification, or performance (completion) certificate, etc.)

### 7. `5d75d4a6` h_s5
- JA: 一般競争入札の入札公告（WTO対象外）
- Qwen3.5-9B Q4_K_M (app): Bid notice for open competitive bidding (not subject to WTO)
- CAT-Translate-1.4b Q8_0: Bid Announcement for General Competitive Bidding (Not covered by the WTO)
- CAT-Translate-3.3b Q8_0: Public notice of an open tender (not subject to 1995 WTO agreements)
- C3TR-Adapter Q4_K_M (Gemma 2 9B): Invitation to Bid (Non-WTO)

### 8. `fd637c1d` p1_s6
- JA: ３． 契約期間
- Qwen3.5-9B Q4_K_M (app): 3. Contract Period
- CAT-Translate-1.4b Q8_0: 3. 契約期間 (3. Duration of the contract)
- CAT-Translate-3.3b Q8_0: 3. Term of Contract
- C3TR-Adapter Q4_K_M (Gemma 2 9B): 3. Contract Period

### 9. `08558fc7` h_s9
- JA: 令和７年度岡山刑務所矯正警備システム等更新整備
- Qwen3.5-9B Q4_K_M (app): Reiwa 7 Fiscal Year Okayama Prison Correctional Security System and Other Renewal and Improvement
- CAT-Translate-1.4b Q8_0: The 2025 fiscal year maintenance of the Correctional Security System of Okayama Prison.
- CAT-Translate-3.3b Q8_0: Update and Maintenance of Correctional 100 Security Systems at Okayama Prison for the Fiscal Year of Reiwa 7
- C3TR-Adapter Q4_K_M (Gemma 2 9B): FY2025 Okayama Prison Correctional Security System Renewal and Improvement

### 10. `435d2881` h_s21
- JA: 令和７年１０月１６日
- Qwen3.5-9B Q4_K_M (app): October 16, 2025
- CAT-Translate-1.4b Q8_0: October 16, 2025
- CAT-Translate-3.3b Q8_0: October 16, 2025
- C3TR-Adapter Q4_K_M (Gemma 2 9B): October 16, 2025

## Licenses

- CAT-Translate-1.4b and 3.3b: MIT (base sarashina2.2, MIT). Could ship in the app: yes, with the MIT notice.
- C3TR-Adapter GGUF: a merged Gemma 2 9B, so the Gemma Terms of Use and prohibited use policy apply (the adapter alone is Apache-2.0). Could ship only under the Gemma terms (pass-through of the use restrictions, notice); not the plain-license kind the app ships today.
- Qwen3.5-9B (today): Apache-2.0.

## Notes

### Hand check of the flags (cited set, 200 answers per model)

Every flagged answer was read and sorted into a real error (a number that is wrong, missing or invented, or text left in Japanese) or a check artifact (a circled or list marker, 一部 read as "one copy", 令和7・8・9 written 2025-2027, a 24-hour time written p.m., 1円 read as "one yen"). Numbers can be judged without reading the Japanese; meaning was not judged.

| Model | Flagged | Real errors | Main kinds |
|---|---|---|---|
| Qwen3.5-9B (app) | 16 | 7 | 100分の10 (10%) written "1/100" or "one-hundredth" in 5 of the 6 cited sentences that have it; "on the 6th" added to an amount (28ad40ea p1_s9); one sentence copied back in Japanese (d4000027 p6_s1) |
| CAT-Translate-1.4b | 42 | 36 | Japanese or half-Japanese answers on long sentences (15); notes, repeats and echoed Japanese (10); 令和12 to 2022 and 令和07 to 2007; 午後5時 to 16:00; "Rs" for yen; the wrong ministry |
| CAT-Translate-3.3b | 60 | 27 (plus 5 harmless "1) 2)" numbering) | Invented numbers: "10-year contract" (3), "100%" (5), "1000-word", "14-day deadline", "10-Day Suspension", "64,000,000 100 yen", "690,000 1000 yen"; two wrong days (10月6日 to October 10, 11月6日 to November 11) |
| C3TR-Adapter | 60 | 46 | Era years converted wrongly in 41 answers (令和8年 to 2023, 令和7・8・9 to 2019-2021); 690千円 to "JPY 69,000"; 100分の10 to "one-hundredth" (3); 第73条 dropped |

The app's numbers check (`numbers_match`) only looks one way: a number in the Japanese missing from the English. It flags Qwen's "1/100" (the 10 is missing), but it cannot flag a number the model added, so CAT-3.3b's invented "10-year contract" would show in the app with no warning.

### Two findings about the shipped app (not fixed here)

- Qwen writes 100分の10 as "1/100" (5 of 6 cited cases: 53320d90 p7_s2, a697e69a h_s35, a11d233c h_s46, 081d2756 p2_s32, 8869632b p6_s31). The app's numbers check does mark these as numbers that differ, so the user sees a warning, but the English is wrong on a standard bid clause (the 10% consumption tax added to the bid price).
- The app's numbers check reads ２１，２００千円 as 21 and 200千, so it marks Qwen's correct "21,200 thousand yen" as numbers that differ. A false warning, not a wrong translation.

### What was run

- Downloads (outside the repo, `~/Coding/Etc/shiori-bakeoff-models/`): CAT-Translate-1.4b safetensors 2.8 GB, CAT-Translate-3.3b safetensors 6.7 GB, C3TR-Adapter-Q4_k_m.gguf 5.8 GB (the card's own example uses the larger f16.Q4_k_m file, 6.8 GB; the plain Q4_K_M is closer in size to the app's Qwen file).
- Conversion: llama.cpp `convert_hf_to_gguf.py` at tag b12651 (the app's llama.cpp build), torch 2.11.0, transformers 4.57.6, `--outtype q8_0`. Both CAT models converted on the first real run with no error; the only warnings were "Unknown RoPE type: default" and "No handler for special token type cls". The chat template, `add_bos_token = False` and BOS/EOS ids were carried into the GGUF. Both load in llama-server b12651 and stop at their end token. (A first attempt failed with `ModuleNotFoundError: conversion` only because the script was started with `python -I`, which hides its own package; not a converter problem.) The CAT models are Q8_0, not Q4_K_M: a smaller quant would make them faster still and somewhat worse.
- Prompts: CAT, the card's user message "Translate the following Japanese text into English." plus the text, through the sarashina2.2 template (`<|user|>...</s><|assistant|>`). C3TR, the card's system paragraph and its `<start_of_turn>### Instruction: / ### Input: / <end_of_turn> <start_of_turn>### Response:` template, no hint lines. Temperature 0, repeat penalty 1.0, at most 512 tokens, the model's own end token only.
- Speed: Metal over 221 sentences, CPU-only (`-ngl 0 --device none`) over the first 30. All timed runs ran one after another with nothing else on the machine (downloads finished first). MacBook Air M4 only; no Windows 16 GB numbers.
- Context: Qwen at the app's 16384, candidates at 4096. Qwen's memory is what the app uses today; a candidate added as a translator would run next to the extraction model unless the app swapped models.

### Limits

- chrF rests on 21 sentences of one document, against Gemini's silver lines, and none of them is a cited sentence. A difference of one point (65.0 against 64.2) means nothing at n=21.
- One run per model at temperature 0. No native reader looked at any of it, so wording quality beyond numbers is not judged.
- The candidates did not get the app's glossary, date or name rules. With them they might do better on names and dates; that would be a prompt test, not this bake-off.

### Recommendation

None of the three is worth a dev-set trial in the app. CAT-Translate-3.3b is the only one close to Qwen on chrF, and it is 2.2 times faster on Metal, 3.7 times faster on CPU and uses less memory, but it adds numbers that are not in the Japanese in 27 of 200 answers, including two wrong dates, and the app's numbers check cannot catch an added number. For a tool whose rule is "not found is better than a wrong answer", that is worse than Qwen's 7 of 200. C3TR gets the era year wrong in 41 of 200 answers, and CAT-1.4b answers in Japanese on long sentences. CAT-3.3b would be worth a second look only with a two-way numbers check in front of it.

## P-024: before and after the translate.py fixes (Qwen, Metal)

Date 2026-12-12. Same 200 cited sentences and 21 reference sentences, same llama-server build and app flags; only `core/shiori_core/translate.py` changed (D-136). The P-023 answers are kept in `data/cache/translate_bakeoff/qwen35_9b_metal_p023.json`; the tables above are still the P-023 run. Counts come from `uv run python -m eval.translate_bakeoff recheck qwen35_9b_metal_p023 qwen35_9b_metal cat_3_3b_metal`, which runs the app's new check on the cached answers.

What changed: 100分のN is sent to the model as N% (the Japanese shown in the app is unchanged); the numbers check reads ２１，２００千円 as one number; and the check now also flags a number in the English the Japanese does not account for, a fraction written the wrong way round, and kana or kanji left in the answer. All of these show the existing "numbers differ, check the Japanese" note.

| | Before (P-023) | After (P-024) |
|---|---|---|
| 100分の10 written as 10% (6 cited sentences) | 1 of 6 ("1/100" or "one-hundredth" in 5) | 6 of 6 |
| 110分の100 written 100/110 (10 cited sentences) | 8 of 10 ("one-hundredth" in a11d233c h_s46 and 081d2756 p2_s32, both also 100分の10 sentences) | 10 of 10 |
| Correct line warned for a comma number (53320d90 p1_s12, ２１，２００千円) | yes | no |
| Lines the app's check warns on (cited, 200) | 15 (the shipped one-way check) | 3 |
| Real errors warned | 5 of 7 (missed: 28ad40ea p1_s9 "on the 6th", d4000027 p6_s1 left in Japanese) | 2 of 2 (the same two lines: the model still makes both errors) |
| Correct lines warned (false warnings) | 10 (comma numbers, １部/１階 as words, 令和07, 17時 as p.m., ...) | 1 (4b0b9d82 h_s26: 1件当たり written "per item", so the 1 is missing) |
| Errors | 0 | 0 |

The new check on the old answers (does it catch what P-023 found by hand):

- Qwen P-023 answers: it flags 8 of 200. All 7 hand-confirmed errors are among them (the five 100分の10 lines, 28ad40ea p1_s9, d4000027 p6_s1); the 8th is the 4b0b9d82 h_s26 false warning.
- CAT-3.3b answers: it flags 51 of 200. Every line the P-023 flags marked with a number or Japanese flag is still flagged except 8 that were check artifacts: ⑨ ⑩ ⑫ list markers (3), "One copy" and "First Floor" for １部 and １階, "ten percent", "one yen" for １円 (563042df h_s35), and 14時 written "2:00 p.m.". It also now flags 08558fc7 h_s34, where CAT-3.3b writes 110分100 as "110/100" (the wrong way round), which P-023 flagged only for "one yen". The invented numbers ("10-year contract" 3 times, "100%" 5 times, "1000-word", "14-day deadline", "10-Day Suspension", "64,000,000 100 yen", "690,000 1000 yen") and the two wrong days are all flagged.

Limits: one run at temperature 0; numbers only, not meaning. Kanji numerals (三年) and a wrong word with the right numbers still pass. Seconds per sentence on this run were 6.26 mean / 3.50 median against 3.81 / 2.98 in P-023, one run each on the same machine; the prompt changed only in the 100分のN sentences, so this looks like machine load rather than the change, but it was not re-measured.
