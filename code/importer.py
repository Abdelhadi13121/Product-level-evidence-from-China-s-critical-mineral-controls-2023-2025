"""Shared loader for the importer-side data (UN Comtrade monthly imports of six economies by origin)."""
import numpy as np
import pandas as pd

from common import PROC, RAW, REF, to_period

WAVE = {"811292": "W1", "811299": "W1", "250410": "W2", "282580": "W3", "811010": "W3",
        "284180": "W4", "810610": "W4", "284690": "W5", "280530": "W5"}
# HS6 lines in which listed products carry the line (graphite 86%, antimony and bismuth by grade)
CLEAN = {"250410": "W2", "282580": "W3", "811010": "W3", "810610": "W4"}
EFF_CLEAN = {"W2": "2023-12", "W3": "2024-09", "W4": "2025-02"}


def load_mirror():
    M = pd.read_csv(RAW / "comtrade" / "mirror_imports_hs6_monthly.csv",
                    dtype={"period": str, "cmdCode": str, "partnerCode": str})
    M["kg"] = M.netWgt.fillna(M.qty).fillna(0)
    M["usd"] = M.primaryValue.fillna(0)
    M = M[M.partnerCode.astype(int) != M.reporterCode]  # drop re-imports
    M["listed"] = M.cmdCode.isin(WAVE).astype(int)
    M["og"] = np.select([M.partnerCode == "156", M.partnerCode == "344"], ["China", "HongKong"], "Other")
    M["t"] = to_period(M.period)
    return M


def partner_m49():
    return pd.read_csv(REF / "gacc_partner_m49.csv", dtype={"pcode": str})


def china_exports_by_partner(hs6_treated, hs6_comparison, partners=None):
    """China's exports (kg) by HS6, M49 partner and month: GACC HS8 data for treated lines (2019-2026) and
    comparison lines (2025-2026), Comtrade for comparison lines (2019-2024)."""
    N = partner_m49()
    T = pd.read_csv(PROC / "treated_hs8_partner_month.csv", dtype={"hs8": str, "hs6": str, "period": str, "pcode": str})
    T = T.merge(N[["pcode", "m49"]], on="pcode")
    T = T[T.hs6.isin(hs6_treated)].groupby(["hs6", "m49", "period"], as_index=False).kg.sum()
    CT = pd.read_csv(RAW / "comtrade" / "china_exports_hs6_monthly.csv", dtype={"cmdCode": str, "period": str},
                     low_memory=False)
    CT = CT[(~CT.isAggregate.astype(str).eq("True")) & CT.cmdCode.isin(hs6_comparison)
            & (CT.period <= "202412") & (CT.partnerCode != 0)]
    CT = (CT.groupby(["cmdCode", "partnerCode", "period"], as_index=False).netWgt.sum()
          .rename(columns={"cmdCode": "hs6", "partnerCode": "m49", "netWgt": "kg"}))
    C8 = pd.read_csv(PROC / "comparison_hs8_partner_month.csv",
                     dtype={"hs8": str, "hs6": str, "period": str, "pcode": str}).merge(N[["pcode", "m49"]], on="pcode")
    C8 = C8[C8.hs6.isin(hs6_comparison)].groupby(["hs6", "m49", "period"], as_index=False).kg.sum()
    X = pd.concat([T, CT, C8])
    X["m49"] = X.m49.astype(int)
    if partners is not None:
        X = X[X.m49.isin(partners)]
    return X.groupby(["hs6", "m49", "period"], as_index=False).kg.sum()
