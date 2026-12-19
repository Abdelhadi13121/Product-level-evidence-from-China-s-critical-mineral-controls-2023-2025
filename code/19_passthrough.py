"""Pass-through test for rerouting. Unit = origin o (not China) x HS6 p; outcome = the six importers'
imports from o (kg, PPML). lnX = log(1 + China's exports of p to o, three-month trailing mean, tonnes). Rerouting
predicts a positive coefficient on lnX x Post x Listed. Clean lines; 10 comparison lines; stacked by wave, months
-18..+12; origin-product and product-month fixed effects; standard errors clustered by origin.
Output: results/tables/passthrough.csv"""
import numpy as np
import pandas as pd
import pyfixest as pf

from common import TAB
from importer import CLEAN, EFF_CLEAN, WAVE, china_exports_by_partner, load_mirror

M = load_mirror()
CTRL = sorted(set(M.cmdCode) - set(WAVE))
X = china_exports_by_partner(list(CLEAN), CTRL).rename(columns={"kg": "x"})
X["m49"] = X.m49.astype(str)
I = (M[(M.partnerCode != "156") & M.cmdCode.isin(list(CLEAN) + CTRL)]
     .groupby(["cmdCode", "partnerCode", "period"], as_index=False).kg.sum()
     .rename(columns={"cmdCode": "hs6", "partnerCode": "m49", "kg": "y"}))
pairs = I[["hs6", "m49"]].drop_duplicates()
D = (pairs.merge(pd.DataFrame({"period": sorted(M.period.unique())}), how="cross")
     .merge(I, how="left").merge(X, how="left").fillna({"y": 0, "x": 0}).sort_values(["hs6", "m49", "period"]))
D["x3"] = D.groupby(["hs6", "m49"]).x.transform(lambda s: s.rolling(3, min_periods=1).mean())
D["lnX"] = np.log1p(D.x3 / 1e3)
D["t"] = pd.PeriodIndex(D.period.str[:4] + "-" + D.period.str[4:], freq="M")
D["listed"] = D.hs6.isin(CLEAN).astype(int)
S = []
for w, e in EFF_CLEAN.items():
    e = pd.Period(e, freq="M")
    d = D[(D.t >= e - 18) & (D.t <= e + 12) & ((D.hs6.map(CLEAN) == w) | (D.listed == 0))].copy()
    d["stack"] = w
    d["post"] = (d.t >= e).astype(int)
    S.append(d)
S = pd.concat(S)
S["u"] = S.hs6 + "_" + S.m49 + "_" + S["stack"]
S["pt"] = S.hs6 + "_" + S.period + "_" + S["stack"]
S = S[S.groupby("u").y.transform("sum") > 0]
S["lnX_post"] = S.lnX * S.post
S["lnX_post_listed"] = S.lnX * S.post * S.listed
S["lnX_listed"] = S.lnX * S.listed
res = []
for g in list(EFF_CLEAN) + ["all"]:
    d = S if g == "all" else S[S["stack"] == g]
    m = pf.fepois("y ~ lnX + lnX_listed + lnX_post + lnX_post_listed | u + pt", data=d,
                  vcov={"CRV1": "m49"}, fixef_rm="singleton")
    t = m.tidy()
    for k in ["lnX", "lnX_listed", "lnX_post", "lnX_post_listed"]:
        res.append(dict(stack=g, term=k, beta=t.loc[k, "Estimate"], se=t.loc[k, "Std. Error"],
                        p=t.loc[k, "Pr(>|t|)"], N=m._N, origins=d.m49.nunique()))
R = pd.DataFrame(res)
R.to_csv(TAB / "passthrough.csv", index=False)
print(R[R.term == "lnX_post_listed"].round(3).to_string(index=False))
