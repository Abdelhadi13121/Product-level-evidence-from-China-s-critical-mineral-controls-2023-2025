"""Unit values paid by the six importers for the clean lines, by origin group (China / all other origins).
Unit = importer x HS6 x origin group x stack; outcome ln(US$/kg), months with positive imports; regressors
Post x Listed x China and Post x Listed x Other, anticipation terms for each; fixed effects for the unit and
importer x month x stack; 10 comparison lines; months -18..+12; standard errors clustered by importer x HS6.
Weighted version: the unit's mean monthly imports in months -18..-3. Unit values more than three log points from
the unit median are dropped.
Output: results/tables/importer_unit_values.csv"""
import numpy as np
import pandas as pd
import pyfixest as pf

from common import TAB
from importer import CLEAN, EFF_CLEAN, load_mirror

M = load_mirror()
M = M[M.og != "HongKong"]
A = M.groupby(["reporter", "cmdCode", "listed", "og", "t", "period"], as_index=False)[["kg", "usd"]].sum()
A = A[(A.kg > 0) & (A.usd > 0) & (A.cmdCode.isin(CLEAN) | (A.listed == 0))]
A["lnuv"] = np.log(A.usd / A.kg)
S = []
for w, e in EFF_CLEAN.items():
    e = pd.Period(e, freq="M")
    d = A[(A.t >= e - 18) & (A.t <= e + 12) & ((A.cmdCode.map(CLEAN) == w) | (A.listed == 0))].copy()
    d["stack"] = w
    d["et"] = (d.t - e).apply(lambda x: x.n)
    S.append(d)
S = pd.concat(S)
S["u"] = S.reporter + "_" + S.cmdCode + "_" + S.og + "_" + S["stack"]
S["ih"] = S.reporter + "_" + S.cmdCode
S["it"] = S.reporter + "_" + S.period + "_" + S["stack"]
post = (S.et >= 0) & (S.listed == 1)
ant = S.et.isin([-2, -1]) & (S.listed == 1)
S["pc"] = (post & (S.og == "China")).astype(int)
S["po"] = (post & (S.og == "Other")).astype(int)
S["ac"] = (ant & (S.og == "China")).astype(int)
S["ao"] = (ant & (S.og == "Other")).astype(int)
S = S.merge(S[(S.et >= -18) & (S.et <= -3)].groupby("u").kg.mean().rename("w"), left_on="u", right_index=True)
S = S[(S.lnuv - S.groupby("u").lnuv.transform("median")).abs() < 3]
rows = []
for g in list(EFF_CLEAN) + ["all"]:
    d = S if g == "all" else S[S["stack"] == g]
    for wt in [None, "w"]:
        m = pf.feols("lnuv ~ pc + po + ac + ao | u + it", data=d, vcov={"CRV1": "ih"}, weights=wt)
        t, V, names = m.tidy(), m._vcov, list(m._coefnames)
        i, j = names.index("pc"), names.index("po")
        rows.append(dict(wave=g, weights="pre-period imports" if wt else "none",
                         china=t.loc["pc", "Estimate"], china_se=t.loc["pc", "Std. Error"],
                         other=t.loc["po", "Estimate"], other_se=t.loc["po", "Std. Error"],
                         premium=t.loc["pc", "Estimate"] - t.loc["po", "Estimate"],
                         premium_se=np.sqrt(V[i, i] + V[j, j] - 2 * V[i, j]), N=m._N, clusters=d.ih.nunique()))
R = pd.DataFrame(rows)
for c in ["china", "other", "premium"]:
    R[c + "_pct"] = 100 * (np.exp(R[c]) - 1)
R.to_csv(TAB / "importer_unit_values.csv", index=False)
print(R.round(3).to_string(index=False))
