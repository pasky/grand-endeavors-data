# METR's Q4 2026 capability update: the MCI and the new time horizons vs the ECI conversion (2026-11-21)

Owner question (2026-11-21): METR is back (its 2026-11-20 capability update, "Time Horizons 2.0"):
check its METR Capability Index (MCI) against ECI, and what the new horizons mean for the KPI.

Script: analysis.py; output: output.txt. Inputs (inputs/): the figure data of
https://metr.org/blog/2026-11-20-q4-2026-capability-update/ (Figure 12 MCI, Figure 10 combined
horizons, the Appendix B logistic fits on TH1.1 + TH2 verifiable and on TH1.1, the last two trimmed
to the fits) and Epoch's ECI of 2026-11-20. METR publishes no data file for TH2 (the time-horizons
page still says it is not updated; its YAML is TH1.1's): the figure JSON is the data. Ledger event:
2026-11-20-metr-q4-capability-update.

## What METR published

A new suite (TH2: 36 tasks in 12 families, verifiable and hard-to-verify / judgment, human
(score, time) thresholds mostly researcher-estimated: baselines set 9% of the time estimates) run
with TH1.1 and MirrorCode on 15 public models up to Claude Opus 5.5 and GPT-6 Astra (not Claude
Fable 5.2 or GPT-6.2 Astra, released 2026-11-09 / 11-17). On TH1.1 + TH2 the frontier 50% horizon
doubles every 3.61 months (95% CI 2.08-4.94; GPT-6 Astra 40.3 h, Opus 5.5 39.0 h, wide CIs); on the
verifiable TH2 subset alone 1.65 months, which METR does not read as an acceleration (less diverse
tasks, a short date range). The MCI is an IRT index over METR's own tasks (anchored GPT-4o = 0,
Claude Opus 4.6 = 633), "very similar in spirit" to ECI.

## Findings

1. **MCI and ECI agree** (section 1). Over the 27 models both score, MCI is linear in ECI (R^2 0.986,
   Spearman 0.995): 21.1 MCI points per ECI point, residual sd 1.65 ECI points. The frontier sits on
   the line (Fable 5.1 +0.3, Opus 5.5 -0.6, GPT-6 Astra -1.0 ECI points). Built from different tasks
   (METR's own vs public benchmarks), the two indices see the same capability order and spacing, so
   the ECI frontier the KPI reads is not a public-benchmark artefact.
2. **No acceleration in the released frontier, on MCI either** (section 2). METR's frontier models
   gain 393 MCI points per year before 2025-10-07 and 420 after (1.07x); ECI on the same models 18.6
   and 19.1 (1.02x). METR's own reading: "moderate evidence against a general deceleration ... weak to
   moderate evidence against a general acceleration" over public models, with developer-specific
   slope changes that are sensitive to method. This matches audit 2026-11-06-eci-bayesian finding 6.
3. **The conversion's slope holds beyond its calibration range** (section 3), the first measured
   check of the extrapolated part since METR stopped. On TH1.1 + TH2 verifiable (15 per-model logistic
   fits, all inside the task range) 80% horizons rise 0.200 doublings per ECI point against the
   conversion's 0.208 (50%: 0.203 vs 0.211); on the full TH1.1 + TH2 50% horizons, 0.203. The level
   sits a little below the line: at 80% -0.15 doublings on average, -0.26 (sd 0.24) over the 9 models
   above the top calibration pair (GPT-6 Astra 7.2 h measured vs 9.2 h converted, Opus 5.5 7.1 vs
   8.5, Fable 5.1 7.0 vs 6.7); the full suite's 50% horizons -0.46 beyond it (the judgment tasks are
   harder for a given time). All inside the conversion's ±0.45-doubling band.
4. **"METR-equivalent" hours depend on METR's method version.** METR's new fits on TH1.1 alone give
   longer horizons than the TH1.1 file the conversion was fitted on (+0.46 doublings at 80% over the
   models in range; the frontier saturates TH1.1, so its fits run past the 30 h tasks). The harder
   TH2 tasks bring it back to about the line. The conversion stays on the TH1.1 file's scale; METR's
   new numbers check its slope and give a level offset, not a replacement scale.
5. **Judgment lags.** On TH2's hard-to-verify and judgment tasks agents do worse than experts, and
   models do worse on tasks METR estimates costlier to build as RL environments, at the same length.
   This bears on the challenges (reliability, agency), not on the KPI's level.

## Proposals (owner decision)

- **A METR gap series again.** horizon-80-gap-metr-v2 is in-sample and ends 2026-05. METR's TH1.1 +
  TH2 verifiable 80% horizons give an out-of-sample, at-the-frontier gap (2026-09: -0.27 over Fable
  5.1, Astra, Opus 5.5): register it (e.g. horizon-80-gap-metr-th2-v2, backfilled from this audit's
  inputs, re-read at each quarterly update like aisi-cyber), so the task-horizon tripwire has two
  frontier series again (SWE-Marathon's is the other). No collector: the figure JSON has hashed
  names and no stable endpoint.
- **The KPI explainer** says METR stopped and the line is unchecked at the frontier: rewrite the
  cross-check paragraphs (editorial review), and the TODO item "Nothing measures task horizons at the
  frontier".
- **No recalibration.** The slope agrees and the level offset is within the band; refitting on a new
  suite with mostly estimated human times would change what the hours mean for no measured gain.
