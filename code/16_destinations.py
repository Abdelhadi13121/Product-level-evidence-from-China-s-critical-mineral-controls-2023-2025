"""Destinations of the fully listed lines: (a) monthly exports to the United States (GACC partner code 502) of the
listed gallium, germanium and antimony lines, and of antimony oxides; (b) the top destinations in the 12 months
before and in the months after each control.
Outputs: results/tables/us_exports_monthly.csv, destination_shares.csv"""
import pandas as pd

from common import EFF, PROC, TAB

P = pd.read_csv(PROC / "treated_hs8_partner_month.csv", dtype={"hs8": str, "period": str, "pcode": str})
L = pd.read_csv(PROC / "hs8_legal_status.csv", dtype=str)
P = P.merge(L[["hs8", "wave", "legal_status", "element"]], on="hs8")
US = "502"
sel = (P.element.isin(["Ga", "Ge", "Sb"]) & (P.legal_status == "full")) | (P.hs8 == "28258000")
u = P[sel & (P.pcode == US)].groupby(["hs8", "element", "period"], as_index=False).kg.sum()
u["tonnes"] = u.kg / 1e3
u.drop(columns="kg").to_csv(TAB / "us_exports_monthly.csv", index=False)
print("last month with positive US exports:", u[u.kg > 0].groupby("hs8").period.max().to_dict())
rows = []
F = P[P.legal_status == "full"]
for w, e in EFF.items():
    e = e.replace("-", "")
    d = F[F.wave == w]
    lo = f"{int(e[:4]) - 1}{e[4:]}"
    for lab, x in [("pre12", d[(d.period < e) & (d.period >= lo)]), ("post", d[d.period >= e])]:
        s = x.groupby("partner").kg.sum()
        s = s / s.sum()
        for k, v in s.sort_values(ascending=False).head(6).items():
            rows.append(dict(wave=w, window=lab, partner=k, share_pct=round(100 * v, 1)))
pd.DataFrame(rows).to_csv(TAB / "destination_shares.csv", index=False)
