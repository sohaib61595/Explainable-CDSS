# Data Card: `triage_acuity` — Emergency Department Acuity Triage (Yale-New Haven ED, Hong et al. 2018)

See canonical card [`data_cards/ed_triage.md`](ed_triage.md) for full provenance, MNAR audit, and cross-site metrics.

- **Runtime Key:** `triage_acuity` (canonical alias: `ed_triage`)
- **Raw File:** `datasets/Yale_ED_Triage_Hong2018.parquet` (`64,801,521` B; SHA-256 `3c02a367a2b74af11d5cf1ad11ab552ef6d31b16a1b2272ea6704bc674d5fada`)
- **Source & License:** Hong et al. (2018), *PLoS ONE* 13(7): e0201016, DOI `10.1371/journal.pone.0201016`, **CC BY 4.0** (US hospital data — NOT Pakistani primary care, NOT synthetic).
- **Deployed Training Cohort:** `270,814` complete-6-vitals adult ED visits (`68,466` ESI 1–2 positives, `25.28%`).
- **Deployed Model:** `LightGBM` (`5-fold CV AUC = 0.7442`, `gap = +0.0050`, `LL = 0.4839 ×1.01`, `ECE = 0.0116`, `Slope = 1.092`, `Shuffled AUC = 0.4957`, `Surrogate Fidelity = 0.9341 VERIFIED`).
- **Features (`13`):** `age`, `sex`, `temperature` (°F), `heartrate`, `resprate`, `o2sat`, `sbp`, `dbp`, `cc_chest_pain`, `cc_dyspnea`, `cc_abd_pain`, `cc_altered_mental`, `cc_trauma` (no numeric pain score; no post-triage leakage).
