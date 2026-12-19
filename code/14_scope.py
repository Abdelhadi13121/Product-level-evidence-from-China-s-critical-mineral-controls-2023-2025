"""Scope of the controls: the baseline model with the partially listed lines, and with the unlisted lines of the same
families, in place of the fully listed lines; randomization inference on beta and on the t-statistic (499 draws,
or all assignments when fewer). Placebo-date counts for these groups come from 09_placebo_dates.py.
Output: results/tables/scope_partial_unlisted.csv"""
import numpy as np
import pandas as pd

from common import EFF, SEED, TAB, assignments, fit, load_units, pct, stack

rng = np.random.default_rng(SEED)
U = load_units()
rows = []
for status in ["partial", "none"]:
    S0 = stack(U, (status,))
    for w in EFF:
        d = S0[S0["stack"] == w]
        tr = sorted(d[d.D == 1].unit.unique())
        if not tr:
            continue
        units = sorted(d.unit.unique())
        combos, exhaustive = assignments(units, len(tr), 499, rng)
        b, se, t, *_ = fit(d, tr, vcov={"CRV1": "unit"})
        dr = np.array([fit(d, list(c), vcov={"CRV1": "unit"})[:3] for c in combos], dtype=float)
        bb, tt = dr[:, 0][np.isfinite(dr[:, 0])], dr[:, 2][np.isfinite(dr[:, 2])]
        rows.append(dict(group=status, wave=w, n_treated=len(tr), beta=b, pct=pct(b), se_crv1=se,
                         p_ri_beta=(np.abs(bb) >= abs(b) - 1e-12).mean(), p_ri_t=(np.abs(tt) >= abs(t) - 1e-12).mean(),
                         draws=len(combos), exhaustive=exhaustive))
        print(rows[-1], flush=True)
pd.DataFrame(rows).to_csv(TAB / "scope_partial_unlisted.csv", index=False)
