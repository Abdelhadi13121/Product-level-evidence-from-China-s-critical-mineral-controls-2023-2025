"""Randomization inference for the fully listed lines, by wave (Young 2019).
The treated label is reassigned among all products of the stack, keeping the number of treated lines fixed
(all assignments when there are at most 999, else 999 random draws). For each assignment:
  beta from the baseline model; its cluster-robust t-statistic; beta from the equal-weighted outcome
  (monthly kg divided by the line's mean over months -24..-1); beta from data collapsed to one pre and one post total.
p-values: share of assignments with a statistic at least as large in absolute value as the actual one.
Output: results/tables/randomization_inference.csv"""
import numpy as np
import pandas as pd
import pyfixest as pf

from common import EFF, SEED, TAB, assignments, fit, load_units, pct, stack

NDRAW = 999
rng = np.random.default_rng(SEED)
S0 = stack(load_units(), ("full",))
pre = S0[(S0.et < 0) & (S0.et >= -24)].groupby("us").kg.mean()
S0["kgn"] = S0.kg / S0.us.map(pre)
S0 = S0[np.isfinite(S0.kgn)]


def collapsed(d):
    c = d[(d.et <= -3) | (d.et >= 0)].assign(per=lambda x: np.where(x.et >= 0, "post", "pre"))
    c = c.groupby(["unit", "per"], as_index=False).kg.sum()
    c["unit"] = c.unit.astype("string")
    c["per"] = c.per.astype("string")
    return c


def fit_collapsed(c, tr):
    cc = c.assign(post=(c.unit.isin(tr) & (c.per == "post")).astype(int))
    try:
        return pf.fepois("kg ~ post | unit + per", data=cc, vcov="iid").coef()["post"]
    except Exception:
        return np.nan


rows = []
for w in EFF:
    d = S0[S0["stack"] == w]
    units = sorted(d.unit.unique())
    tr = sorted(d[d.D == 1].unit.unique())
    combos, exhaustive = assignments(units, len(tr), NDRAW, rng)
    c = collapsed(d)

    def stats(tt):
        b, _, t, *_ = fit(d, tt, vcov={"CRV1": "unit"})
        return b, t, fit(d, tt, y="kgn")[0], fit_collapsed(c, tt)

    obs = stats(tr)
    dr = np.array([stats(x) for x in combos], dtype=float)
    p = []
    for j in range(4):
        x = dr[:, j][np.isfinite(dr[:, j])]
        p.append((np.abs(x) >= abs(obs[j]) - 1e-12).mean())
    rows.append(dict(wave=w, n_treated=len(tr), n_pool=len(units), draws=len(combos), exhaustive=exhaustive,
                     beta=obs[0], pct=pct(obs[0]), p_ri_beta=p[0], p_ri_t=p[1],
                     beta_eqw=obs[2], pct_eqw=pct(obs[2]), p_ri_eqw=p[2],
                     beta_collapsed=obs[3], pct_collapsed=pct(obs[3]), p_ri_collapsed=p[3]))
    print(rows[-1], flush=True)
pd.DataFrame(rows).to_csv(TAB / "randomization_inference.csv", index=False)
