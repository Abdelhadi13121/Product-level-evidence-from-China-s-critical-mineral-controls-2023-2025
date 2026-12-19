"""Each fully listed line alone against the 28 comparison products (baseline model with one treated line), with
randomization inference over all 29 possible assignments (smallest attainable p-value 1/29 = 0.034).
Output: results/tables/line_level_effects.csv"""
import numpy as np
import pandas as pd

from common import EFF, TAB, fit, load_units, pct, stack

S0 = stack(load_units(), ("full",))
rows = []
for w in EFF:
    d = S0[S0["stack"] == w]
    for u in sorted(d[d.D == 1].unit.unique()):
        dd = d[(d.D == 0) | (d.unit == u)]
        b, se, *_ = fit(dd, [u], vcov={"CRV1": "unit"})
        bs = np.array([fit(dd, [c])[0] for c in sorted(dd.unit.unique())])
        bs = bs[np.isfinite(bs)]
        rows.append(dict(wave=w, hs8=u, beta=b, pct=pct(b), ri_p=(np.abs(bs) >= abs(b) - 1e-12).mean(), draws=len(bs)))
        print(rows[-1], flush=True)
pd.DataFrame(rows).to_csv(TAB / "line_level_effects.csv", index=False)
