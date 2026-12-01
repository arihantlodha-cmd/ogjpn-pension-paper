"""Generate every number the paper uses, from saved model output. No hand-typed results.

Reads:  output/runs/ogjpn_*_tpi_*/TPI/TPI_vars.pkl (transition paths, from OG-JPN examples/analysis_*_tpi.py
        with OGJPN_RUN_DIR=~/ageing-lab/output/runs) and output/m1/*.csv (steady-state sensitivity).
Writes: paper/generated/numbers.tex (macros: \\num{key}), paper/generated/tab_tpi.tex, output/m2/numbers.json.

Run with the ogcore-dev env (needs ogcore to unpickle):
  PYTHONPATH=~/OG-JPN conda run -n ogcore-dev python code/m2_numbers.py
"""

import json
import os
import pickle

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
RUNS = os.path.join(ROOT, "output", "runs")
GEN = os.path.join(ROOT, "paper", "generated")
M1 = os.path.join(ROOT, "output", "m1")

# reform key -> (baseline dir, reform dir, label)
REFORMS = {
    "ageSixtyEight": ("ogjpn_ra_tpi_65", "ogjpn_ra_tpi_68_gf", "Pension age 65 to 68"),
    "ageSeventy": ("ogjpn_ra_tpi_65", "ogjpn_ra_tpi_70_gf", "Pension age 65 to 70"),
    "ctaxTwelve": ("ogjpn_ct_tpi_base", "ogjpn_ct_tpi_12", "Consumption tax 10 to 12\\%"),
    "ctaxFifteen": ("ogjpn_ct_tpi_base", "ogjpn_ct_tpi_15", "Consumption tax 10 to 15\\%"),
    "rrNinety": ("ogjpn_rr_tpi_100", "ogjpn_rr_tpi_90", "Replacement rate $\\times$0.9"),
    "rrEighty": ("ogjpn_rr_tpi_100", "ogjpn_rr_tpi_80", "Replacement rate $\\times$0.8"),
}
# The same age reforms applied at once to everyone, stopping pensions already in payment (reported for comparison)
IMMEDIATE = {"ageSixtyEight": "ogjpn_ra_tpi_68", "ageSeventy": "ogjpn_ra_tpi_70"}
HORIZONS = {"T0": 0, "T10": 10, "T20": 20}
AGGS = ["Y", "C", "K", "L"]


def load(d):
    with open(os.path.join(RUNS, d, "TPI", "TPI_vars.pkl"), "rb") as f:
        return pickle.load(f)


def agg(tpi, key):
    x = np.asarray(tpi[key], dtype=float)
    return x.reshape(x.shape[0], -1).sum(axis=1) if x.ndim > 1 else x


def pct(a, b):
    return 100 * (a - b) / b


def main():
    out = {}
    rows = []
    for key, (bdir, rdir, label) in REFORMS.items():
        b, r = load(bdir), load(rdir)
        bp = {v: agg(b, v) for v in AGGS + ["agg_pension_outlays", "D", "B", "G", "total_tax_revenue"]}
        rp = {v: agg(r, v) for v in AGGS + ["agg_pension_outlays", "D", "B", "G", "total_tax_revenue"]}
        for hname, t in HORIZONS.items():
            for v in AGGS:
                out[f"{key}{v}{hname}"] = pct(rp[v][t], bp[v][t])
            out[f"{key}PenBase{hname}"] = 100 * bp["agg_pension_outlays"][t] / bp["Y"][t]
            out[f"{key}PenReform{hname}"] = 100 * rp["agg_pension_outlays"][t] / rp["Y"][t]
            out[f"{key}PenDiff{hname}"] = out[f"{key}PenReform{hname}"] - out[f"{key}PenBase{hname}"]
            out[f"{key}RevDiff{hname}"] = 100 * (rp["total_tax_revenue"][t] / rp["Y"][t]
                                                 - bp["total_tax_revenue"][t] / bp["Y"][t])
        out[f"{key}DebtBaseTT"] = bp["D"][20] / bp["Y"][20]
        out[f"{key}DebtReformTT"] = rp["D"][20] / rp["Y"][20]
        out[f"{key}BTT"] = pct(rp["B"][20], bp["B"][20])
        out[f"{key}KEnd"] = pct(rp["K"][-1], bp["K"][-1])
        # Net budget improvement in year 0 (pp of GDP) = revenue gain minus pension change, and per 1% consumption lost
        gain0 = out[f"{key}RevDiffT0"] - out[f"{key}PenDiffT0"]
        out[f"{key}GainT0"] = gain0
        out[f"{key}GainPerC"] = gain0 / -out[f"{key}CT0"]
        rows.append((label, key))
    # Alternative closure (tG1 = 0: purchases adjust from the second year (t = 1), so fiscal gains are spent rather than used to cut
    # debt), from OG-JPN scripts/closure_experiment.py. Compared with the same reform under the default closure.
    closure = {"ageSeventy": "ogjpn_closure_age70_gf", "ctaxTwelve": "ogjpn_closure_ctax12",
               "rrNinety": "ogjpn_closure_rr90"}
    have_closure = all(os.path.exists(os.path.join(RUNS, d, "TPI", "TPI_vars.pkl"))
                       for d in ["ogjpn_closure_base", *closure.values()])
    if have_closure:
        cb = load("ogjpn_closure_base")
        cbp = {v: agg(cb, v) for v in AGGS + ["D", "G", "B", "agg_pension_outlays", "total_tax_revenue"]}
        for key, rdir in closure.items():
            cr = load(rdir)
            crp = {v: agg(cr, v) for v in AGGS + ["D", "G", "B", "agg_pension_outlays", "total_tax_revenue"]}
            gain = 100 * ((crp["total_tax_revenue"][0] - crp["agg_pension_outlays"][0]) / crp["Y"][0]
                          - (cbp["total_tax_revenue"][0] - cbp["agg_pension_outlays"][0]) / cbp["Y"][0])
            out[f"cl{key}GainPerC"] = gain / -pct(crp["C"][0], cbp["C"][0])
            out[f"cl{key}BTT"] = pct(crp["B"][20], cbp["B"][20])
            for hname, t in HORIZONS.items():
                for v in AGGS:
                    out[f"cl{key}{v}{hname}"] = pct(crp[v][t], cbp[v][t])
                out[f"cl{key}GDiff{hname}"] = 100 * (crp["G"][t] / crp["Y"][t] - cbp["G"][t] / cbp["Y"][t])
            out[f"cl{key}DebtBaseTT"] = cbp["D"][20] / cbp["Y"][20]
            out[f"cl{key}DebtReformTT"] = crp["D"][20] / crp["Y"][20]
            out[f"cl{key}DebtDiffTT"] = out[f"cl{key}DebtReformTT"] - out[f"cl{key}DebtBaseTT"]
            out[f"{key}DebtDiffTT"] = out[f"{key}DebtReformTT"] - out[f"{key}DebtBaseTT"]
            # After the closure switch: year 30 and the end of the path, both closures
            dr, db = load(REFORMS[key][1]), load(REFORMS[key][0])
            for hname, t in (("TThirty", 30), ("End", -1)):
                out[f"{key}Y{hname}"] = pct(agg(dr, "Y")[t], agg(db, "Y")[t])
                out[f"cl{key}Y{hname}"] = pct(crp["Y"][t], cbp["Y"][t])
                out[f"{key}K{hname}"] = pct(agg(dr, "K")[t], agg(db, "K")[t])
                out[f"cl{key}K{hname}"] = pct(crp["K"][t], cbp["K"][t])
    # Immediate application (pensions in payment stopped) against the grandfathered central case
    base65 = load("ogjpn_ra_tpi_65")
    for key, rdir in IMMEDIATE.items():
        r = load(rdir)
        for hname, t in HORIZONS.items():
            for v in AGGS:
                out[f"im{key}{v}{hname}"] = pct(agg(r, v)[t], agg(base65, v)[t])
            out[f"im{key}PenReform{hname}"] = 100 * agg(r, "agg_pension_outlays")[t] / agg(r, "Y")[t]
    # Budget gain (revenue minus pension outlays, points of GDP, vs baseline) per percent of consumption lost, both
    # discounted at 2 percent over the first 20 and 50 years. The first year alone is not comparable: a pension age that
    # spares pensions in payment saves nothing in it.
    def pv_ratio(b, r, years):
        yb, yr = agg(b, "Y"), agg(r, "Y")
        gain = np.array([100 * ((agg(r, "total_tax_revenue")[t] - agg(r, "agg_pension_outlays")[t]) / yr[t]
                                - (agg(b, "total_tax_revenue")[t] - agg(b, "agg_pension_outlays")[t]) / yb[t])
                         for t in range(years)])
        cons = np.array([pct(agg(r, "C")[t], agg(b, "C")[t]) for t in range(years)])
        w = 1.02 ** -np.arange(years)
        return float(np.sum(w * gain) / -np.sum(w * cons))

    for key, (bdir, rdir, _) in REFORMS.items():
        out[f"{key}PVTwenty"] = pv_ratio(load(bdir), load(rdir), 20)
        out[f"{key}PVFifty"] = pv_ratio(load(bdir), load(rdir), 50)
    if have_closure:
        for key, rdir in closure.items():
            out[f"cl{key}PVTwenty"] = pv_ratio(load("ogjpn_closure_base"), load(rdir), 20)
            out[f"cl{key}PVFifty"] = pv_ratio(load("ogjpn_closure_base"), load(rdir), 50)
    # Replacement factor (theta) under the age reforms, which also applies to pensions already in payment, and the
    # age-70 reform solved again with the factor held at its baseline value
    def theta(d):
        with open(os.path.join(RUNS, d, "SS", "SS_vars.pkl"), "rb") as fh:
            return np.ravel(pickle.load(fh)["theta"]).astype(float)
    for key, d in IMMEDIATE.items():
        rise = 100 * (theta(d) / theta("ogjpn_ra_tpi_65") - 1)
        out[f"{key}ThetaMin"], out[f"{key}ThetaMax"] = float(rise.min()), float(rise.max())
    held = load("ogjpn_ra_tpi_70_gf_theta")
    for hname, t in HORIZONS.items():
        for v in AGGS:
            out[f"th{v}{hname}"] = pct(agg(held, v)[t], agg(base65, v)[t])
        out[f"thPenReform{hname}"] = 100 * agg(held, "agg_pension_outlays")[t] / agg(held, "Y")[t]
    out["thPVTwenty"] = pv_ratio(base65, held, 20)
    # How long capital stays above its baseline (last year of the first unbroken spell), the early rise in household
    # wealth under the age-70 reform, and the long-run (steady-state) age-70 pension saving with and without the
    # benefit multiple held
    spells = []
    for key in ("ageSixtyEight", "ageSeventy", "rrNinety", "rrEighty", "ctaxTwelve", "ctaxFifteen"):
        bdir, rdir, _ = REFORMS[key]
        above = agg(load(rdir), "K") > agg(load(bdir), "K")
        start = int(np.argmax(above))
        spells.append(start + int(np.argmin(above[start:])) - 1)
    out["kSpellMin"], out["kSpellMax"] = min(spells), max(spells)
    bshare = pct(agg(load("ogjpn_ra_tpi_70_gf"), "B"), agg(base65, "B"))
    out["wealthEarlyMax"] = float(bshare[:20].max())
    out["wealthEarlyLastYear"] = int(np.argmax(bshare < 0)) - 1
    def ss(d):
        with open(os.path.join(RUNS, d, "SS", "SS_vars.pkl"), "rb") as fh:
            return pickle.load(fh)
    sb = ss("ogjpn_ra_tpi_65")
    for tag, d in (("ssMult", "ogjpn_ra_tpi_70_gf"), ("ssHeld", "ogjpn_ra_tpi_70_gf_theta")):
        s = ss(d)
        out[f"{tag}PenSave"] = float(100 * (np.sum(sb["agg_pension_outlays"]) / np.sum(sb["Y"])
                                            - np.sum(s["agg_pension_outlays"]) / np.sum(s["Y"])))
    out["solverRuns"] = len([x for x in set([d for b_, r_, _ in REFORMS.values() for d in (b_, r_)]
                                            + ["ogjpn_closure_base", *closure.values(), *IMMEDIATE.values()])
                             if os.path.isdir(os.path.join(ROOT, "output", "runs_unfixed", x))])
    # Baseline with an approximate macroeconomic slide (OG-JPN scripts/slide_experiment.py)
    sb_ = load("ogjpn_slide_base")
    pen_ = 100 * agg(sb_, "agg_pension_outlays") / agg(sb_, "Y")
    out["slBasePenTZero"], out["slBasePenTTwenty"] = float(pen_[0]), float(pen_[20])
    out["slBasePenTThirtyTwo"], out["slBasePenTSixty"] = float(pen_[32]), float(pen_[60])
    out["basePenTThirtyTwo"] = float(100 * agg(base65, "agg_pension_outlays")[32] / agg(base65, "Y")[32])
    for tag, d in (("slAge", "ogjpn_slide_age70"), ("slCtax", "ogjpn_slide_ctax12"), ("slRr", "ogjpn_slide_rr90")):
        r = load(d)
        out[f"{tag}YTT"] = pct(agg(r, "Y")[20], agg(sb_, "Y")[20])
        out[f"{tag}KTT"] = pct(agg(r, "K")[20], agg(sb_, "K")[20])
        out[f"{tag}PV"] = pv_ratio(sb_, r, 20)
    r = load("ogjpn_slide_age70")
    out["slAgePenDiffTT"] = float(100 * (agg(r, "agg_pension_outlays")[20] / agg(r, "Y")[20]) - pen_[20])
    def sspen(d):
        with open(os.path.join(RUNS, d, "SS", "SS_vars.pkl"), "rb") as fh:
            v = pickle.load(fh)
        return float(100 * np.sum(v["agg_pension_outlays"]) / np.sum(v["Y"]))
    out["slSSPenSave"] = sspen("ogjpn_slide_base") - sspen("ogjpn_slide_age70")
    # Numerical accuracy: resource-constraint error relative to output, at t=2 and t=120 (known OG-Core issues,
    # common to baseline and reform) and the largest elsewhere, over every transition used in the paper.
    dirs = sorted({d for b_, r_, _ in REFORMS.values() for d in (b_, r_)})
    if have_closure:
        dirs += ["ogjpn_closure_base", *closure.values()]
    dirs += [*IMMEDIATE.values(), "ogjpn_ra_tpi_70_gf_theta",
             *(f"ogjpn_slide_{n}" for n in ("base", "age70", "ctax12", "rr90"))]
    two, other, euler = [], [], []
    for d in dirs:
        v = load(d)
        # Household first-order conditions. The runs switch off OG-Core's strict checks (for the two known
        # resource-constraint years), which also switches off its Euler check, so enforce it here: no number is
        # generated from a run in which any household problem did not converge.
        err = max(np.nanmax(np.abs(np.asarray(v[k], float))) for k in ("euler_savings", "euler_labor_leisure"))
        if not err < 1e-5:
            raise SystemExit(f"{d}: household Euler error {err:.2e} exceeds 1e-5; re-solve before using it")
        euler.append(err)
        rc = np.abs(np.asarray(v["resource_constraint_error"], float)).ravel()
        yy = np.asarray(v["Y"], float).ravel()
        rel = rc / yy[: len(rc)]
        two.append(rel[2])
        other.append(np.delete(rel, [2, 120]).max())
    out["rcTwoPct"] = 100 * max(two)
    out["rcOtherPPM"] = 1e6 * max(other)
    out["rcRuns"] = len(dirs)
    # Purchases/GDP and debt/GDP in the two baselines, and purchases in the default-closure reforms in year 20
    # (the first year in which OG-Core's closure rule applies)
    if have_closure:
        for pre, d in (("def", "ogjpn_ra_tpi_65"), ("cl", "ogjpn_closure_base")):
            v = load(d)
            g, dd, yy = agg(v, "G"), agg(v, "D"), agg(v, "Y")
            for hname, t in (("TZero", 0), ("TOne", 1), ("TTen", 10), ("TTwenty", 20)):
                out[f"{pre}BaseG{hname}"] = 100 * g[t] / yy[t]
            out[f"{pre}BaseDebtYTwenty"] = dd[20] / yy[20]
        db = load("ogjpn_ra_tpi_65")
        for key in closure:
            dr, bb = load(REFORMS[key][1]), load(REFORMS[key][0])
            out[f"{key}GDiffTT"] = 100 * (agg(dr, "G")[20] / agg(dr, "Y")[20] - agg(bb, "G")[20] / agg(bb, "Y")[20])
    # How far the solver changes move results: compare with the first solutions (some households unconverged),
    # kept in output/runs_unfixed/
    old_runs = os.path.join(ROOT, "output", "runs_unfixed")
    if os.path.isdir(old_runs):
        worst = 0.0
        for d in [x for x in dirs if os.path.isdir(os.path.join(old_runs, x))]:
            with open(os.path.join(old_runs, d, "TPI", "TPI_vars.pkl"), "rb") as fh:
                prev = pickle.load(fh)
            cur = load(d)
            for k in ["Y", "C", "K", "L", "I", "G", "D", "total_tax_revenue", "agg_pension_outlays", "r", "w", "B"]:
                x, y = np.ravel(prev[k]).astype(float), np.ravel(cur[k]).astype(float)
                worst = max(worst, 100 * np.nanmax(np.abs(y / x - 1)))
        out["solverMaxDiffPct"] = worst
    out["eulerExp"] = int(np.floor(np.log10(max(euler))))
    # Baseline facts (from the pension-age baseline; all three baselines share the calibration)
    base = load("ogjpn_ra_tpi_65")
    Y = agg(base, "Y")
    out["basePenTZero"] = 100 * agg(base, "agg_pension_outlays")[0] / Y[0]
    out["basePenTTwenty"] = 100 * agg(base, "agg_pension_outlays")[20] / Y[20]
    out["baseDebtTTwenty"] = agg(base, "D")[20] / Y[20]

    # Steady-state sensitivity ranges (credible settings: baseline G/Y >= 0), from M1 CSVs
    res = pd.read_csv(os.path.join(M1, "sensitivity_ss.csv"))
    mom = pd.read_csv(os.path.join(M1, "baseline_moments.csv"))
    bad = mom.loc[mom["G_Y"] < 0, "setting"].tolist()
    ok = res[(res["status"] == "ok") & (~res["setting"].isin(bad))].copy()
    ok["pen"] = 100 * (ok["reform_pension_Y"] - ok["base_pension_Y"])
    ok["rev"] = 100 * (ok["reform_revenue_Y"] - ok["base_revenue_Y"])
    names = {"age70": "ssAgeSeventy", "ctax12": "ssCtaxTwelve", "rr90": "ssRrNinety"}
    for rk, nm in names.items():
        s = ok[ok["reform"] == rk]
        for col, short in [("pen", "Pen"), ("rev", "Rev"), ("dY_pct", "Y"), ("dC_pct", "C"),
                           ("dK_pct", "K"), ("dL_pct", "L")]:
            out[f"{nm}{short}Min"] = s[col].min()
            out[f"{nm}{short}Max"] = s[col].max()
        # Pension cuts as positive numbers for "lowers ... by X to Y points"
        out[f"{nm}PenCutLo"] = -s["pen"].max()
        out[f"{nm}PenCutHi"] = -s["pen"].min()
    d = mom[mom["setting"] == "default"].iloc[0]
    out["defCYPct"] = 100 * d["C_Y"]
    out["defRevPct"] = 100 * d["revenue_Y"]
    out["defKY"] = d["K_Y"]
    out["defRPct"] = 100 * d["r"]
    out["defPenSSPct"] = 100 * d["pension_Y"]
    # Foreign share of new debt (zeta_D) check: largest change in any reform effect vs default
    zr = pd.read_csv(os.path.join(ROOT, "output", "m2", "zeta", "sensitivity_ss.csv"))
    zr = zr[zr["status"] == "ok"].copy()
    zr["pen"] = 100 * (zr["reform_pension_Y"] - zr["base_pension_Y"])
    zr["rev"] = 100 * (zr["reform_revenue_Y"] - zr["base_revenue_Y"])
    cols = ["dY_pct", "dC_pct", "dK_pct", "dL_pct", "pen", "rev"]
    dflt = zr[zr["setting"] == "default"].set_index("reform")[cols]
    diffs = [(zr[zr["setting"] == s_].set_index("reform")[cols] - dflt).abs().to_numpy().max()
             for s_ in ["zeta_D_low", "zeta_D_high"]]
    out["zetaMaxDiff"] = float(max(diffs))
    out["ssSettings"] = int((mom["status"] == "ok").sum())
    out["ssCredSettings"] = int(((mom["status"] == "ok") & (~mom["setting"].isin(bad))).sum())
    allok = res[res["status"] == "ok"].copy()
    allok["pen"] = 100 * (allok["reform_pension_Y"] - allok["base_pension_Y"])
    out["ssAgeSeventyPenCutHiAll"] = -allok.loc[allok["reform"] == "age70", "pen"].min()
    # Steady-state household wealth / GDP in the baseline (B/Y), from the saved baseline steady state
    with open(os.path.join(RUNS, "ogjpn_ra_tpi_65", "SS", "SS_vars.pkl"), "rb") as fh:
        ss = pickle.load(fh)
    out["defBY"] = float(np.sum(ss["B"]) / np.sum(ss["Y"]))
    # Consumption-tax revenue per point: model (first-year revenue gain of the 12% reform / 2 points, at FY2023 GDP)
    # against data (FY2024 budget national consumption tax 23.8 tn yen for 7.8 of the 10 points; MOF, NTA).
    from ogjpn import wealth
    gdp_tn = float(wealth.SNA_FY2023_NOMINAL_GDP)
    out["ctaxModelPerPointTn"] = out["ctaxTwelveRevDiffT0"] / 2 / 100 * gdp_tn
    out["ctaxDataPerPointTn"] = 23.8 / 7.8
    out["ctaxOverPct"] = 100 * (out["ctaxModelPerPointTn"] / out["ctaxDataPerPointTn"] - 1)
    # Wealth by age at year 20, age-70 reform: per-person savings (b_s weighted by lambdas) and population weights
    with open(os.path.join(RUNS, "ogjpn_ra_tpi_65", "model_params.pkl"), "rb") as fh:
        p = pickle.load(fh)
    lam = np.asarray(p.lambdas, dtype=float).ravel()
    pop = np.asarray(p.omega, dtype=float)[20]
    pop = pop.sum(axis=1) if pop.ndim == 2 else pop
    ages = np.arange(int(p.starting_age) + 1, int(p.starting_age) + 1 + pop.size)
    bb = np.asarray(load("ogjpn_ra_tpi_65")["b_s"], dtype=float)[20] @ lam
    rb = np.asarray(load("ogjpn_ra_tpi_70_gf")["b_s"], dtype=float)[20] @ lam
    with np.errstate(divide="ignore", invalid="ignore"):
        pc = 100 * (rb - bb) / bb
    totb = (bb * pop).sum()
    o70 = ages >= 70
    u65 = ages < 65
    out["wealthMinPct"] = float(np.nanmin(pc))
    out["wealthMinAge"] = int(ages[np.nanargmin(pc)])
    out["wealthLastUpAge"] = int(ages[np.where(np.nan_to_num(pc) > 0)[0][np.where(np.nan_to_num(pc) > 0)[0] < 50].max()])
    up = np.where(np.nan_to_num(pc) > 0)[0]
    out["wealthTurnUpAge"] = int(ages[up[up > 50].min()]) if (up > 50).any() else int(ages[-1])
    out["wealthShareSeventyPlus"] = 100 * (bb * pop)[o70].sum() / totb
    out["wealthContribSeventyPlus"] = 100 * ((rb - bb) * pop)[o70].sum() / totb
    out["wealthContribUnderSixtyFive"] = 100 * ((rb - bb) * pop)[u65].sum() / totb
    # Size ratios used in the text
    out["ageRatioPct"] = 100 * out["ageSixtyEightPenDiffT20"] / out["ageSeventyPenDiffT20"]
    out["rrRatio"] = out["rrEightyPenDiffT20"] / out["rrNinetyPenDiffT20"]
    out["ssReformRuns"] = int((res["status"] == "ok").sum())

    # Absolute values for text that states the direction in words ("falls by", "lower by")
    for k in list(out):
        if isinstance(out[k], float):
            out[k + "Abs"] = abs(out[k])
    os.makedirs(GEN, exist_ok=True)
    os.makedirs(os.path.join(ROOT, "output", "m2"), exist_ok=True)
    with open(os.path.join(ROOT, "output", "m2", "numbers.json"), "w") as f:
        json.dump(out, f, indent=1, default=float)

    def fmt(k, v):
        if isinstance(v, (int, np.integer)):
            return str(v)
        nd = 2 if ("Debt" in k) else 1
        return f"{v:.{nd}f}"

    lines = ["% AUTO-GENERATED by code/m2_numbers.py. Do not edit.",
             "\\makeatletter",
             "\\newcommand{\\num}[1]{\\@ifundefined{num@#1}{\\textbf{??#1??}}{\\csname num@#1\\endcsname}}"]
    for k, v in out.items():
        lines.append(f"\\expandafter\\def\\csname num@{k}\\endcsname{{{fmt(k, v)}}}")
    lines.append("\\makeatother")
    with open(os.path.join(GEN, "numbers.tex"), "w") as f:
        f.write("\n".join(lines) + "\n")

    # Transition table
    t = ["% AUTO-GENERATED by code/m2_numbers.py. Do not edit.",
         "\\begin{table}[t]\\centering\\small",
         "\\caption{Transition-path effects of each reform (percent change from the baseline path; pension bill in "
         "percent of GDP)}\\label{tab:tpi}",
         "\\begin{tabular}{llrrrrr}\\toprule",
         "Reform & Year & $Y$ & $C$ & $K$ & $L$ & Pension/GDP (base $\\to$ reform)\\\\\\midrule"]
    for label, key in rows:
        for i, (hname, tt) in enumerate(HORIZONS.items()):
            lab = label if i == 0 else ""
            vals = " & ".join(f"{out[f'{key}{v}{hname}']:+.2f}" for v in AGGS)
            t.append(f"{lab} & +{tt} & {vals} & {out[f'{key}PenBase{hname}']:.1f} $\\to$ "
                     f"{out[f'{key}PenReform{hname}']:.1f}\\\\")
        t.append("\\addlinespace")
    t += ["\\bottomrule\\end{tabular}",
          "\\par\\smallskip\\footnotesize Source: OG-Japan transition-path solutions; Year is years after the reform "
          "starts in 2025. Government purchases are a fixed share of GDP in years 0 to 19, so fiscal gains reduce debt; from year 20 purchases adjust to return debt to its target.",
          "\\end{table}"]
    with open(os.path.join(GEN, "tab_tpi.tex"), "w") as f:
        f.write("\n".join(t) + "\n")
    # Closure comparison table
    if have_closure:
        tc = ["% AUTO-GENERATED by code/m2_numbers.py. Do not edit.",
              "\\begin{table}[t]\\centering\\small",
              "\\caption{The same reforms when the government spends the fiscal gain "
              "instead of using it to cut debt. Percent change from each closure's own baseline, 10 and 20 years "
              "after the reform; debt is the change in the debt/GDP ratio in year +20}\\label{tab:closure}",
              "\\resizebox{\\linewidth}{!}{%",
              "\\begin{tabular}{llrrrrrrr}\\toprule",
              " & & \\multicolumn{3}{c}{Year +10} & \\multicolumn{3}{c}{Year +20} & \\\\",
              "Reform & Fiscal gain & $Y$ & $C$ & $K$ & $Y$ & $C$ & $K$ & $\\Delta$ Debt/GDP\\\\\\midrule"]

        def f2(x):
            return f"{x:+.2f}".replace("-0.00", "0.00").replace("+0.00", "0.00")

        for label, key in rows:
            if key not in closure:
                continue
            for name, pre in (("Cuts debt", ""), ("Is spent", "cl")):
                vals = [out[f"{pre}{key}{v}{h}"] for h in ("T10", "T20") for v in ("Y", "C", "K")]
                debt = out[f"{pre}{key}DebtDiffTT"]
                tc.append(f"{label if not pre else ''} & {name} & " + " & ".join(f2(x) for x in vals)
                          + f" & {f2(debt)}\\\\")
            tc.append("\\addlinespace")
        tc += ["\\bottomrule\\end{tabular}}",
               "\\par\\smallskip\\footnotesize Source: OG-Japan transition paths. ``Cuts debt'' is the default "
               "rule (purchases a fixed share of GDP in years 0 to 19, adjusting from year 20, $t_{G1}=20$); under ``Is spent'' ($t_{G1}=0$) "
               "purchases start adjusting in the second year, in the baseline as well as in the reform.",
               "\\end{table}"]
        with open(os.path.join(GEN, "tab_closure.tex"), "w") as f:
            f.write("\n".join(tc) + "\n")
    # Robustness table (credible settings)
    lab = {"ssAgeSeventy": "Pension age 65 to 70", "ssCtaxTwelve": "Consumption tax 10 to 12\\%",
           "ssRrNinety": "Replacement rate $\\times$0.9"}
    tr = ["% AUTO-GENERATED by code/m2_numbers.py. Do not edit.",
          "\\begin{table}[t]\\centering\\small",
          "\\caption{Steady-state effects across parameter settings: minimum to maximum over the credible settings}"
          "\\label{tab:robust}",
          "\\resizebox{\\linewidth}{!}{%",
          "\\begin{tabular}{lcccccc}\\toprule",
          "Reform & Pension/GDP (pp) & Revenue/GDP (pp) & $Y$ (\\%) & $C$ (\\%) & $K$ (\\%) & $L$ (\\%)\\\\\\midrule"]
    for nm, l in lab.items():
        cells = " & ".join(f"{out[nm + c + 'Min']:+.2f} to {out[nm + c + 'Max']:+.2f}"
                           for c in ["Pen", "Rev", "Y", "C", "K", "L"])
        tr.append(f"{l} & {cells}\\\\")
    tr += ["\\bottomrule\\end{tabular}}",
           f"\\par\\smallskip\\footnotesize Source: {out['ssSettings']} OG-Japan steady states and "
           f"{out['ssReformRuns']} reform solutions; one parameter moved at a time. Settings whose baseline has "
           "negative government purchases are excluded.",
           "\\end{table}"]
    with open(os.path.join(GEN, "tab_robust.tex"), "w") as f:
        f.write("\n".join(tr) + "\n")
    # Validation table: model values generated here; Japan values are sourced data (see OG-JPN validation chapter)
    tv = ["% AUTO-GENERATED by code/m2_numbers.py. Do not edit.",
          "\\begin{table}[t]\\centering\\small",
          "\\caption{OG-Japan against Japan's data}\\label{tab:valid}",
          "\\begin{tabular}{lrl}\\toprule",
          "Moment & Model & Japan (source)\\\\\\midrule",
          f"Pension outlays / GDP, first year (\\%) & {out['basePenTZero']:.1f} & 10.4 (MHLW, FY2022 budget)\\\\",
          f"Tax revenue / GDP (\\%) & {out['defRevPct']:.1f} & 34.4 (OECD Revenue Statistics, 2022)\\\\",
          f"Consumption / GDP (\\%) & {out['defCYPct']:.1f} & 53--55 (World Bank, 2019--2024)\\\\",
          f"Capital / GDP & {out['defKY']:.2f} & 5.4 (Penn World Table, via FRED)\\\\",
          f"Interest rate (\\%) & {out['defRPct']:.1f} & 0.7--1.5 (10-year government bond; MOF)\\\\",
          "Government debt / GDP & 2.00 (input) & 2.14 (IMF WEO, 2024)\\\\",
          "\\bottomrule\\end{tabular}",
          "\\par\\smallskip\\footnotesize Model values are steady-state values except the first-year pension share, "
          "which is from the baseline transition path.",
          "\\end{table}"]
    with open(os.path.join(GEN, "tab_valid.tex"), "w") as f:
        f.write("\n".join(tv) + "\n")
    print(f"wrote {len(out)} numbers")


if __name__ == "__main__":
    main()
