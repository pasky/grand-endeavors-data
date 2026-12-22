#!/usr/bin/env python3
"""The joint ECI -> METR calibration (owner 2026-12-20: use METR's 2026 suite for the calibration, in
place, no new ids) and the task-horizon driver on it.

  uv run data/ledger/audits/2026-12-20-joint-calibration/fit.py > .../output.txt   (repo root)

Inputs: Epoch's ECI of 2026-12-20 (inputs/), METR's TH1.1 file (the mechanism's test fixture, its
final version), METR's 2026-suite fits (../2026-11-21-metr-q4-update/inputs/). Ledger series as of
2026-12-20 (core/ledger.py series). The joint fit is robots_software.calibrate() with metr2; the
driver's fit is unchanged (OLS of log2 on decimal years; p10 at the audited ratio 2.53 / 3.45).
"""
from __future__ import annotations

import csv
import datetime as dt
import math
import os
import statistics as st
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "gather", "collectors"))
import common  # noqa: E402
import robots_software as rs  # noqa: E402

AS_OF, ANCHOR, SW_FROM = "2026-12-20", "2026-12-11", "2024-10-15"
SECOND = {"p50": (-24.130195, 0.211192), "p80": (-26.127306, 0.208222)}   # 2026-11-06 .. 12-19
SLOPE_SD = 0.043   # the assumed slope-form allowance per ECI point beyond METR's data (owner, 2026-10-17)


def eci_rows():
    with open(os.path.join(HERE, "inputs", "eci_scores_2026-12-20.csv"), encoding="utf-8-sig") as f:
        return [{"id": r["Model"], "value": r["eci"], "release": r["date"], "org": r["Organization"]}
                for r in csv.DictReader(f) if r["eci"].strip() and r["date"].strip()]


def series(metric):
    out = subprocess.run(["uv", "run", "core/ledger.py", "series", "robots-software", metric, "--as-of", AS_OF],
                         cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return [(l.split(",")[0], float(l.split(",")[1])) for l in out.splitlines() if len(l.split(",")[0]) == 10]


def yr(s):
    d = dt.date.fromisoformat(s)
    return d.year + (d.timetuple().tm_yday - .5) / (366 if d.year % 4 == 0 else 365)


def slope(pts):
    n = len(pts)
    mx, my = sum(x for x, _ in pts) / n, sum(y for _, y in pts) / n
    b = sum((x - mx) * (y - my) for x, y in pts) / sum((x - mx) ** 2 for x, _ in pts)
    r2 = 1 - sum((y - my - b * (x - mx)) ** 2 for x, y in pts) / sum((y - my) ** 2 for _, y in pts)
    return b, r2


def main() -> None:
    eci = eci_rows()
    _, metr = rs.models(common.fetch(rs.URL, os.path.join(ROOT, "gather", "tests", "fixtures", "eci-calibration")))
    with open(os.path.join(HERE, "..", "2026-11-21-metr-q4-update", "inputs", "logistics_th1_1_th2_verifiable.json"),
              encoding="utf-8") as f:
        m2 = rs.metr2_fits(f.read())
    front = max(float(m["value"]) for m in eci)
    print(f"== 1. Calibrations at the frontier ECI {front:.2f} (80% horizon, hours)")
    for q in ("p80", "p50"):
        j, old = rs.calibrate(metr, eci, q, m2), rs.calibrate(metr, eci, q)
        conv = lambda a, b: 2 ** (a + b * front) / 60
        print(f"  {q} joint: a {j['a']:.6f} b {j['b']:.6f} ({j['eci_per_doubling']:.3f} ECI per doubling), 2026-suite level "
              f"{j['offset']:+.3f}, R^2 {j['r2']:.3f}, residual sd {j['resid_sd']:.3f}, top ECI {j['top_eci']:.2f}, "
              f"{j['n']} + {j['n_metr2']} points; at the frontier {conv(j['a'], j['b']):.2f} h, prediction se {j['pred_se'](front):.3f}")
        print(f"     TH1.1 file alone on this ECI: b {old['b']:.6f}, {conv(old['a'], old['b']):.2f} h, se {old['pred_se'](front):.3f};"
              f" the second calibration (frozen 2026-11-06): {conv(*SECOND[q]):.2f} h "
              f"({math.log2(conv(j['a'], j['b']) / conv(*SECOND[q])):+.2f} doublings joint vs second)")
        print(f"     frozen ECI_CAL {q}: {rs.ECI_CAL[q]}")

    print("\n== 2. Residuals of the joint p80 fit, by suite and lab (doublings)")
    a, b, off = (lambda c: (c["a"], c["b"], c["offset"]))(rs.calibrate(metr, eci, "p80", m2))
    org = {m["id"]: m["org"].split(",")[0] for m in eci}
    names = {**{mid: e for mid, e in rs.CALIBRATION_PAIRS.items()}, **{f["id"]: rs.METR2_ECI_NAMES.get(f["id"], f["id"]) for f in m2}}
    for g, lab in ((0, "TH1.1 file"), (1, "2026 suite")):
        res = {}
        for mid, gg, x, y in rs.calibration_points(metr, eci, "p80", m2):
            if gg == g:
                res.setdefault(org.get(names[mid], "?"), []).append(y - a - b * x - off * g)
        print(f"  {lab}: " + "; ".join(f"{k} {st.mean(v):+.2f}" + (f" +- {st.stdev(v) / math.sqrt(len(v)):.2f}" if len(v) > 2 else "")
                                      + f" ({len(v)})" for k, v in sorted(res.items())))

    print(f"\n== 3. The task-horizon driver's inputs (anchors in force {ANCHOR}, decimal year {yr(ANCHOR):.3f})")
    sw, rw, bl = (series(m) for m in ("horizon-80-software-eci-v2", "horizon-80-remote-rli", "horizon-80-blended-v2"))
    at = lambda s, d: [(x, v) for x, v in s if x <= d][-1]
    print(f"  software {at(sw, ANCHOR)}, remote work {at(rw, ANCHOR)}, blend {at(bl, ANCHOR)}")
    for lab, s, lo in (("software", sw, SW_FROM), ("remote work", rw, "2025-06-05"), ("blend", bl, "2025-06-05")):
        bb, r2 = slope([(yr(x), math.log2(v)) for x, v in s if lo <= x <= ANCHOR])
        n = sum(1 for x, _ in s if lo <= x <= ANCHOR)
        print(f"  {lab:12s} {lo}..{ANCHOR}: {12 / bb:.3f} months per doubling, R^2 {r2:.3f}, n={n}; p10 {12 / bb * 2.53 / 3.45:.2f}")
    j = rs.calibrate(metr, eci, "p80", m2)
    se, beyond = j["pred_se"](front), front - j["top_eci"]
    print(f"  software conversion error: sqrt({se:.3f}^2 + ({SLOPE_SD} x {beyond:.2f} = {SLOPE_SD * beyond:.3f})^2) = "
          f"{math.hypot(se, SLOPE_SD * beyond):.3f} doublings (the prediction se of the joint fit at ECI {front:.2f}, plus the "
          f"assumed slope allowance beyond METR's data, which now reach ECI {j['top_eci']:.2f})")
    r50 = 2 ** (rs.ECI_CAL["p50"][0] - rs.ECI_CAL["p80"][0] + (rs.ECI_CAL["p50"][1] - rs.ECI_CAL["p80"][1]) * front)
    print(f"  50/80 ratio of the two calibrations at ECI {front:.2f}: {r50:.3f}")


if __name__ == "__main__":
    main()
