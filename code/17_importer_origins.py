"""Imports of the clean lines (natural graphite 250410; antimony 282580 and 811010; bismuth 810610) by the United
States, Japan, Germany, the Netherlands, India and Korea, by origin, in the 12 months before each control and the
first and second years under it (months 0-11 and 12-23), with China's own exports to each origin.
Outputs: results/tables/importer_origin_totals.csv, importer_origin_detail.csv"""
import numpy as np
import pandas as pd
import pycountry

from common import PROC, TAB
from importer import load_mirror, partner_m49

M = load_mirror()
P = pd.read_csv(PROC / "treated_hs8_partner_month.csv", dtype={"hs8": str, "hs6": str, "period": str, "pcode": str})
P = P.merge(partner_m49()[["pcode", "m49"]], on="pcode", how="left")
SPECIAL = {699: "India", 842: "USA", 251: "France", 757: "Switzerland", 579: "Norway", 490: "Taiwan",
           344: "Hong Kong", 156: "China"}


def name(c):
    c = int(float(c))
    if c in SPECIAL:
        return SPECIAL[c]
    try:
        return pycountry.countries.get(numeric=f"{c:03d}").name.split(",")[0]
    except Exception:
        return str(c)


GROUPS = {"graphite": (["250410"], "2023-12"), "antimony": (["282580", "811010"], "2024-09"),
          "bismuth": (["810610"], "2025-02")}
WIN = {-1: "pre12", 0: "year1", 1: "year2"}
tot, det = [], []
for g, (codes, e) in GROUPS.items():
    e = pd.Period(e, freq="M")
    m = M[M.cmdCode.isin(codes)]
    c = P[P.hs6.isin(codes)].copy()
    c["t"] = pd.PeriodIndex(c.period.str[:4] + "-" + c.period.str[4:], freq="M")
    res = {}
    for k, lab in WIN.items():
        a, b = e + 12 * k, e + 12 * k + 11
        s = m[(m.t >= a) & (m.t <= b)]
        n = s.period.nunique()
        f = 12 / n if n else np.nan
        tot.append(dict(product=g, window=lab, months=n, china_t_per_year=s[s.og == "China"].kg.sum() / 1e3 * f,
                        other_t_per_year=s[s.og != "China"].kg.sum() / 1e3 * f))
        res[lab + "_imports_t"] = s.groupby("partnerCode").kg.sum() / 1e3
        cs = c[(c.t >= a) & (c.t <= b)]
        res[lab + "_china_to_origin_t"] = cs.groupby(cs.m49.dropna().astype(int).astype(str)).kg.sum() / 1e3
    D = pd.DataFrame(res).fillna(0)
    D["origin"] = [name(i) for i in D.index]
    D.insert(0, "product", g)
    det.append(D.sort_values("pre12_imports_t", ascending=False))
T = pd.DataFrame(tot)
T.to_csv(TAB / "importer_origin_totals.csv", index=False)
pd.concat(det).round(2).to_csv(TAB / "importer_origin_detail.csv", index=False)
print(T.round(0).to_string(index=False))
