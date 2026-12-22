# The joint ECI -> METR calibration (2026-12-20)

Owner decision (2026-12-20): use METR's 2026 suite for the calibration, not only as a check; apply
it in place ("no legacy": the -v2 ids keep their names and every held date is re-stated with the
new line; no -v3 ids). Script: fit.py; output: output.txt; ECI of 2026-12-20 in inputs/.

## The fit
One OLS slope over METR's two suites, a level per suite, the conversion on the TH1.1 file's level
(its human times are measured; the 2026 suite's mostly researcher-estimated): 20 TH1.1 pairs + 15
models of the 2026 suite (TH1.1 + TH2 verifiable logistic fits). At 80%: log2(minutes) = -25.720079
+ 0.205392 ECI (4.869 ECI points per doubling), the 2026 suite 0.078 doublings lower, R^2 0.980,
residual sd 0.42; at 50%: -23.698651 + 0.208191 ECI (4.803), -0.146. Lab residuals are small in both
suites (Anthropic +0.05 / +0.04, OpenAI -0.05 / -0.05 doublings).

## What changed
- At today's frontier (GPT-6.3 Astra, ECI 174.70 on the 2026-12-20 vintage) the software horizon is
  19.09 h; the second calibration gave 20.28 h (-0.09 doublings), the TH1.1 file alone on this
  vintage 20.02 h, the first calibration 26.75 h. The KPI: 5.42 h (was 5.67 h on 2026-12-15's line
  and vintage).
- METR's measurements now reach ECI 169.14 (was 157.67 for the TH1.1 pairs), so the extrapolation to
  the frontier is 5.56 points instead of 17. The driver's software conversion error: 0.54 doublings
  = sqrt(0.481^2 + 0.239^2) (the joint fit's prediction se at ECI 174.70, plus the owner's assumed
  0.043 per point slope allowance over the 5.56 points beyond METR's data); was 0.92.
- Driver refit (data drivers.yaml, same method as audit 2026-12-16-task-horizon-refit): anchors in
  force 2026-12-11, software 19.094 h, remote 1.540 h; doubling p50/p10 software 3.502 / 2.57,
  remote 2.380 / 1.75; 50/80 software ratio 5.698.
- Both METR gap series are in-sample now; SWE-Marathon is the only check on models the line was not
  fitted on until METR's next update (read its gap before refitting on it; TODO.md).
- Epoch's 2026-12-20 vintage also removed GPT-5.4 from the April-May 2026 frontier window of the
  TH1.1 gap: its rows for 2026-04 and 2026-05 were withdrawn by hand (the collector's rule), and the
  collector now ignores withdrawn values when it checks held dates.

## Findings for the assessment stage (audit_correction 2026-12-20-joint-calibration)
- **kpi** (horizon-80-blended-v2, re-stated): 5.4 h (2026-12-11), doubling every 2.7 months since
  2025-06; re-assess on the re-stated series (it supersedes audit 2026-12-16's KPI finding).
- **milestone:the-linux-kernel-patch, milestone:the-nature-author, milestone:the-10m-solopreneur**:
  recompute the ETA from the current driver draws; against the 2026-12-16 driver: software anchor
  20.907 -> 19.094 h, conversion sd 0.92 -> 0.54, doubling p50 3.484 -> 3.502, 50/80 ratio 5.722 ->
  5.698 (and against the 2026-11-06 driver, audit 2026-12-16-task-horizon-refit's moves); attribute
  each move (rule 7).
