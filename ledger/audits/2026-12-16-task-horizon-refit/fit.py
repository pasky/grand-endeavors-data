#!/usr/bin/env python3
"""The task-horizon driver (data drivers.yaml) refitted to the frontier of 2026-12-11 on the second ECI
calibration, with METR's 2026 suite as the measured check of the conversion beyond its calibration range.

  uv run data/ledger/audits/2026-12-16-task-horizon-refit/fit.py > .../output.txt   (repo root)

Ledger series as of 2026-12-16 (core/ledger.py series). The driver's fit (unchanged method): OLS of
log2(horizon) on decimal years (year + (day of year - 0.5) / days in the year) over the collector's
80% series; p10 of a doubling time at the audited metr-horizon ratio 2.53 / 3.45. Also writes
metr2_models.csv: every model of METR's TH1.1 + TH2 verifiable fits (inputs of
../2026-11-21-metr-q4-update) with its ECI of the 2026-12-15 vintage (inputs/), which the ECI chart draws.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import math
import os
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "gather", "collectors"))
import robots_software as rs  # noqa: E402

AS_OF = "2026-12-16"
ANCHOR = "2026-12-11"        # the last change of either component (GPT-6.3 Astra's ECI)
SW_FROM = "2024-10-15"       # the driver's software window start (unchanged)
P10_RATIO = 2.53 / 3.45
ASSUMED_SLOPE_SD = 0.043     # the first allowance for the slope beyond METR's data (assumed, 2026-10-17)


def series(metric):
    out = subprocess.run(["uv", "run", "core/ledger.py", "series", "robots-software", metric, "--as-of", AS_OF],
                         cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return [(l.split(",")[0], float(l.split(",")[1])) for l in out.splitlines() if len(l.split(",")[0]) == 10]


def yr(s):
    d = dt.date.fromisoformat(s)
    return d.year + (d.timetuple().tm_yday - .5) / (366 if d.year % 4 == 0 else 365)


def ols(p):
    n = len(p)
    mx, my = sum(x for x, _ in p) / n, sum(y for _, y in p) / n
    sxx = sum((x - mx) ** 2 for x, _ in p)
    b = sum((x - mx) * (y - my) for x, y in p) / sxx
    res = [y - my - b * (x - mx) for x, y in p]
    sd = math.sqrt(sum(r * r for r in res) / (n - 2))
    return my - b * mx, b, 1 - sum(r * r for r in res) / sum((y - my) ** 2 for _, y in p), sd, sd / math.sqrt(sxx), mx, sxx


def main() -> None:
    sw, rw, bl = (series(m) for m in ("horizon-80-software-eci-v2", "horizon-80-remote-rli", "horizon-80-blended-v2"))
    at = lambda s, d: [(a, v) for a, v in s if a <= d][-1]
    print(f"== 1. Anchors (in force on {ANCHOR}, decimal year {yr(ANCHOR):.3f})")
    print(f"  software {at(sw, ANCHOR)}, remote work {at(rw, ANCHOR)}, blend {at(bl, ANCHOR)}")

    print("\n== 2. Doubling times (the driver's fit)")
    for lab, s, lo in (("software", sw, SW_FROM), ("remote work", rw, "2025-06-05"),
                       ("blend", bl, "2025-06-05")):
        pts = [(yr(a), math.log2(v)) for a, v in s if lo <= a <= ANCHOR]
        _, b, r2, *_ = ols(pts)
        print(f"  {lab:12s} {lo}..{ANCHOR}: {12 / b:.3f} months per doubling, R^2 {r2:.3f}, n={len(pts)}; "
              f"p10 {12 / b * P10_RATIO:.2f}")

    print("\n== 3. The software conversion error at the frontier ECI")
    with open(os.path.join(HERE, "inputs", "eci_scores_2026-12-15.csv"), encoding="utf-8-sig") as f:
        eci = {r["Model"]: float(r["eci"]) for r in csv.DictReader(f) if r["eci"].strip()}
    _, metr = rs.models(rs.common.fetch(rs.URL, os.path.join(ROOT, "gather", "tests", "fixtures", "eci-calibration")))
    by = {m["id"]: m for m in metr if "p80" in m}
    pairs = [(eci[e], math.log2(by[mid]["p80"]["estimate"])) for mid, e in rs.CALIBRATION_PAIRS.items()
             if mid in by and e in eci]
    a, b, r2, sd, _, mx, sxx = ols(pairs)
    top = max(x for x, _ in pairs)
    front = max(v for v in eci.values())
    se = sd * math.sqrt(1 + 1 / len(pairs) + (front - mx) ** 2 / sxx)
    print(f"  calibration pairs on this vintage: {len(pairs)}, slope {b:.6f} (frozen {rs.ECI_CAL['p80'][1]}), "
          f"residual sd {sd:.3f}, top pair {top:.2f}; frontier ECI {front:.2f}: prediction se {se:.3f} doublings")

    # METR's 2026 suite, out of sample: the slope of the gap beyond the top calibration pair
    with open(os.path.join(HERE, "..", "2026-11-21-metr-q4-update", "inputs", "logistics_th1_1_th2_verifiable.json"),
              encoding="utf-8") as f:
        d = json.load(f)
    rows = []
    for p in d["panels"]:
        for t in p["tables"]:
            for r in t["rows"]:
                e = eci.get(rs.METR2_ECI_NAMES.get(r["model"], r["model"]))
                h80 = math.exp((math.log(4) - r["logit_intercept"]) / r["logit_slope_per_ln_minute"]) / 60
                rows.append({"model": r["model"], "release": r["released"], "eci": "" if e is None else f"{e:.2f}",
                             "metr_th2v_h80_h": f"{h80:.4f}"})
    with open(os.path.join(HERE, "metr2_models.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    A, B = rs.ECI_CAL["p80"]
    gap = [(float(r["eci"]), math.log2(float(r["metr_th2v_h80_h"]) * 60) - A - B * float(r["eci"])) for r in rows if r["eci"]]
    for lab, sel in (("all", lambda e: True), (f"beyond {top:.2f}", lambda e: e > top)):
        g = [(e, y) for e, y in gap if sel(e)]
        _, gb, _, gsd, gse, _, _ = ols(g)
        mean = sum(y for _, y in g) / len(g)
        print(f"  METR TH1.1 + TH2 verifiable, {lab} ({len(g)} models, to ECI {max(e for e, _ in g):.2f}): gap mean "
              f"{mean:+.2f} (sd {gsd:.2f}); gap slope {gb:+.3f} +- {gse:.3f} doublings per ECI point = measured slope "
              f"{B + gb:.3f} against the conversion's {B:.3f}")
    _, gb, _, _, gse, _, _ = ols([(e, y) for e, y in gap if e > top])
    for lab, s_sd in (("assumed (2026-10-17)", ASSUMED_SLOPE_SD), ("measured beyond the range (METR 2026 suite)", gse)):
        allow = s_sd * (front - top)
        print(f"  slope-form allowance, {lab}: {s_sd:.3f} x {front - top:.2f} points = {allow:.3f}; "
              f"total sqrt({se:.3f}^2 + {allow:.3f}^2) = {math.hypot(se, allow):.3f} doublings")
    r50 = 2 ** (rs.ECI_CAL["p50"][0] - A + (rs.ECI_CAL["p50"][1] - B) * front)
    print(f"  50/80 ratio of the two calibrations at ECI {front:.2f}: {r50:.3f}")

    print("\n== 4. The released ECI frontier before / after 2025-10-07 (ECI points per year, this vintage)")
    with open(os.path.join(HERE, "inputs", "eci_scores_2026-12-15.csv"), encoding="utf-8-sig") as f:
        allm = [(r["date"], float(r["eci"]), r["Organization"]) for r in csv.DictReader(f) if r["eci"].strip() and r["date"].strip()]
    for lab, sel in (("all labs", lambda o: True), ("Anthropic", lambda o: "Anthropic" in o), ("OpenAI", lambda o: "OpenAI" in o)):
        steps, best = [], -1.0
        for d, e, o in sorted(m for m in allm if sel(m[2])):
            if e > best:
                best = e
                steps.append((d, e))
        pre = [(yr(d), e) for d, e in steps if "2024-03-01" <= d < "2025-10-07"]
        post = [(yr(d), e) for d, e in steps if d >= "2025-10-07"]
        b1, b2 = ols(pre)[1], ols(post)[1]
        print(f"  {lab:10s} before {b1:5.1f} (n={len(pre)})  after {b2:5.1f} (n={len(post)})  ratio {b2 / b1:.2f}")


if __name__ == "__main__":
    main()
