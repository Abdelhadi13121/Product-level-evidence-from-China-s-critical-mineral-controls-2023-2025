"""Mirror-gap measure of indirect shipment, for the origin-based importers (United States, Japan,
Korea, India). M = their recorded imports from China (country of origin); E = China's recorded exports to them,
shifted by a shipping lag of 0, 1 or 2 months, both summed over the
months each importer publishes. r = M/E in the 12 months before the control. Offset = (M - r E) in the
first or second year under control, divided by the fall in E relative to the pre-period.
Outputs: results/tables/mirror_gap_offsets.csv, mirror_gap_annual.csv"""
import pandas as pd

from common import EFF, TAB
from importer import WAVE, china_exports_by_partner, load_mirror

REP = {842: "USA", 392: "Japan", 410: "Korea", 699: "India"}
M = load_mirror()
CTRL = sorted(set(M.cmdCode) - set(WAVE))
E = china_exports_by_partner(list(WAVE), CTRL, partners=list(REP)).rename(columns={"kg": "E", "m49": "rep"})
I = (M[(M.partnerCode == "156") & M.reporterCode.isin(REP)]
     .groupby(["cmdCode", "reporterCode", "period"], as_index=False).kg.sum()
     .rename(columns={"cmdCode": "hs6", "reporterCode": "rep", "kg": "M"}))
published = {r: set(pd.PeriodIndex(M[M.reporterCode == r].period.str[:4] + "-" + M[M.reporterCode == r].period.str[4:],
                                   freq="M")) for r in REP}
cal = pd.period_range("2021-11", "2026-09", freq="M")


def series(df, col, h, r):
    x = df[(df.hs6 == h) & (df.rep == r)]
    return x.set_index(pd.PeriodIndex(x.period.str[:4] + "-" + x.period.str[4:], freq="M"))[col].reindex(cal, fill_value=0)


rows, ann = [], []
for h, w in WAVE.items():
    e = pd.Period(EFF[w], freq="M")
    for lag in [0, 1, 2]:
        # sum over importers, using only the months each importer publishes (E shifted by the lag first)
        s_m = sum(series(I, "M", h, r).where(cal.isin(published[r]), 0) for r in REP)
        el = sum(series(E, "E", h, r).shift(lag).fillna(0).where(cal.isin(published[r]), 0) for r in REP)

        def tot(s, k):
            a = e + 12 * k
            return s.loc[a:a + 11].sum() / 1e3

        r_ = tot(s_m, -1) / tot(el, -1) if tot(el, -1) > 0 else float("nan")
        for k in [0, 1]:
            excess = tot(s_m, k) - r_ * tot(el, k)
            loss = tot(el, -1) - tot(el, k)
            rows.append(dict(hs6=h, wave=w, lag=lag, year=k + 1, pre_ratio=r_, excess_t=excess, direct_loss_t=loss,
                             offset_pct=100 * excess / loss if loss else float("nan")))
        if lag == 0:
            for k, lab in [(-1, "pre12"), (0, "year1"), (1, "year2")]:
                ann.append(dict(hs6=h, wave=w, window=lab, importer_recorded_from_china_t=tot(s_m, k),
                                china_recorded_direct_t=tot(el, k)))
R = pd.DataFrame(rows)
R.to_csv(TAB / "mirror_gap_offsets.csv", index=False)
pd.DataFrame(ann).to_csv(TAB / "mirror_gap_annual.csv", index=False)
print(R[R.hs6.isin(["250410", "282580", "811010"])].round(2).to_string(index=False))
