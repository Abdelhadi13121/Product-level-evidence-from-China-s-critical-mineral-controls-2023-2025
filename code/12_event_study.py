"""Event-study coefficients (three-month bins of event time, reference bin months -6..-4) for the fully listed lines,
with pointwise randomization bands (2.5th and 97.5th percentiles over 199 random reassignments of the treatment label).
Joint tests of the six pre-period bins: cluster-robust Wald statistic and sum of squared coefficients, each with a
randomization p-value (999 draws; W4 all 435 assignments). Randomization test of a linear pre-trend (months -24..-3).
Outputs: results/tables/event_study_bins.csv, pretrend_tests.csv"""
import numpy as np
import pandas as pd
import pyfixest as pf
from scipy.stats import chi2

from common import EFF, SEED, TAB, assignments, load_units, pct, stack

S0 = stack(load_units(), ("full",))
S0["bin"] = np.floor(S0.et / 3).astype(int)
BINS = [b for b in range(-8, 5) if b != -2]
PRE = [b for b in range(-8, -2)]


def es(d, tr, vcov="iid"):
    Dv = d.unit.isin(tr).values
    X = {f"b{b + 20}": ((d.bin.values == b) & Dv).astype(int) for b in BINS}
    try:
        return pf.fepois("kg ~ " + "+".join(X) + " | us + ms", data=d.assign(**X), vcov=vcov)
    except Exception:
        return None


def coefs(m):
    c = m.coef() if m is not None else pd.Series(dtype=float)
    return np.array([c.get(f"b{b + 20}", np.nan) for b in BINS])


def pre_stats(m):
    names = list(m._coefnames)
    pre = [f"b{b + 20}" for b in PRE if f"b{b + 20}" in names]
    idx = [names.index(p) for p in pre]
    b = m.coef()[pre].values
    V = m._vcov[np.ix_(idx, idx)]
    return float(b @ np.linalg.pinv(V) @ b), float((b ** 2).sum()), len(b)


rng = np.random.default_rng(SEED)
bins, tests = [], []
for w in EFF:
    d = S0[S0["stack"] == w]
    units = sorted(d.unit.unique())
    tr = sorted(d[d.D == 1].unit.unique())
    # bands
    est = coefs(es(d, tr))
    draws = np.array([coefs(es(d, list(rng.choice(units, len(tr), replace=False)))) for _ in range(199)])
    lo, hi = np.nanpercentile(draws, 2.5, axis=0), np.nanpercentile(draws, 97.5, axis=0)
    for j, b in enumerate(BINS):
        bins.append(dict(wave=w, bin=b, month_start=3 * b, coef=est[j], ri_lo=lo[j], ri_hi=hi[j]))
    bins.append(dict(wave=w, bin=-2, month_start=-6, coef=0.0, ri_lo=0.0, ri_hi=0.0))
    # joint pre-period tests
    W0, SS0, k = pre_stats(es(d, tr, {"CRV1": "unit"}))
    combos, exhaustive = assignments(units, len(tr), 999, rng)
    res = []
    for c in combos:
        m = es(d, list(c), {"CRV1": "unit"})
        if m is not None:
            res.append(pre_stats(m)[:2])
    res = np.array(res)
    res = res[np.isfinite(res).all(1)]
    # linear pre-trend, months -24..-3
    dp = d[d.et <= -3].assign(tt=lambda x: x.et / 12)

    def slope(tt):
        try:
            return pf.fepois("kg ~ x | us + ms", data=dp.assign(x=dp.unit.isin(tt).astype(int) * dp.tt),
                             vcov="iid").coef()["x"]
        except Exception:
            return np.nan

    s0 = slope(tr)
    ss = np.array([slope(list(c)) for c in combos])
    ss = ss[np.isfinite(ss)]
    tests.append(dict(wave=w, pre_bins=" ".join(f"{x:+.2f}" for x in est[:len(PRE)]),
                      wald_crv1=W0, p_chi2=1 - chi2.cdf(W0, k), p_ri_wald=(res[:, 0] >= W0 - 1e-9).mean(),
                      sumsq=SS0, p_ri_sumsq=(res[:, 1] >= SS0 - 1e-12).mean(),
                      slope_per_year=s0, pct_per_year=pct(s0), p_ri_slope=(np.abs(ss) >= abs(s0)).mean(),
                      draws=len(res), exhaustive=exhaustive))
    print(tests[-1], flush=True)
pd.DataFrame(bins).sort_values(["wave", "bin"]).to_csv(TAB / "event_study_bins.csv", index=False)
pd.DataFrame(tests).to_csv(TAB / "pretrend_tests.csv", index=False)
