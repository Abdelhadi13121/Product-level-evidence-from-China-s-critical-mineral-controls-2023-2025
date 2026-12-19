"""Placebo control dates. For each wave the actual fully listed lines are kept and the effective date is moved to
every month f from 2020-01 to e-15, so that the placebo window (f-12..f+12) ends before the true anticipation months.
The baseline model is estimated with a 12-month pre-period at the actual and at every placebo date. Placebo windows
overlap, so the result is reported as the number of placebo dates with an estimate at least as large in absolute
value as the actual one. Also run for the partially listed and unlisted groups (used in 14_scope.py).
Outputs: results/tables/placebo_dates_summary.csv, placebo_dates_<group>_<wave>.csv"""
import numpy as np
import pandas as pd

from common import EFF, TAB, fit, load_units, pct, stack

U = load_units()
rows = []
for status in ["full", "partial", "none"]:
    for w, e in EFF.items():
        ep = pd.Period(e, freq="M")
        Sa = stack(U, (status,), pre=12, post=12, eff={w: e})
        tr = sorted(Sa[Sa.D == 1].unit.unique())
        if not tr:
            continue
        b_act = fit(Sa, tr)[0]
        bs = []
        for f in pd.period_range("2020-01", str(ep - 15), freq="M"):
            Sf = stack(U, (status,), pre=12, post=12, eff={w: str(f)})
            trf = sorted(Sf[Sf.D == 1].unit.unique())
            if trf:
                bs.append((str(f), fit(Sf, trf)[0]))
        B = pd.DataFrame(bs, columns=["placebo_month", "beta"]).dropna()
        B.to_csv(TAB / f"placebo_dates_{status}_{w}.csv", index=False)
        rows.append(dict(group=status, wave=w, n_treated=len(tr), beta_actual=b_act, pct_actual=pct(b_act),
                         n_placebo_dates=len(B), n_as_large=int((np.abs(B.beta) >= abs(b_act)).sum()),
                         placebo_min_pct=pct(B.beta.min()), placebo_max_pct=pct(B.beta.max())))
        print(rows[-1], flush=True)
pd.DataFrame(rows).to_csv(TAB / "placebo_dates_summary.csv", index=False)
