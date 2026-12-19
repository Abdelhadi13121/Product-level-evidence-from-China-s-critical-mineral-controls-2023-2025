"""Synthetic control by wave. The fully listed lines are aggregated (tonnes) and matched, in logs of the three-month
moving average, with a convex combination of the 28 comparison products over months e-36..e-4 (ending before any
front-loading). Average effect over months 0..12; p-value from the ratio of post- to pre-period prediction error,
ranked against the same ratio for each comparison product treated in turn.
Output: results/tables/synthetic_control.csv"""
import numpy as np
import pandas as pd
from scipy.optimize import minimize

from common import EFF, PROC, TAB, pct, to_period

T = pd.read_csv(PROC / "treated_hs8_month.csv", dtype={"hs8": str, "period": str})
L = pd.read_csv(PROC / "hs8_legal_status.csv", dtype=str)
C = pd.read_csv(PROC / "comparison_hs6_month.csv", dtype={"hs6": str, "period": str})
T = T.merge(L[["hs8", "wave", "legal_status"]], on="hs8")
don = C.pivot(index="period", columns="hs6", values="kg")
don.index = to_period(don.index)
PRE, GAP, POST = 36, 3, 12


def weights(y, X):
    J = X.shape[1]
    r = minimize(lambda w: ((y - X @ w) ** 2).sum(), np.ones(J) / J, bounds=[(0, 1)] * J,
                 constraints={"type": "eq", "fun": lambda w: w.sum() - 1}, method="SLSQP",
                 options={"maxiter": 500, "ftol": 1e-10})
    return r.x


rows = []
for w, e in EFF.items():
    e = pd.Period(e, freq="M")
    tr = T[(T.wave == w) & (T.legal_status == "full")].groupby("period").kg.sum()
    tr.index = to_period(tr.index)
    D = don.copy()
    D["TREAT"] = tr
    D = D.loc[e - PRE:min(e + POST, D.index.max())]
    Z = np.log(D.rolling(3, min_periods=1).mean().clip(lower=1))
    Z = Z - Z.loc[e - PRE:e - GAP - 1].mean()
    pre, post = Z.loc[e - PRE:e - GAP - 1], Z.loc[e:e + POST]

    def run(u):
        others = [c for c in Z.columns if c not in (u, "TREAT")]
        wt = weights(pre[u].values, pre[others].values)
        gap = Z[u] - Z[others] @ wt
        return gap, np.sqrt((gap.loc[pre.index] ** 2).mean()), np.sqrt((gap.loc[post.index] ** 2).mean())

    g, rpre, rpost = run("TREAT")
    ratio, att = rpost / rpre, g.loc[post.index].mean()
    P = pd.DataFrame([(u, b / a) for u in don.columns for _, a, b in [run(u)]], columns=["u", "ratio"])
    rows.append(dict(wave=w, att_log=att, att_pct=pct(att), pre_rmspe=rpre, post_pre_ratio=ratio,
                     p_ratio=(1 + (P.ratio >= ratio).sum()) / (len(P) + 1), n_donors=len(P)))
    print(rows[-1], flush=True)
pd.DataFrame(rows).to_csv(TAB / "synthetic_control.csv", index=False)
