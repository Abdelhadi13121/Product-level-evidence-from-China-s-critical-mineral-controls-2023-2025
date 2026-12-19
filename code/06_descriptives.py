"""Descriptive statistics (12 months before each control) and the line-level description of the fully
listed lines (pre-period volume, share of the wave's volume, raw change). Outputs in results/tables/."""
import numpy as np
import pandas as pd

from common import EFF, PROC, TAB, to_period

T = pd.read_csv(PROC / "treated_hs8_month.csv", dtype={"hs8": str, "period": str})
L = pd.read_csv(PROC / "hs8_legal_status.csv", dtype=str)
C = pd.read_csv(PROC / "comparison_hs6_month.csv", dtype={"hs6": str, "period": str})
T = T.merge(L[["hs8", "wave", "legal_status", "element"]], on="hs8")
T["t"] = to_period(T.period)

rows, lines = [], []
for w, e in EFF.items():
    e = pd.Period(e, freq="M")
    pre = T[(T.wave == w) & (T.t >= e - 12) & (T.t <= e - 1)]
    for status in ["full", "partial", "none"]:
        d = pre[pre.legal_status == status]
        if d.empty:
            continue
        per_line = d.groupby("hs8").kg.sum() / 12e3
        rows.append(dict(group=f"{w} {status}", lines=d.hs8.nunique(), mean_t_month=per_line.mean(),
                         median_t_month=per_line.median(), total_t_month=per_line.sum(),
                         uv_usd_kg=d.usd.sum() / d.kg.sum(), share_zero=(d.kg == 0).mean()))
    # line-level description of fully listed lines
    d = T[(T.wave == w) & (T.legal_status == "full")]
    pre12 = d[(d.t >= e - 12) & (d.t <= e - 1)].groupby("hs8").kg.sum() / 12e3
    post13 = d[(d.t >= e) & (d.t <= e + 12)].groupby("hs8").kg.sum() / 13e3
    window = d[(d.t >= e - 24) & (d.t <= e + 12)].groupby("hs8").kg.sum()
    for k in sorted(d.hs8.unique()):
        x = d[d.hs8 == k].iloc[0]
        lines.append(dict(wave=w, hs8=k, description=x.gacc_description, element=x.element,
                          pre12_t_month=pre12.get(k, 0), post13_t_month=post13.get(k, 0),
                          in_estimation=window.get(k, 0) > 0))
c22 = C[C.period.str.startswith("2022")]
per_c = c22.groupby("hs6").kg.sum() / 12e3
rows.append(dict(group="Comparison products (2022)", lines=c22.hs6.nunique(), mean_t_month=per_c.mean(),
                 median_t_month=per_c.median(), total_t_month=per_c.sum(),
                 uv_usd_kg=c22.usd.sum() / c22.kg.sum(), share_zero=(c22.kg == 0).mean()))
pd.DataFrame(rows).to_csv(TAB / "table1_descriptives.csv", index=False)
W = pd.DataFrame(lines)
W["pre_share"] = W.pre12_t_month / W.groupby("wave").pre12_t_month.transform("sum")
W["raw_change_pct"] = 100 * (W.post13_t_month / W.pre12_t_month.replace(0, np.nan) - 1)
W.sort_values(["wave", "pre_share"], ascending=[True, False]).to_csv(TAB / "fully_listed_lines.csv", index=False)
print(pd.DataFrame(rows).round(2).to_string(index=False))
print(W.groupby("wave").agg(lines=("hs8", "size"), in_estimation=("in_estimation", "sum")).to_string())
