# Frozen hybrid extractor (dev_p053_hybrid)

A hold-out score is tied to this version only if every hash below still matches. **Not a generalization number.** The prompts, the retrieval window and the examples were tuned on the same dev documents this is scored on (the prompt examples now come from unlabeled dev documents, not from the 9). The labels are model-reviewed silver labels (D-41), and Qwen3.5-9B itself was one of the two labelers that made the candidates they were reviewed from (D-50), so every score here is optimistic.

## Files

`eval/hybrid.py` is the harness (calls, diagnostic, this record); the extraction itself is llm.py, rules.py, fields.py and value_normalize.py. llm.py, rules.py and fields.py were not edited between the scored run and this record; hybrid.py gained this command after the run.

| file | git blob id (`git hash-object`) | SHA-256 |
| --- | --- | --- |
| `core/shiori_core/extract/llm.py` | `2dc31a23e22d6385ffa265ab06373732aa3ac870` | `d9309f4543ac316489d087bf65bb1856145ae7852c5cb21a079b243d7236dbf3` |
| `core/shiori_core/extract/rules.py` | `99ddcb4baa8048b5f9093917250c2133ddfcd6d6` | `0b2546b7427165b42b80305aa6b28e3491ff5ae870c8f176d255967a85a66226` |
| `core/shiori_core/fields.py` | `1838cebc2857a6dbd00760acb15d72a7c08bab05` | `aebc733d66b9e838c03c922546acead4ce735f77f1e3cdb8e8ba74cfb802162e` |
| `core/shiori_core/value_normalize.py` | `71d8e4eb0caa6430ec3b7dc0913f79a3c950dfea` | `522e558991a9070fad5fb2ad1c807cf5464e42cb5f5a54c5baeb3a69c89fc675` |
| `eval/hybrid.py` | `290d287963c7d9cb605419b6671800b03b110672` | `d08577e0f06cbc531847031ed2abf1eb3e14c572f0f96f74c820b0ed99a80843` |

## Prompts as sent (no sentences) and schemas

| field | prompt SHA-256 | schema SHA-256 |
| --- | --- | --- |
| system message | `a42e4e35f6ee720c57404a7b1922bffaa020c3378c842e2f2de1de1217f5aee2` | |
| eligibility | `09b0a08cc2ba7ee59cf33fc17ed311e819f599ac2e82cbc52e91508d96f0b542` | `90cc0da4aefd996a314d6d6805666d8fa836633d22baeb38c266e138c0cf9bc7` |
| deadlines | `6d036cff5991af90b24038d0d667e6b8471b539bb6e2432cb440e0104d69df93` | `d797dd92869f962c7e9e567d746ac3dbc369f39f994d48e4b441c180860fa791` |
| required_documents | `27aef950842ed529df0fe8039159d1078a51ea01fdc7227104be59e1431c3cc8` | `3b1de9f5c040ff9722db13a2acc8597680cc5c7c143ce4ebdc384798b457781c` |

## Settings

- retrieval: window 3 sentences, budget 7000 characters, extra cues {'required_documents': 'deadlines'}, heading cues {'issuer_org': ('問合せ先', '提出先', '提出場所', '申込先'), 'eligibility': ('資格', '応募条件'), 'deadlines': ('スケジュール', '日程', '日時', '実施日', '通知', '入札者に要求される事項', '電子調達'), 'required_documents': ('書類', '入札方法', '入札者に要求される事項', '申込', '応募要領', '提出', '誓約書')}
- call: max 4096 tokens, timeout 300 s, one retry, temperature 0, schema bounds 40 items and 8 citations
- model: `Qwen3.5-9B-Q4_K_M.gguf`, 5680522464 bytes, SHA-256 `03b74727a860a56338e042c4420bb3f04b2fec5734175f4cb9fa853daf52b7e8`; context 16384
- llama-server: version: 1.0.0-dev (build 12651, commit f5e6915c2)
- score this freeze belongs to: `eval/reports/hybrid_dev_p053_hybrid.md` and `eval/reports/hybrid_diagnostic_dev_p053_hybrid.md`
