"""Export value (PPML on US$) and export unit value (OLS on log US$/kg, months with positive exports) for the fully
listed lines, by wave, with randomization inference on the cluster-robust t-statistic (499 draws; W4 all 435).
Output: results/tables/value_unit_value.csv"""
import numpy as np
import pandas as pd

from common import EFF, SEED, TAB, assignments, fit, fit_ols_luv, load_units, pct, stack

rng = np.random.default_rng(SEED)
S0 = stack(load_units(), ("full",))
rows = []
for w in EFF:
    d = S0[S0["stack"] == w]
    units = sorted(d.unit.unique())
    tr = sorted(d[d.D == 1].unit.unique())
    combos, exhaustive = assignments(units, len(tr), 499, rng)
    for lab, f in [("value_usd", lambda tt: fit(d, list(tt), y="usd", vcov={"CRV1": "unit"})[:3]),
                   ("unit_value", lambda tt: fit_ols_luv(d, list(tt)))]:
        b, se, t = f(tr)
        dr = np.array([f(c) for c in combos], dtype=float)
        bb, tt = dr[:, 0][np.isfinite(dr[:, 0])], dr[:, 2][np.isfinite(dr[:, 2])]
        rows.append(dict(outcome=lab, wave=w, n_treated=len(tr), beta=b, pct=pct(b), se_crv1=se,
                         p_ri_beta=(np.abs(bb) >= abs(b) - 1e-12).mean(), p_ri_t=(np.abs(tt) >= abs(t) - 1e-12).mean(),
                         draws=len(combos), exhaustive=exhaustive))
        print(rows[-1], flush=True)
pd.DataFrame(rows).to_csv(TAB / "value_unit_value.csv", index=False)
