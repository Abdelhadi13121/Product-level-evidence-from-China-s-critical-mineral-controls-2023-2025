"""Build the analysis panels from the raw downloads.

Inputs
  data/raw/gacc/gacc_T_*.csv    GACC exports by HS8 line and destination, treated HS6 families (2019-01..2026-09)
  data/raw/gacc/gacc_C8_*.csv   GACC exports by HS8 line and destination, comparison products (2025-01..2026-09)
  data/raw/gacc/gacc_C_*.csv    GACC exports by HS6, comparison products (used only in the validation report)
  data/raw/comtrade/china_exports_hs6_monthly.csv   UN Comtrade, China's exports by HS6 (2019-2024)
  data/raw/comtrade/comtrade_refill_controls.csv    Comtrade months re-downloaded after failed bulk calls
  data/reference/hs8_codes.csv, products.csv, gacc_query_plan.csv

Outputs (data/processed/)
  treated_hs8_partner_month.csv   treated HS8 lines x destination x month (kg, US$)
  treated_hs8_month.csv           treated HS8 lines x month, zero-filled for months in which the code exists
  comparison_hs8_partner_month.csv  comparison HS8 lines x destination x month, 2025-2026
  comparison_hs6_month.csv        28 comparison HS6 products x month, 2019-01..2026-09
Also writes results/tables/gacc_file_report.csv (structure checks for every GACC file).

Two GACC files report values in renminbi. They are converted to US$ at the HS6-month exchange rate implied by
Comtrade's US$ value for the same HS6 line and month, and at the monthly median of that rate where Comtrade has no
counterpart."""
import glob
import os

import numpy as np
import pandas as pd

from common import RAW, REF, PROC, TAB

GACC = RAW / "gacc"


def load(f):
    c = pd.read_csv(f, encoding="gb18030", dtype=str)
    c.columns = [x.strip() for x in c.columns]
    cur = [x for x in c.columns if x in ("US dollar", "Renminbi Yuan")][0]
    c = c.rename(columns={cur: "value", "Date of data": "period", "Commodity code": "code",
                          "Trading partner code": "pcode", "Trading partner": "partner"})
    for col in ["Quantity", "Unit", "Supplementary Quantity"]:
        if col not in c:
            c[col] = pd.NA
    for col in ["Quantity", "value", "Supplementary Quantity"]:
        c[col] = pd.to_numeric(c[col].astype("string").str.replace(",", ""), errors="coerce")
    for col in ["period", "code", "pcode", "partner"]:
        c[col] = c[col].str.strip()
    c["cur"] = cur
    c["file"] = os.path.basename(f)
    return c


files = sorted(glob.glob(str(GACC / "gacc_*.csv")))
A = pd.concat([load(f) for f in files], ignore_index=True)
plan = pd.read_csv(REF / "gacc_query_plan.csv", dtype=str, keep_default_na=False)

# ---- structure report for every file
rep = []
for f, c in A.groupby("file"):
    pr = plan[plan.save_as.str.startswith(f)]
    asked = (set(pr.commodity_box.iloc[0].split(","))
             if len(pr) and pr.commodity_box.iloc[0][:1].isdigit() else None)
    rep.append(dict(file=f, rows=len(c), currency=c.cur.iloc[0], first_month=c.period.min(), last_month=c.period.max(),
                    months=c.period.nunique(), codes=c.code.nunique(), codes_requested=len(asked) if asked else None,
                    codes_not_requested=len(set(c.code) - asked) if asked else None,
                    duplicate_keys=int(c.duplicated(["period", "code", "pcode"]).sum()),
                    quantity_units=",".join(sorted(c.Unit.dropna().astype(str).str.strip().unique()))))
pd.DataFrame(rep).to_csv(TAB / "gacc_file_report.csv", index=False)
T_files = A[A.file.str.startswith("gacc_T")]
assert not T_files.duplicated(["period", "code", "pcode"]).any(), "duplicate keys across treated files"
assert set(T_files.Unit.dropna().astype(str).str.strip()) <= {"Kilogram"}, "quantity not in kilograms"

# ---- Comtrade US$ totals by HS6-month (exchange rate for renminbi files)
m = pd.read_csv(RAW / "comtrade" / "china_exports_hs6_monthly.csv", dtype={"cmdCode": str, "period": str}, low_memory=False)
m = m[~m.isAggregate.astype(str).eq("True")]
ct = (m.groupby(["cmdCode", "period"]).primaryValue.sum().rename("ct_usd").reset_index()
      .rename(columns={"cmdCode": "hs6"}))

# ---- treated HS8 panel
T = T_files.copy()
T["hs6"] = T.code.str[:6]
rmb = T.cur.eq("Renminbi Yuan")
tot = T[rmb].groupby(["hs6", "period"]).value.sum().rename("rmb_tot").reset_index().merge(ct, how="left")
tot["fx"] = tot.rmb_tot / tot.ct_usd
tot = tot.join(tot.groupby("period").fx.median().rename("fx_med"), on="period")
ok = tot.fx.notna() & np.isfinite(tot.fx)
tot["fx_src"] = np.where(ok, "comtrade_hs6_month", "month_median")
tot["fx"] = tot.fx.where(ok, tot.fx_med)
T = T.merge(tot[["hs6", "period", "fx", "fx_src"]], how="left", on=["hs6", "period"])
T["usd"] = np.where(T.cur.eq("US dollar"), T.value, T.value / T.fx)
T["usd_src"] = np.where(T.cur.eq("US dollar"), "gacc_usd", "rmb_converted:" + T.fx_src.fillna(""))
h = pd.read_csv(REF / "hs8_codes.csv", dtype=str)
T = T.merge(h[["hs8", "mineral", "role"]], left_on="code", right_on="hs8", how="left")
assert T.role.notna().all(), "GACC code missing from hs8_codes.csv"
P = (T.rename(columns={"Quantity": "kg"})
     [["period", "hs8", "hs6", "mineral", "pcode", "partner", "kg", "usd", "usd_src", "file"]]
     .sort_values(["hs8", "period", "pcode"]))
P.to_csv(PROC / "treated_hs8_partner_month.csv", index=False)

per = pd.period_range("2019-01", "2026-09", freq="M").strftime("%Y%m")


def exists(years, year):
    if years == "all":
        return True
    a, b = map(int, years.split("-"))
    return a <= year <= b


tr = h[h.role.isin(["treated", "ambiguous"])]
rows = [(p, r.hs8) for r in tr.itertuples() for p in per if exists(r.years_in_tariff, int(p[:4]))]
G = (pd.DataFrame(rows, columns=["period", "hs8"])
     .merge(P.groupby(["period", "hs8"]).agg(kg=("kg", "sum"), usd=("usd", "sum"), n_partners=("pcode", "nunique"))
            .reset_index(), how="left")
     .fillna({"kg": 0, "usd": 0, "n_partners": 0}))
G = G.merge(h[["hs8", "hs6", "mineral", "gacc_description"]], on="hs8")
G["unit_value_usd_kg"] = np.where(G.kg > 0, G.usd / G.kg, np.nan)
G.sort_values(["hs8", "period"]).to_csv(PROC / "treated_hs8_month.csv", index=False)

# ---- comparison products: Comtrade HS6 (2019-2024) + GACC HS8 aggregated to HS6 (2025-2026)
prod = pd.read_csv(REF / "products.csv", dtype=str)
CL = sorted(prod[prod.role == "control"].hs6)
C8 = A[A.file.str.startswith("gacc_C8")].drop_duplicates(["period", "code", "pcode"]).copy()
assert C8.cur.eq("US dollar").all()
C8 = C8.rename(columns={"code": "hs8", "Quantity": "kg", "value": "usd"})
C8["hs6"] = C8.hs8.str[:6]
assert set(C8.hs6) <= set(CL)
C8[["period", "hs8", "hs6", "pcode", "partner", "kg", "usd", "file"]].sort_values(["hs8", "period", "pcode"]) \
    .to_csv(PROC / "comparison_hs8_partner_month.csv", index=False)
g = C8.groupby(["hs6", "period"]).agg(kg=("kg", "sum"), usd=("usd", "sum"), n_partners=("pcode", "nunique")).reset_index()
g["src"] = "gacc_hs8_agg"
mc = m[m.cmdCode.isin(CL) & (m.period <= "202412")]
c = (mc.groupby(["cmdCode", "period"])
     .agg(kg=("netWgt", "sum"), usd=("primaryValue", "sum"), n_partners=("partnerCode", "nunique"))
     .reset_index().rename(columns={"cmdCode": "hs6"}))
c["src"] = "comtrade"
rf = pd.read_csv(RAW / "comtrade" / "comtrade_refill_controls.csv", dtype={"period": str, "hs6": str})
PC = pd.concat([c, g, rf]).drop_duplicates(["hs6", "period"])
full = pd.MultiIndex.from_product([CL, per], names=["hs6", "period"]).to_frame(index=False).merge(PC, how="left")
# Comtrade omits zero flows: months with no record are zero exports
z = full.src.isna()
full.loc[z, ["kg", "usd", "n_partners"]] = 0
full.loc[z, "src"] = "zero_not_reported"
full = full.merge(prod[["hs6", "mineral"]], on="hs6")
full["unit_value_usd_kg"] = np.where(full.kg > 0, full.usd / full.kg, np.nan)
full.to_csv(PROC / "comparison_hs6_month.csv", index=False)

print(f"treated: {G.hs8.nunique()} lines, {G.period.nunique()} months, {len(G)} product-months, "
      f"zero share {(G.kg == 0).mean():.3f}; partner rows {len(P)}, destinations {P.pcode.nunique()}; "
      f"renminbi rows converted {int(rmb.sum())}")
print(f"comparison: {full.hs6.nunique()} products, {len(full)} product-months; sources {full.src.value_counts().to_dict()}")
