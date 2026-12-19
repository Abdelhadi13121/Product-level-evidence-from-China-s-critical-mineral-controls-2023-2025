"""Baseline model by wave: export quantity (kg) and value (US$), PPML, product-by-stack and
month-by-stack fixed effects, 28 comparison products, months -24..+12. Cluster-robust (product) standard errors
are reported for reference only; inference is by randomization (08) and placebo dates (09).
Output: results/tables/baseline_by_wave.csv"""
import pandas as pd

from common import EFF, TAB, fit, load_units, pct, stack

U = load_units()
S = stack(U, ("full",))
rows = []
for w in EFF:
    d = S[S["stack"] == w]
    tr = sorted(d[d.D == 1].unit.unique())
    sh = d[(d.D == 1) & (d.et >= -12) & (d.et < 0)].groupby("unit").kg.sum()
    sh = sh / sh.sum()
    for y in ["kg", "usd"]:
        b, se, t, a, ase, n = fit(d, tr, y=y, vcov={"CRV1": "unit"})
        rows.append(dict(wave=w, outcome=y, n_treated=len(tr), n_comparison=d[d.D == 0].unit.nunique(),
                         eff_n_treated=1 / (sh ** 2).sum(), beta=b, se_crv1=se, pct=pct(b),
                         ant=a, ant_se_crv1=ase, N=n))
R = pd.DataFrame(rows)
R.to_csv(TAB / "baseline_by_wave.csv", index=False)
print(R.round(3).to_string(index=False))
