#!/usr/bin/env python3
"""METR's Q4 2026 capability update (2026-11-20) against the robots-software KPI: the METR Capability
Index (MCI) vs Epoch's ECI, MCI's frontier pace around 2025-10-07, and METR's new measured time
horizons vs the second ECI -> METR conversion (robots_software.py ECI_CAL, the -v2 ids).

  uv run data/ledger/audits/2026-11-21-metr-q4-update/analysis.py > .../output.txt   (repo root)

Inputs (inputs/, figure data of https://metr.org/blog/2026-11-20-q4-2026-capability-update/):
  mci_fig12.json                       Figure 12: MCI per model (release date, 95%/80% CIs) and
                                       METR's frontier trend (.../e401db69f8d499a7.json)
  th_combined_fig10.json               Figure 10: 50% horizons on TH1.1 + TH2 (.../cad6b5d98261f80c.json)
  logistics_th1_1_th2_verifiable.json  Appendix B: per-model logistic fits on TH1.1 + TH2 verifiable
                                       (.../38489df50654d5c6.json, trimmed to the fits)
  logistics_th1_1.json                 Appendix B: the same on TH1.1 alone (.../6b6922147515247a.json)
  eci_scores_2026-11-20.csv            Epoch's ECI (Bayesian method) of 2026-11-20
A logistic fit gives P(success) = sigma(intercept + slope * ln(minutes)); its q-horizon is
exp((logit(q) - intercept) / slope), logit(0.8) = ln 4.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import math
import os
import statistics as st
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "gather", "collectors"))
import robots_software as rs  # noqa: E402

CAL = rs.ECI_CAL   # the second calibration: log2(minutes) = a + b ECI
TOP_PAIR = 157.82  # its top calibration model (GPT-5.4, 2026-11-05 vintage)
BREAK = "2025-10-07"   # the break METR's 2026-11-05 AECI assessment fitted
ALIAS = {"Claude 3.5 Sonnet (Old)": "Claude 3.5 Sonnet", "Claude 3.5 Sonnet (New)": "Claude 3.5 Sonnet (October 2024)",
         "3.5 Sonnet (Old)": "Claude 3.5 Sonnet", "3.5 Sonnet (New)": "Claude 3.5 Sonnet (October 2024)",
         "GPT-4 Turbo": "GPT-4 Turbo (Apr 2024)", "GPT-4o": "GPT-4o (May 2024)", "3.7 Sonnet": "Claude 3.7 Sonnet"}


def load(name):
    with open(os.path.join(HERE, "inputs", name), encoding="utf-8") as f:
        return json.load(f)


def table(d, name):
    return [r for p in d["panels"] for t in p["tables"] if t["name"] == name for r in t["rows"]]


def fit(pts):
    n = len(pts)
    mx, my = sum(x for x, _ in pts) / n, sum(y for _, y in pts) / n
    sxx = sum((x - mx) ** 2 for x, _ in pts)
    b = sum((x - mx) * (y - my) for x, y in pts) / sxx
    a = my - b * mx
    res = [y - a - b * x for x, y in pts]
    return a, b, 1 - sum(r * r for r in res) / sum((y - my) ** 2 for _, y in pts), math.sqrt(sum(r * r for r in res) / (n - 2))


def yr(s):
    d = dt.date.fromisoformat(s)
    return d.year + (d.timetuple().tm_yday - .5) / (366 if d.year % 4 == 0 else 365)


def main() -> None:
    with open(os.path.join(HERE, "inputs", "eci_scores_2026-11-20.csv"), encoding="utf-8-sig") as f:
        eci = {r["Model"]: float(r["eci"]) for r in csv.DictReader(f) if r["eci"].strip()}

    def E(m):
        for k in (ALIAS.get(m), m, "Claude " + m):
            if k and k in eci:
                return eci[k]
        return None

    mci = table(load("mci_fig12.json"), "models")
    print("== 1. MCI against ECI (models METR scored that have an ECI score)")
    pts = [(m["model"], m["released"], E(m["model"]), m["mci"], m["frontier"]) for m in mci]
    print("  no ECI score:", [p[0] for p in pts if p[2] is None])
    have = [p for p in pts if p[2] is not None]
    a, b, r2, sd = fit([(e, v) for _, _, e, v, _ in have])
    print(f"  MCI = {a:.1f} + {b:.2f} x ECI over {len(have)} models: R^2 {r2:.3f}, residual sd {sd:.1f} MCI = {sd / b:.2f} ECI points")
    xs = [e for *_, e, _, _ in [(p[0], p[1], p[2], p[3], p[4]) for p in have]]
    ranks = lambda v: [sorted(v).index(x) for x in v]
    rx, ry = ranks([p[2] for p in have]), ranks([p[3] for p in have])
    mrx, mry = st.mean(rx), st.mean(ry)
    rho = sum((u - mrx) * (w - mry) for u, w in zip(rx, ry)) / math.sqrt(sum((u - mrx) ** 2 for u in rx) * sum((w - mry) ** 2 for w in ry))
    print(f"  Spearman {rho:.3f}")
    for m, d, e, v, fr in have:
        print(f"    {m:30s} {d} {'F' if fr else ' '} ECI {e:7.2f}  MCI {v:7.1f}  residual {(v - a - b * e) / b:+5.2f} ECI points")
    _ = xs

    print(f"\n== 2. Frontier pace before / after {BREAK} (OLS on release date, METR's frontier flags)")
    fr = [m for m in mci if m["frontier"]]
    for lab, key in (("MCI", lambda m: m["mci"]), ("ECI of the same models", lambda m: E(m["model"]))):
        out = []
        for lo, hi in (("2024-05-01", BREAK), (BREAK, "2027-01-01")):
            s = [(yr(m["released"]), key(m)) for m in fr if lo <= m["released"] < hi and key(m) is not None]
            out.append((fit(s)[1], len(s)))
        print(f"  {lab:24s} before {out[0][0]:6.1f}/yr (n={out[0][1]:2d})  after {out[1][0]:6.1f}/yr (n={out[1][1]:2d})"
              f"  ratio {out[1][0] / out[0][0]:.2f}")
    tr = table(load("mci_fig12.json"), "frontier trends")[0]
    print(f"  METR's own frontier trend {tr['from']}..{tr['to']}: {tr['mci_points_per_month']:.1f} MCI points per month "
          f"[{tr['mci_points_per_month_low_95']:.1f}-{tr['mci_points_per_month_high_95']:.1f}]")

    print("\n== 3. METR's measured horizons against the ECI conversion (gap = log2(measured / converted), doublings)")
    conv = lambda e, q: 2 ** (CAL[q][0] + CAL[q][1] * e)   # minutes
    th = table(load("th_combined_fig10.json"), "models")
    tt = table(load("th_combined_fig10.json"), "frontier trends")[0]
    print(f"  TH1.1 + TH2 (all 36 new tasks), 50% horizons; METR's frontier trend {tt['from']}..{tt['to']}: "
          f"{tt['doubling_months']:.2f} months per doubling [{tt['doubling_months_low_95']:.2f}-{tt['doubling_months_high_95']:.2f}]")
    rows = [(r["model"], E(r["model"]), r["horizon_minutes"]) for r in th]
    for m, e, h in rows:
        print(f"    {m:20s} ECI {e:7.2f}  METR {h / 60:6.2f} h  converted {conv(e, 'p50') / 60:6.2f} h  gap {math.log2(h / conv(e, 'p50')):+.2f}")
    g = [(e, math.log2(h / conv(e, "p50"))) for _, e, h in rows]
    _, bb, r2b, _ = fit([(e, math.log2(h)) for _, e, h in rows])
    print(f"    slope {bb:.3f} doublings per ECI point (the conversion: {CAL['p50'][1]:.3f}), R^2 {r2b:.3f}; mean gap {st.mean(x for _, x in g):+.2f}; "
          f"beyond the top calibration pair ({TOP_PAIR}): {st.mean(x for e, x in g if e > TOP_PAIR):+.2f} over {sum(e > TOP_PAIR for e, _ in g)} models")
    for name, lab in (("logistics_th1_1_th2_verifiable.json", "TH1.1 + TH2 verifiable (logistic fits, 50% and 80%)"),
                      ("logistics_th1_1.json", "TH1.1 alone (logistic fits; the frontier saturates it: 'in range' false)")):
        fits = table(load(name), "logistic fits")
        print(f"  {lab}")
        P = {"p50": [], "p80": []}
        for r in fits:
            e = E(r["model"])
            if e is None:
                continue
            b0, b1 = r["logit_intercept"], r["logit_slope_per_ln_minute"]
            h = {"p50": math.exp(-b0 / b1), "p80": math.exp((math.log(4) - b0) / b1)}
            for q in P:
                P[q].append((e, h[q], r["horizon_within_task_range"]))
            print(f"    {r['model']:18s} ECI {e:7.2f}  h50 {h['p50'] / 60:8.2f} h (gap {math.log2(h['p50'] / conv(e, 'p50')):+.2f})"
                  f"  h80 {h['p80'] / 60:6.2f} h (gap {math.log2(h['p80'] / conv(e, 'p80')):+.2f})  in range {r['horizon_within_task_range']}")
        for q in P:
            ok = [(e, h) for e, h, inr in P[q] if inr]
            if len(ok) < 3:
                continue
            _, bq, r2q, _ = fit([(e, math.log2(h)) for e, h in ok])
            gaps = [(e, math.log2(h / conv(e, q))) for e, h in ok]
            beyond = [x for e, x in gaps if e > TOP_PAIR]
            print(f"    {q}, {len(ok)} fits in task range: slope {bq:.3f} doublings per ECI point (the conversion: {CAL[q][1]:.3f}), "
                  f"R^2 {r2q:.3f}; mean gap {st.mean(x for _, x in gaps):+.2f}"
                  + (f"; beyond {TOP_PAIR}: {st.mean(beyond):+.2f} over {len(beyond)} (sd {st.stdev(beyond):.2f})" if len(beyond) > 1 else ""))


if __name__ == "__main__":
    main()
