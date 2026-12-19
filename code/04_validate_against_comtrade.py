"""Validate the GACC treated-line downloads against China's HS6 exports in UN Comtrade (2019-2024), which are built
from the same customs records. Writes results/tables/validation_gacc_vs_comtrade.txt."""
import glob
import os

import pandas as pd

from common import RAW, TAB

rows = []
for f in sorted(glob.glob(str(RAW / "gacc" / "gacc_T_*.csv"))):
    c = pd.read_csv(f, encoding="gb18030", dtype=str)
    c.columns = [x.strip() for x in c.columns]
    cur = [x for x in c.columns if x in ("US dollar", "Renminbi Yuan")][0]
    c = c.rename(columns={cur: "value", "Date of data": "period", "Commodity code": "code"})
    for col in ["Quantity", "value"]:
        c[col] = pd.to_numeric(c[col].str.replace(",", ""), errors="coerce")
    c["period"] = c.period.str.strip()
    c["hs6"] = c.code.str.strip().str[:6]
    c["cur"] = cur
    rows.append(c[["hs6", "period", "value", "Quantity", "cur"]])
A = pd.concat(rows)
g = A.groupby(["hs6", "period", "cur"]).agg(v=("value", "sum"), kg=("Quantity", "sum")).reset_index()
m = pd.read_csv(RAW / "comtrade" / "china_exports_hs6_monthly.csv", dtype={"cmdCode": str, "period": str}, low_memory=False)
m = m[~m.isAggregate.astype(str).eq("True")]
ct = m.groupby(["cmdCode", "period"]).agg(ct_usd=("primaryValue", "sum"), ct_kg=("netWgt", "sum"))
ct.index.names = ["hs6", "period"]
usd = g[g.cur == "US dollar"].set_index(["hs6", "period"])[["v", "kg"]].rename(columns={"v": "g_usd", "kg": "g_kg_usd"})
rmb = g[g.cur == "Renminbi Yuan"].set_index(["hs6", "period"])[["v", "kg"]].rename(columns={"v": "g_rmb", "kg": "g_kg_rmb"})
z = ct.join(usd, how="outer").join(rmb, how="outer").reset_index()
z = z[z.hs6.isin(A.hs6.unique()) & (z.period <= "202412")]
z["g_kg"] = z[["g_kg_usd", "g_kg_rmb"]].sum(axis=1, min_count=1)
pure = z[z.g_rmb.isna()]
p = pure.dropna(subset=["g_usd", "ct_usd"]).copy()
p["d"] = (p.g_usd - p.ct_usd).abs()
p["rel"] = (p.g_usd / p.ct_usd - 1).abs()
k = z.dropna(subset=["g_kg", "ct_kg"])
k = k[k.ct_kg > 0]
q = (k.g_kg / k.ct_kg).quantile([0, .5, 1]).round(3).to_dict()
only_gacc = sorted(pure[pure.ct_usd.isna() & pure.g_usd.notna()].period.unique())
lines = [
    f"HS6-months in both sources (US$ files): {len(p)}",
    f"exact US$ matches (|difference| <= US$1): {(p.d <= 1).sum()}",
    f"other matches: {(p.d > 1).sum()}, largest relative difference {100 * p.rel.max():.1f}%",
    f"quantity ratio GACC/Comtrade (all files): min {q[0]}, median {q[0.5]}, max {q[1]}",
    f"months present in GACC but missing in Comtrade: {', '.join(only_gacc)}",
]
open(TAB / "validation_gacc_vs_comtrade.txt", "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
