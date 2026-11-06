# Epoch's Bayesian ECI, the second ECI calibration, and the acceleration claims (2026-11-06)

Owner question (2026-11-06): check SemiAnalysis's new GDPx benchmark next to ECI, then Epoch's
switch of ECI to a Bayesian method (2026-11-04) and the METR thread on AI R&D acceleration at
Anthropic (2026-11-05, with the Scott Alexander / Bayesian replies on whether Opus 5.5 is above
trend). What do they mean for the robots-software KPI, and what should change?

Script: analysis.py (inputs/: Epoch's eci_scores.csv of 2026-11-03, the last frequentist vintage,
and of 2026-11-05, the first Bayesian one, identical on 2026-11-06; its rli_external.csv; GDPx v1.0
results from the gdpx.semianalysis.com data bundle, updatedAt 2026-11-01). Output: output.txt.
aisi_models.csv: the 2026-10-18-aisi-cyber figure readings with the models' Bayesian ECI (the ECI
chart reads it). Ledger events: 2026-11-04-epoch-eci-bayesian-method,
2026-11-05-metr-anthropic-rd-acceleration, 2026-11-02-semianalysis-gdpx-launch,
2026-10-19-terminal-bench-4-unstated-rules.

## Findings

1. **The Bayesian ECI moved the calibration models, not the frontier** (section 1). Models at or
   above ECI 160 moved +0.24 on average (at most 1.2); the 76 models below 125 dropped 11.5. Among
   the METR/ECI calibration pairs the 2023-24 models fell (GPT-4 -3.9, GPT-4 Turbo -1.4 to -1.6,
   Claude 3 Opus -1.3) and most 2025-26 ones rose (Claude Opus 4.5 +1.6, Gemini 3.1 Pro +1.0,
   GPT-5.4 +0.7). GPT-5.3 Codex, the first calibration's top pair (4 ECI benchmarks), had already
   left the file: present 2026-10-18, gone by 2026-11-03.
2. **The first calibration no longer matches ECI's scale** (section 2). Over the same 20 pairs the
   line goes from 4.45 ECI points per doubling (2026-11-03) to 4.80 (2026-11-05; R^2 0.971, residual
   sd 0.45 doublings). At today's frontier (GPT-6 Astra, ECI 169.07) the first line gives 11.2 h, the
   refit 9.0 h: -0.32 doublings, inside the half-doubling band. The flattening is the Bayesian
   method's: Codex's departure alone had steepened the line (on the 2026-10-18 values, 4.49 with it
   -> 4.38 without, frontier 11.2 -> 13.0 h), and the frequentist drift to 2026-11-03 left it at 4.45.
3. **The KPI's pace and status reading hardly change** (section 4). On the second calibration the
   blend is 1.907 h (2026-09-22; the first: 2.130 h), doubling every 2.86 months since 2025-06
   (first half 3.04, second 2.51: still speeding up); software 3.42, remote work 2.55 unchanged.
   The first calibration applied to the restated Bayesian ECI history would have read the
   software pace at 3.38 months (driver fit) because the older frontier models dropped; the
   refit's 3.605 is close to the 3.755 the driver was fitted on.
4. **Lab effects shrank** (section 3): at 80%, Anthropic +0.04 +- 0.17 doublings off the line
   (was +0.19), OpenAI -0.05 +- 0.15 (was -0.16).
5. **Cross-checks** (section 6): SWE-Marathon's 8 models within 5 ECI points of the frontier sit
   -0.14 doublings off the second line (sd 0.58); METR's in-sample gap series now runs to 2026-05
   (GPT-5.4 stays within 5 points of the frontier through May) and ends at -0.98, one model.
   UK AISI's cyber horizons (section 9, 8 models with a Bayesian ECI; GPT-5.3 Codex has none now)
   double every 4.7 ECI points (6.0 without GPT-5.5) against the conversion's 4.8, level -0.78.
6. **No acceleration in the released ECI frontier** (section 7). METR's AECI (Anthropic's version of
   ECI on Anthropic's own benchmarks, internal models dated by internal availability) shows Anthropic
   at 1.9x its pre-October-2025 rate (1.4x with all developers). On Epoch's public ECI, by release
   date, the all-lab frontier rose 18.3 points per year before 2025-10-07 and 17.4 after (17.6 /
   17.5 on the older method); Anthropic's released models 13.9 -> 19.8 (1.4x), catching up to that
   frontier rather than outrunning it. This is the answer to the "is Opus 5.5 above trend" question:
   above Anthropic's own old trend, on the all-lab one. The acceleration METR reports is in
   unreleased models; it would reach this KPI as a jump when they are released.
7. **GDPx agrees with ECI's ranking but cannot feed the KPI** (section 8). On the 17 models both
   score, Spearman 0.92 (0.98 without cyber, biology and alignment, where safety classifiers cut
   some models' scores). A model's odds of success double every 8.0 ECI points (5.9 without those
   domains; METR's logistic at the conversion's slope implies 5.5 on a fixed task set). It is one
   snapshot (models released 2026-07..10), has no task lengths in hours, and Epoch does not use it
   (ECI uses GDPval), so it is independent of ECI but gives neither a horizon nor a pace yet. The
   4 models it shares with RLI rank the same on both.
8. **Terminal-Bench 4.0 understates capability** (event 2026-10-19-terminal-bench-4-unstated-rules):
   41 of 65 reviewed tasks grade rules the instructions never state; on a fixed port Claude Sonnet
   5.5 passes 89% vs 63% on the original. Its frontier rate (64.85% 2026-09-22) is held down by
   grading flaws (and in places inflated by reward hacking the review also found), so a stall in it
   is weak evidence of a stall in capability.

## Decision (owner, 2026-11-06: "prep a comprehensive update")

- **Refit the ECI -> METR calibration on the Bayesian ECI as new ids** (the collector's rule: a
  changed conversion is a new id): horizon-{50,80}-software-eci-v2, horizon-{50,80}-blended-v2,
  horizon-80-gap-swe-marathon-v2, horizon-80-gap-metr-v2 (fitted 2026-11-06, 20 pairs; p80
  -26.127306 + 0.208222 ECI, p50 -24.130195 + 0.211192 ECI). The KPI is horizon-80-blended-v2,
  required from 2026-W44; the first calibration's ids are retired after 2026-W44 and no longer
  collected (their rows stay). The RLI series do not depend on the calibration and keep their ids.
  (Periods are weeks at the finest, so as-of views of 2026-11-02..05 headline the -v2 KPI before
  its rows were known; earlier ones show the first calibration's, later ones the -v2 values.)
- **Task-horizon driver refitted on the -v2 series** (data drivers.yaml): software anchor 9.000 h
  (GPT-6 Astra, ECI 169.07; was 7.930 h, Opus 5.5 at 166.82 on the first calibration and the
  older ECI), software conversion error sd 0.71 = sqrt(0.521^2 + 0.484^2) (was 0.70), software
  doubling p50 3.605 / p10 2.64 months (was 3.755 / 2.75), 50/80 software ratio 5.654 (was 5.756),
  tripwire on the -v2 gap series. Remote side, p90 and the anchor date unchanged. The pace spread
  is not moved for METR's acceleration claim (finding 6: none in released models; TODO.md item).
- GDPx: recorded (event, source list), not collected (TODO.md item). Terminal-Bench 4.0: caveat in
  the explainer, the collector and the driver text (TODO.md item).

## Findings for the assessment stage (each target, audit_correction 2026-11-06-eci-bayesian)

- **kpi**: the assessed metric is now horizon-80-blended-v2 (metrics/kpi-assessment.csv). Re-assess
  on it: level 1.9 h (2026-09-22; the 2026-10-18 label's ~1.8 h was on the first calibration and
  the older ECI), doubling every 2.86 months over the window, halves 3.04 -> 2.51 (section 4); the
  status rule is unchanged. Cite events 2026-11-04-epoch-eci-bayesian-method and
  2026-11-05-metr-anthropic-rd-acceleration as context, not as KPI evidence (the latter is about
  unreleased models on another index).
- **milestone:the-linux-kernel-patch, milestone:the-nature-author, milestone:the-10m-solopreneur**
  (task-horizon in used_by): recompute the ETA from the current driver draws (`ledger.py
  driver-draws task-horizon`): the software anchor rose 7.93 -> 9.00 h, its median doubling time
  fell 3.755 -> 3.605 months (p10 2.75 -> 2.64), the 50/80 software ratio 5.756 -> 5.654; state the
  new p10/p50/p90 and attribute each move to these inputs (rule 7). METR's acceleration claim is
  not a driver input (decision above); a milestone may discuss it in its cruxes.
