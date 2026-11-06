#!/usr/bin/env python3
"""Epoch's Bayesian ECI (2026-11-04) and the robots-software task horizons: what moved, the second
ECI -> METR calibration, the KPI and the task-horizon driver on it, the released frontier's pace
around METR's claimed acceleration (2026-11-05), and SemiAnalysis's GDPx (2026-11-02) against ECI.

  uv run data/ledger/audits/2026-11-06-eci-bayesian/analysis.py > .../output.txt   (repo root)

Inputs (inputs/): Epoch's eci_scores.csv of 2026-11-03 (the last vintage of the earlier,
frequentist method) and of 2026-11-05 (the first Bayesian one; 2026-11-06 is identical),
rli_external.csv of 2026-11-05, GDPx v1.0 results (gdpx.semianalysis.com data bundle,
updatedAt 2026-11-01). METR's TH1.1 file: the mechanism's test fixture (its final version).
Ledger series as of 2026-11-06, via ../2026-10-18-horizon-pace/pace.py (same doubling-time fit).
"""
from __future__ import annotations

import csv
import datetime as dt
import importlib.util
import json
import math
import os
import statistics as st
import subprocess
import sys

sys.dont_write_bytecode = True   # importing pace.py must not leave a __pycache__ in that audit
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "gather", "collectors"), os.path.join(ROOT, "core")]
import common  # noqa: E402
import robots_software as rs  # noqa: E402

spec = importlib.util.spec_from_file_location("pace", os.path.join(HERE, "..", "2026-10-18-horizon-pace", "pace.py"))
pace = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pace)
pace.AS_OF = AS_OF = "2026-11-06"
D = dt.date.fromisoformat
V1_CAL = {"p50": (-26.366541, 0.226507), "p80": (-28.242299, 0.222614)}   # the first calibration
V1_PAIRS = dict(rs.CALIBRATION_PAIRS, gpt_5_3_codex="GPT-5.3 Codex")


def eci_file(day: str) -> list[dict]:
    with open(os.path.join(HERE, "inputs", f"eci_scores_{day}.csv"), encoding="utf-8-sig") as f:
        return [{"id": r["Model"], "value": float(r["eci"]), "release": r["date"], "org": r["Organization"]}
                for r in csv.DictReader(f) if r["eci"].strip() and r["date"].strip()]


def fit(pts):
    """OLS y = a + b x: (a, b, r2, resid sd, n, mean x, sxx)."""
    n = len(pts)
    mx, my = sum(x for x, _ in pts) / n, sum(y for _, y in pts) / n
    sxx = sum((x - mx) ** 2 for x, _ in pts)
    b = sum((x - mx) * (y - my) for x, y in pts) / sxx
    a = my - b * mx
    res = [y - a - b * x for x, y in pts]
    sd = math.sqrt(sum(r * r for r in res) / (n - 2))
    return a, b, 1 - sum(r * r for r in res) / sum((y - my) ** 2 for _, y in pts), sd, n, mx, sxx


def cal_pairs(metr, eci, pairs, q="p80"):
    by = {m["id"]: m for m in metr if q in m}
    val = {m["id"]: m["value"] for m in eci}
    return [(mid, e, val[e], math.log2(by[mid][q]["estimate"])) for mid, e in pairs.items() if mid in by and e in val]


def h80(e, cal):
    a, b = cal
    return 2 ** (a + b * e) / 60


def yr(d: dt.date) -> float:
    return d.year + (d.timetuple().tm_yday - .5) / (366 if d.year % 4 == 0 else 365)


def driver_fit(s, lo, hi="9999-12-31"):
    """The task-horizon driver's fit: OLS of log2(value) on decimal years over the series rows dated
    lo..hi: (months per doubling, R^2, n)."""
    pts = [(yr(d), math.log2(v)) for d, v in s if D(lo) <= d <= D(hi)]
    _, b, r2, *_ = fit(pts)
    return 12 / b, r2, len(pts)


def raw_series(metric):
    """All dated rows (not only the running maximum) of a ledger series as of AS_OF."""
    out = subprocess.run(["uv", "run", "core/ledger.py", "series", "robots-software", metric, "--as-of", AS_OF],
                         cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return sorted((D(l.split(",")[0]), float(l.split(",")[1])) for l in out.splitlines() if len(l.split(",")[0]) == 10)


def ranks(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2
        i = j + 1
    return r


def pearson(x, y):
    mx, my = st.mean(x), st.mean(y)
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / math.sqrt(
        sum((a - mx) ** 2 for a in x) * sum((b - my) ** 2 for b in y))


def main() -> None:
    old, new = eci_file("2026-11-03"), eci_file("2026-11-05")
    o, n = {m["id"]: m["value"] for m in old}, {m["id"]: m["value"] for m in new}
    _, metr = rs.models(common.fetch(rs.URL, os.path.join(ROOT, "gather", "tests", "fixtures", "eci-calibration")))

    print("== 1. What the Bayesian method moved (eci_scores 2026-11-03 -> 2026-11-05)")
    com = [k for k in o if k in n]
    print(f"  models: {len(o)} -> {len(n)}, {len(com)} in both; dropped: {sorted(k for k in o if k not in n)}")
    for lab, sel in (("below 125 (weaker than GPT-4)", lambda v: v < 125), ("125-160", lambda v: 125 <= v < 160),
                     ("160 and above", lambda v: v >= 160)):
        d = [n[k] - o[k] for k in com if sel(o[k])]
        print(f"  {lab:32s} n={len(d):3d}  mean shift {st.mean(d):+6.2f}  range {min(d):+6.2f} .. {max(d):+6.2f}")
    print("  calibration pairs (METR TH1.1 x ECI):")
    for mid, e in V1_PAIRS.items():
        print(f"    {e:34s} {o.get(e, float('nan')):7.2f} -> {n[e]:7.2f} ({n[e] - o[e]:+.2f})" if e in n
              else f"    {e:34s} {o.get(e, float('nan')):7.2f} -> (not in the file)")
    top = sorted(new, key=lambda m: -m["value"])[:8]
    print("  frontier models:", ", ".join(f"{m['id']} {o.get(m['id'], float('nan')):.2f} -> {m['value']:.2f}" for m in top))

    print("\n== 2. The ECI -> METR 80% calibration on each vintage (log2 METR minutes = a + b ECI)")
    fe = max(m["value"] for m in new)
    with open(os.path.join(HERE, "inputs", "calibration_pairs_2026-10-18.json"), encoding="utf-8") as f:
        p1018 = json.load(f)["pairs"]   # the first calibration's pairs file (ECI values of 2026-10-18)
    v1018 = [(q["metr_id"], q["eci_model"], q["eci"], math.log2(q["metr_p80_min"])) for q in p1018]
    cases = [("first calibration (frozen 2026-10-16, ECI of 2026-10-15, 21 pairs)", None, V1_CAL["p80"]),
             ("its 21 pairs at the ECI of 2026-10-18 (the calibration file)", v1018, None),
             ("the same without GPT-5.3 Codex (20 pairs, ECI of 2026-10-18)", [p for p in v1018 if p[0] != "gpt_5_3_codex"], None),
             ("20 pairs, ECI of 2026-11-03 (Codex gone from the file; last frequentist vintage)",
              cal_pairs(metr, old, rs.CALIBRATION_PAIRS), None),
             ("second calibration: ECI of 2026-11-05 (Bayesian), 20 pairs", cal_pairs(metr, new, rs.CALIBRATION_PAIRS), None)]
    for lab, pts, frozen in cases:
        if pts:
            a, b, r2, sd, k, mx, sxx = fit([(x, y) for _, _, x, y in pts])
            se = sd * math.sqrt(1 + 1 / k + (fe - mx) ** 2 / sxx)
            extra = f", R^2 {r2:.3f}, resid sd {sd:.2f}, top pair {max(x for _, _, x, _ in pts):.2f}, pred se at {fe}: {se:.3f}"
        else:
            (a, b), extra = frozen, ""
        print(f"  {lab}\n    a {a:.6f} b {b:.6f} = {1 / b:.3f} ECI points per doubling{extra}; "
              f"80% horizon at ECI {fe} (today's frontier): {h80(fe, (a, b)):.2f} h")
    print(f"  collector constants (ECI_CAL p80): {rs.ECI_CAL['p80']} -> {h80(fe, rs.ECI_CAL['p80']):.3f} h;"
          f" v1 on the same ECI: {h80(fe, V1_CAL['p80']):.3f} h"
          f" ({math.log2(h80(fe, rs.ECI_CAL['p80']) / h80(fe, V1_CAL['p80'])):+.2f} doublings)")
    r50 = 2 ** (rs.ECI_CAL["p50"][0] - rs.ECI_CAL["p80"][0] + (rs.ECI_CAL["p50"][1] - rs.ECI_CAL["p80"][1]) * fe)
    print(f"  50/80 horizon ratio at ECI {fe} (second calibration): {r50:.3f}")
    allow = 0.043 * (fe - 157.82)
    pts = cal_pairs(metr, new, rs.CALIBRATION_PAIRS)
    a, b, r2, sd, k, mx, sxx = fit([(x, y) for _, _, x, y in pts])
    se = sd * math.sqrt(1 + 1 / k + (fe - mx) ** 2 / sxx)
    print(f"  driver software conversion error: sqrt({se:.3f}^2 + (0.043 x {fe - 157.82:.2f} = {allow:.3f})^2) = "
          f"{math.hypot(se, allow):.3f} doublings")

    print("\n== 3. Lab effects on the second calibration (mean residual of the pairs, doublings)")
    org = {m["id"]: m["org"] for m in new}
    for q in ("p80", "p50"):
        cal = rs.ECI_CAL[q]
        res = {}
        for mid, e, x, y in cal_pairs(metr, new, rs.CALIBRATION_PAIRS, q):
            res.setdefault(org[e].split(",")[0], []).append(y - cal[0] - cal[1] * x)
        print(f"  {q}: " + "; ".join(f"{lab} {st.mean(v):+.2f}" + (f" +- {st.stdev(v) / math.sqrt(len(v)):.2f}" if len(v) > 2 else "")
                                     + f" ({len(v)})" for lab, v in sorted(res.items())))

    print("\n== 4. The KPI (horizon-80-blended-v2) and its parts, pace.py's fit, as of", AS_OF)
    S = {m: pace.series(m) for m in ("horizon-80-blended-v2", "horizon-80-software-eci-v2", "horizon-80-remote-rli",
                                     "eci-frontier-by-release", "horizon-80-blended")}
    b0, last = str(S["horizon-80-blended-v2"][0][0]), str(S["horizon-80-blended-v2"][-1][0])
    split = D(b0) + (D(last) - D(b0)) / 2
    print(f"  window {b0}..{last}, halves split {split}")
    for m in ("horizon-80-blended-v2", "horizon-80-software-eci-v2", "horizon-80-remote-rli", "horizon-80-blended"):
        s = S[m]
        print(f"  {m:28s} latest {s[-1][1]:7.3f} h  all {pace.doubling(s, b0)}  first half {pace.doubling(s, b0, str(split))}"
              f"  second half {pace.doubling(s, str(split))}")
    e = [(d, v) for d, v in S["eci-frontier-by-release"] if d >= D(b0)]
    k_, _ = pace.ols([(pace.months(d, e[0][0]), v) for d, v in e])
    print(f"  eci-frontier-by-release: {k_:.3f} ECI points per month since {e[0][0]}; / {1 / rs.ECI_CAL['p80'][1]:.3f}"
          f" points per doubling = {1 / (k_ * rs.ECI_CAL['p80'][1]):.2f} months per doubling")
    print("  blend halves vs the RLI curve's slope BETA (the remote side re-converted; software unchanged):")
    sys.path.insert(0, os.path.join(ROOT, "views"))
    import kpi_charts  # noqa: E402
    with open(kpi_charts.CALIBRATION_JSON, encoding="utf-8") as f:
        cj = json.load(f)
    sw = raw_series("horizon-80-software-eci-v2")
    rli = raw_series("rli-automation-by-release")
    for beta in (0.5, 0.6, 0.7):
        c = json.loads(json.dumps(cj))
        c["rli"]["beta"] = beta
        k80 = 2 ** (-math.log(4) / beta)
        rw = [(d, kpi_charts.rli_h50(v, c) * k80) for d, v in rli if kpi_charts.rli_h50(v, c)]
        dates = sorted({d for d, _ in sw + rw if d >= max(sw[0][0], rw[0][0])})
        at = lambda s, d: [v for dd, v in s if dd <= d][-1]
        bl = [(d, math.sqrt(at(sw, d) * at(rw, d))) for d in dates]
        print(f"    BETA {beta}: all {pace.doubling(bl, b0)}  first {pace.doubling(bl, b0, str(split))}"
              f"  second {pace.doubling(bl, str(split))}")

    print("\n== 5. The task-horizon driver's inputs (its fit: OLS of log2 on decimal years)")
    sw_raw, rw_raw, bl_raw = raw_series("horizon-80-software-eci-v2"), raw_series("horizon-80-remote-rli"), \
        raw_series("horizon-80-blended-v2")
    anchor = D("2026-09-22")
    at = lambda s, d: [(dd, v) for dd, v in s if dd <= d][-1]
    print(f"  anchor {anchor}: software {at(sw_raw, anchor)}, remote {at(rw_raw, anchor)}, blend {at(bl_raw, anchor)}")
    sw_last = str(at(sw_raw, anchor)[0])
    for lab, s, lo, hi in (("software (from 2024-10-15)", sw_raw, "2024-10-15", sw_last),
                           ("remote work (all)", rw_raw, "2025-06-05", str(anchor)),
                           ("blend", bl_raw, b0, str(anchor))):
        dbl, r2, k = driver_fit(s, lo, hi)
        print(f"  {lab:28s} {lo}..{hi}: {dbl:.3f} months per doubling, R^2 {r2:.3f}, n={k}; "
              f"p10 at the audited ratio 2.53/3.45: {dbl * 2.53 / 3.45:.2f}")
    sw1 = raw_series("horizon-80-software-eci")
    print(f"  first calibration, same window: {driver_fit(sw1, '2024-10-15', sw_last)[0]:.3f} months "
          f"(as of 2026-10-16: 3.755 over 2024-10-15..2026-09-22)")

    print("\n== 6. Cross-checks on the second calibration")
    swm = raw_series("swe-marathon-h80-by-release")
    for m in ("horizon-80-gap-swe-marathon-v2", "horizon-80-gap-metr-v2"):
        out = subprocess.run(["uv", "run", "core/ledger.py", "series", "robots-software", m, "--as-of", AS_OF, "--with-note"],
                             cwd=ROOT, capture_output=True, text=True, check=True).stdout
        print(f"  {m}:")
        for ln in out.splitlines()[-8:]:
            print("    " + ln[:220])
    # SWE-Marathon at the frontier: every measured model with an ECI score (not only the frontier steps)
    out = subprocess.run(["uv", "run", "core/ledger.py", "series", "robots-software", "horizon-80-gap-swe-marathon-v2",
                          "--as-of", AS_OF, "--with-note"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    last_note = out.splitlines()[-1]
    import re
    pool = [(m, float(e), float(h)) for m, e, h in re.findall(r"(\S+) \(ECI ([\d.]+), ([\d.]+) h vs", last_note)]
    g = [math.log2(h / h80(e, rs.ECI_CAL["p80"])) for _, e, h in pool]
    if len(pool) > 2:
        a_, b_, *_ = fit([(e, math.log2(h)) for _, e, h in pool])
        print(f"  SWE-Marathon, {len(pool)} models within 5 points of the frontier: mean gap {st.mean(g):+.2f}, "
              f"sd {st.stdev(g):.2f}; slope {b_:.3f} doublings per ECI point (the conversion: {rs.ECI_CAL['p80'][1]:.3f})")
    metr_last = max((m for m in metr if "p80" in m), key=lambda m: m["release"])
    m_h = metr_last["p80"]["estimate"] / 60
    proj = m_h * 2 ** (pace.months(anchor, D(metr_last["release"])) / 4.2)
    print(f"  METR's last 80% point: {metr_last['id']} {metr_last['release']} {m_h:.2f} h; at 4.2 months per doubling"
          f" -> {proj:.1f} h by {anchor} (converted: {at(sw_raw, anchor)[1]:.3f} h)")

    print("\n== 7. The released ECI frontier around 2025-10-07 (METR's AECI break), ECI points per year")
    for day, ms in (("2026-11-03", old), ("2026-11-05", new)):
        for lab, sel in (("all labs", lambda m: True), ("Anthropic", lambda m: "Anthropic" in m["org"]),
                         ("OpenAI", lambda m: "OpenAI" in m["org"])):
            steps, best = [], -1.0
            for m in sorted((m for m in ms if sel(m)), key=lambda m: (m["release"], -m["value"])):
                if m["value"] > best:
                    best = m["value"]
                    steps.append(m)
            out = []
            for lo, hi in (("2024-03-01", "2025-10-07"), ("2025-10-07", "2027-01-01")):
                s = [m for m in steps if lo <= m["release"] < hi]
                _, b, *_ = fit([(yr(D(m["release"])), m["value"]) for m in s])
                out.append((b, len(s)))
            print(f"  {day} {lab:10s} before {out[0][0]:5.1f} (n={out[0][1]:2d})  after {out[1][0]:5.1f} (n={out[1][1]:2d})"
                  f"  ratio {out[1][0] / out[0][0]:.2f}")

    print("\n== 8. GDPx v1.0 (SemiAnalysis, updatedAt 2026-11-01) against ECI")
    with open(os.path.join(HERE, "inputs", "gdpx_2026-11-01.json"), encoding="utf-8") as f:
        gx = json.load(f)
    dom = {"arcverex": "chip", "aria": "chip", "ergodex": "chip", "valenceforge": "materials", "emulated": "materials"}
    res = {}
    for r in gx["results"]:
        res.setdefault(r["modelId"], {}).setdefault(dom.get(r["partnerId"], r["partnerId"]), []).append(r["score"])
    score = lambda mid, ex=(): st.mean(st.mean(v) for k, v in res[mid].items() if k not in ex)
    safety = ("arithmetic", "latchbio", "fleet")   # cyber, biology, alignment: safety classifiers
    norm = lambda s: s.lower().replace("-", " ").replace(".", " ").strip()
    alias = {"DeepSeek 4.1 Flash 1017": "DeepSeek V4.1 Flash 1017"}   # GDPx name -> Epoch's
    ev = {norm(m["id"]): m["value"] for m in new}
    ev.update({norm(g): ev[norm(e)] for g, e in alias.items() if norm(e) in ev})
    rows = []
    for m in gx["models"]:
        rows.append((m["name"], score(m["id"]), score(m["id"], safety), ev.get(norm(m["name"]))))
    for nm, s1, s2, e in sorted(rows, key=lambda r: -r[1]):
        print(f"  {nm:26s} GDPx {s1:5.1f}  without cyber/bio/alignment {s2:5.1f}  ECI {e if e else '-'}")
    both = [r for r in rows if r[3]]
    x = [r[3] for r in both]
    for lab, i in (("all 11 domains", 1), ("without cyber/bio/alignment", 2)):
        y = [r[i] for r in both]
        L = [math.log(v / (100 - v)) for v in y]
        _, b, *_ = fit(list(zip(x, L)))
        print(f"  {lab}: {len(both)} models with an ECI; Spearman {pearson(ranks(x), ranks(y)):.3f}, Pearson {pearson(x, y):.3f};"
              f" log-odds slope {b:.3f} per ECI point = odds x2 every {math.log(2) / b:.1f} points")
    print(f"  METR's logistic at the conversion's slope: odds x1.82 (BETA 0.6) per {1 / rs.ECI_CAL['p80'][1]:.2f} ECI points"
          f" = x2 every {1 / rs.ECI_CAL['p80'][1] * math.log(2) / 0.6:.1f} points on a fixed task set")
    rli = {}
    with open(os.path.join(HERE, "inputs", "rli_external_2026-11-05.csv"), encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            rli[norm(r["Model version"].replace("_unknown", ""))] = float(r["Score"]) * 100
    ov = [(nm, s1, rli[norm(nm)]) for nm, s1, _, _ in rows if norm(nm) in rli]
    print("  RLI overlap: " + ", ".join(f"{nm} GDPx {s:.1f} / RLI {r:.1f}%" for nm, s, r in sorted(ov, key=lambda t: -t[1])))

    print("\n== 9. UK AISI's cyber 80% horizons (../2026-10-18-aisi-cyber) on the Bayesian ECI and the second calibration")
    with open(os.path.join(HERE, "..", "2026-10-18-aisi-cyber", "models.csv"), encoding="utf-8") as f:
        aisi = list(csv.DictReader(f))
    for r in aisi:   # the chart's file: the same figure readings, ECI of 2026-11-05 (none = no score now)
        r["eci"] = f"{n[r['model']]:.2f}" if r["model"] in n else ""
    with open(os.path.join(HERE, "aisi_models.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, list(aisi[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(aisi)
    pts = [(r["model"], float(r["eci"]), math.log2(float(r["aisi_cyber_h80_h"]))) for r in aisi if r["eci"]]
    for lab, sel in (("all with an ECI", pts), ("without GPT-5.5", [p for p in pts if p[0] != "GPT-5.5"])):
        _, b, _, sd, k, _, sxx = fit([(x, y) for _, x, y in sel])
        print(f"  {lab} ({k}): {b:.3f} +- {sd / math.sqrt(sxx):.3f} doublings per ECI point = x2 every {1 / b:.1f} points"
              f" (the conversion: {rs.ECI_CAL['p80'][1]:.3f}, x2 every {1 / rs.ECI_CAL['p80'][1]:.2f})")
    off = [y - math.log2(h80(x, rs.ECI_CAL["p80"])) for _, x, y in pts]
    print("  level, AISI minus converted (doublings): " + ", ".join(f"{m} {o:+.2f}" for (m, _, _), o in zip(pts, off))
          + f"; mean {st.mean(off):+.2f}")
    flat = [p for p in pts if p[0] != "GPT-5.5"]
    _, bf, *_ = fit([(x, y) for _, x, y in flat])
    top_pair = max(x for _, _, x, _ in cal_pairs(metr, new, rs.CALIBRATION_PAIRS))
    print(f"  if only the slope beyond the top pair ({top_pair}) were {bf:.3f}: today's horizon x"
          f"{2 ** ((rs.ECI_CAL['p80'][1] - bf) * (fe - top_pair)):.2f} too high")


if __name__ == "__main__":
    main()
