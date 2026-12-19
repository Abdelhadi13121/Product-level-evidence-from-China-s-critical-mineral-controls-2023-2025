"""Robustness of the volume effects of the fully listed lines:
12-month pre-period; linear trend for the treated lines; exports excluding the United States; dropping months 6-7
after the rare-earth control (October-November 2025, announcement of the suspended October 2025 controls), also for
the unlisted rare-earth lines; equal weights; leave one comparison product out; comparison subsets (below-median 2022
volume; above-median 2022 unit value); unlisted lines of the same families as the comparison group.
Output: results/tables/robustness.csv"""
import numpy as np
import pandas as pd
import pyfixest as pf

from common import EFF, PROC, RAW, TAB, fit, load_units, pct, stack

U = load_units()
rows = []


def add(spec, w, b, extra=None):
    rows.append(dict(spec=spec, wave=w, beta=b, pct=pct(b), **(extra or {})))


def by_wave(S, spec, y="kg"):
    for w in EFF:
        d = S[S["stack"] == w]
        tr = sorted(d[d.D == 1].unit.unique())
        if tr and (d.D == 0).any():
            add(spec, w, fit(d, tr, y=y)[0])


S = stack(U, ("full",))
by_wave(S, "baseline")
by_wave(stack(U, ("full",), pre=12), "12-month pre-period")
# linear trend for the treated group
for w in EFF:
    d = S[S["stack"] == w].copy()
    d["post"] = ((d.et >= 0) & (d.D == 1)).astype(int)
    d["ant"] = (d.et.isin([-2, -1]) & (d.D == 1)).astype(int)
    d["trT"] = d.D * d.et
    t = pf.fepois("kg ~ post + ant + trT | us + ms", data=d, vcov={"CRV1": "unit"}).tidy()
    add("linear trend for treated lines", w, t.loc["post", "Estimate"],
        dict(se_crv1=t.loc["post", "Std. Error"], trend=t.loc["trT", "Estimate"], trend_se_crv1=t.loc["trT", "Std. Error"]))
# exports excluding the United States (GACC partner 502; Comtrade partner 842)
TP = pd.read_csv(PROC / "treated_hs8_partner_month.csv", dtype={"hs8": str, "period": str, "pcode": str})
TP = TP[TP.pcode != "502"].groupby(["hs8", "period"], as_index=False)[["kg", "usd"]].sum().rename(columns={"hs8": "key"})
C = pd.read_csv(PROC / "comparison_hs6_month.csv", dtype={"hs6": str, "period": str})
CT = pd.read_csv(RAW / "comtrade" / "china_exports_hs6_monthly.csv", dtype={"cmdCode": str, "period": str}, low_memory=False)
CT = CT[(~CT.isAggregate.astype(str).eq("True")) & CT.cmdCode.isin(C.hs6.unique()) & (CT.period <= "202412")
        & (CT.partnerCode != 842) & (CT.partnerCode != 0)]
CT = (CT.groupby(["cmdCode", "period"], as_index=False).agg(kg=("netWgt", "sum"), usd=("primaryValue", "sum"))
      .rename(columns={"cmdCode": "key"}))
C8 = pd.read_csv(PROC / "comparison_hs8_partner_month.csv", dtype={"hs8": str, "hs6": str, "period": str, "pcode": str})
C8 = C8[C8.pcode != "502"].groupby(["hs6", "period"], as_index=False)[["kg", "usd"]].sum().rename(columns={"hs6": "key"})
ex = pd.concat([TP, CT, C8]).rename(columns={"kg": "kg_x", "usd": "usd_x"})
bu = U.assign(key=np.where(U.unit.str.startswith("C"), U.unit.str[1:], U.unit)).merge(ex, on=["key", "period"], how="left")
treated = ~bu.unit.str.startswith("C")
bu.loc[treated, ["kg_x", "usd_x"]] = bu.loc[treated, ["kg_x", "usd_x"]].fillna(0)
bu = bu[bu.kg_x.notna()]  # comparison months without partner detail (refilled months) are dropped
UX = bu.drop(columns=["kg", "usd", "key"]).rename(columns={"kg_x": "kg", "usd_x": "usd"})
by_wave(stack(UX, ("full",)), "excluding US-bound exports")
# W5 without October-November 2025
for status, spec in [("full", "W5 excluding Oct-Nov 2025"), ("none", "W5 unlisted, excluding Oct-Nov 2025")]:
    d = stack(U, (status,))
    d = d[(d["stack"] == "W5") & ~d.et.isin([6, 7])]
    add(spec, "W5", fit(d, sorted(d[d.D == 1].unit.unique()))[0])
# equal weights
pre = S[(S.et < 0) & (S.et >= -24)].groupby("us").kg.mean()
S2 = S.assign(kgn=S.kg / S.us.map(pre))
S2 = S2[np.isfinite(S2.kgn)]
by_wave(S2, "equal weights", y="kgn")
# leave one comparison product out
for c in sorted(S[S.D == 0].unit.unique()):
    for w in EFF:
        d = S[(S["stack"] == w) & (S.unit != c)]
        add("leave one comparison product out", w, fit(d, sorted(d[d.D == 1].unit.unique()))[0], dict(dropped=c))
# comparison subsets, characteristics in 2022
c22 = U[(U.legal_status == "outside_control") & U.period.str.startswith("2022")].groupby("unit")[["kg", "usd"]].sum()
c22["uv"] = c22.usd / c22.kg
for spec, keep in [("comparison: below-median 2022 volume", set(c22[c22.kg <= c22.kg.median()].index)),
                   ("comparison: above-median 2022 unit value", set(c22[c22.uv >= c22.uv.median()].index))]:
    by_wave(S[(S.D == 1) | S.unit.isin(keep)], spec)
by_wave(stack(U, ("full",), ctrl="none"), "comparison: unlisted lines of the same families")
R = pd.DataFrame(rows)
R.to_csv(TAB / "robustness.csv", index=False)
summ = R.groupby(["spec", "wave"]).pct.agg(["min", "max"]).round(1)
print(summ.to_string())
