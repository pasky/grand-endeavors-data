# The task-horizon driver refitted to the 2026-12-11 frontier (2026-12-16)

Owner request (2026-12-16): refit the task-horizon driver (data drivers.yaml) to the current frontier,
add a METR gap series from its 2026-11-20 update, rewrite the KPI explainer where it says METR stopped.

Script: fit.py (ledger as of 2026-12-16, Epoch's ECI of 2026-12-15 in inputs/); output: output.txt;
metr2_models.csv: METR's 2026-suite 80% horizons per model with their ECI (the ECI chart reads it).

## What changed in the driver
- **Anchors** (in force 2026-12-11; was 2026-09-22): software 20.907 h (GPT-6.3 Astra, ECI 174.91;
  was 9.000 h), remote work 1.540 h (Claude Fable 5.2, RLI 41.25%; was 0.404 h), anchor year 2026.944.
- **Doubling times** (same fit and windows' starts): software 3.484 months (was 3.605), p10 2.56;
  remote work 2.378 (was 2.550), p10 1.74; p90 unchanged (6.365, METR's long-run rate, assumed).
- **Software conversion error** 0.72 doublings (was 0.71): the calibration's prediction error at
  ECI 174.91 is 0.552, further beyond the top calibration pair (17.2 points, was 11.3), and the
  slope-form allowance is now measured: METR's 2026 suite (TH1.1 + TH2 verifiable, 8 models beyond the
  top pair, to ECI 168.35) gives a gap slope of +0.017 +- 0.027 doublings per ECI point, so 0.027 per
  point replaces the assumed 0.043. Kept assumed, the error would have grown to 0.92.
- **50/80 software ratio** 5.722 at ECI 174.91 (was 5.654 at 169.07).
- **Tripwire** gains horizon-80-gap-metr-th2-v2 (registered and collected 2026-12-16: -0.03 doublings
  in 2026-09 and 2026-10, -0.13 in 2026-11, no row once METR's models left the 5-point window; it
  resumes at METR's next update, a reviewed change of the collector's METR2_URL).
- Not moved: the pace spread (no acceleration in the released ECI frontier, 18.5 -> 18.4 points per
  year around 2025-10-07, nor on METR's MCI; Anthropic's 2026-12-10 AECI 2.17x is about internal models).

## Findings for the assessment stage (audit_correction 2026-12-16-task-horizon-refit)
- **milestone:the-linux-kernel-patch, milestone:the-nature-author, milestone:the-10m-solopreneur**:
  recompute the ETA from the current driver draws (`ledger.py driver-draws task-horizon`): software
  anchor 9.000 -> 20.907 h, remote 0.404 -> 1.540 h (the blend at the anchor 1.9 -> 5.7 h), anchor
  2026-09-22 -> 2026-12-11, doubling p50 3.605 -> 3.484 (software) and 2.550 -> 2.378 (remote),
  software conversion sd 0.71 -> 0.72, 50/80 ratio 5.654 -> 5.722; attribute each move (rule 7).
- **kpi**: assessed on horizon-80-blended-v2 since audit 2026-11-06-eci-bayesian (its finding still
  applies if the last KPI record was made on horizon-80-blended).
