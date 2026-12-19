"""Shared paths, constants and estimation helpers used by every analysis script."""
from pathlib import Path
import warnings

import numpy as np
import pandas as pd
import pyfixest as pf

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
REF = ROOT / "data" / "reference"
PROC = ROOT / "data" / "processed"
RES = ROOT / "results"
TAB = RES / "tables"
FIG = RES / "figures"
for _p in (PROC, TAB, FIG):
    _p.mkdir(parents=True, exist_ok=True)

# Month in which each licensing requirement took effect (W1-W5)
EFF = {"W1": "2023-08", "W2": "2023-12", "W3": "2024-09", "W4": "2025-02", "W5": "2025-04"}
SEED = 20261219


def to_period(s):
    """'YYYYMM' strings -> monthly PeriodIndex."""
    s = pd.Series(s).astype(str)
    return pd.PeriodIndex(s.str[:4] + "-" + s.str[4:6], freq="M")


def load_units():
    """Product-month panel: treated HS8 lines (with legal status) and the 28 comparison HS6 products."""
    T = pd.read_csv(PROC / "treated_hs8_month.csv", dtype={"hs8": str, "period": str})
    L = pd.read_csv(PROC / "hs8_legal_status.csv", dtype=str)
    C = pd.read_csv(PROC / "comparison_hs6_month.csv", dtype={"hs6": str, "period": str})
    T = T.merge(L[["hs8", "element", "wave", "legal_status"]], on="hs8")
    T = T[T.legal_status != "pre2022"]
    cols = ["unit", "period", "kg", "usd", "wave", "legal_status"]
    U = pd.concat([T.assign(unit=T.hs8)[cols],
                   C.assign(unit="C" + C.hs6, wave="none", legal_status="outside_control")[cols]],
                  ignore_index=True)
    U["t"] = to_period(U.period)
    return U


def stack(units, treat_status=("full",), pre=24, post=12, eff=None, ctrl="outside_control"):
    """Stacked panel: for each wave, the wave's lines with the given legal status (D=1) and the comparison
    units (D=0), months e-pre..e+post. Units with no exports in their window are dropped (no PPML information)."""
    eff = eff or EFF
    out = []
    for w, e in eff.items():
        e = pd.Period(e, freq="M")
        win = (units.t >= e - pre) & (units.t <= e + post)
        tr = units[win & (units.wave == w) & units.legal_status.isin(treat_status)].assign(D=1)
        if ctrl == "outside_control":
            co = units[win & (units.legal_status == "outside_control")].assign(D=0)
        else:  # unlisted lines of the wave's own families
            co = units[win & (units.wave == w) & (units.legal_status == "none")].assign(D=0)
        s = pd.concat([tr, co])
        s["stack"] = w
        s["et"] = (s.t - e).apply(lambda x: x.n)
        out.append(s)
    S = pd.concat(out, ignore_index=True)
    S["us"] = S["unit"] + "_" + S["stack"]
    S["ms"] = S["period"] + "_" + S["stack"]
    S = S[S.groupby("us").kg.transform("sum") > 0]
    for c in ["us", "ms", "unit", "stack", "period"]:
        S[c] = S[c].astype("string")
    return S.reset_index(drop=True)


def fit(d, treated, y="kg", vcov="iid"):
    """Baseline model: y ~ post + ant | unit x stack + month x stack, PPML. Returns (beta, se, t, ant, ant_se, N)."""
    Dv = d.unit.isin(treated).astype(int).values
    dd = d.assign(post=Dv * (d.et.values >= 0), ant=Dv * np.isin(d.et.values, [-2, -1]))
    try:
        m = pf.fepois(f"{y} ~ post + ant | us + ms", data=dd, vcov=vcov)
        t = m.tidy()
        return (t.loc["post", "Estimate"], t.loc["post", "Std. Error"], t.loc["post", "t value"],
                t.loc["ant", "Estimate"], t.loc["ant", "Std. Error"], m._N)
    except Exception:
        return (np.nan,) * 6


def fit_ols_luv(d, treated):
    """OLS of log unit value on post + ant, months with positive exports. Returns (beta, se, t)."""
    Dv = d.unit.isin(treated).astype(int).values
    dd = d.assign(post=Dv * (d.et.values >= 0), ant=Dv * np.isin(d.et.values, [-2, -1]))
    dd = dd[(dd.kg > 0) & (dd.usd > 0)].assign(luv=lambda x: np.log(x.usd / x.kg))
    try:
        m = pf.feols("luv ~ post + ant | us + ms", data=dd, vcov={"CRV1": "unit"})
        t = m.tidy()
        return t.loc["post", "Estimate"], t.loc["post", "Std. Error"], t.loc["post", "t value"]
    except Exception:
        return np.nan, np.nan, np.nan


def assignments(units, k, ndraw, rng):
    """All assignments of k treated units when there are at most ndraw of them, else ndraw random draws."""
    import itertools, math
    if math.comb(len(units), k) <= ndraw:
        return list(itertools.combinations(units, k)), True
    return [tuple(rng.choice(units, k, replace=False)) for _ in range(ndraw)], False


def pct(b):
    return 100 * (np.exp(b) - 1)
