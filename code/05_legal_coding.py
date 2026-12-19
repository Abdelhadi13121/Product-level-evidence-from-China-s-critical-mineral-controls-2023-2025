"""Legal treatment status of each HS8 line, from the reference customs codes (10-digit) in the MOFCOM/GACC announcements.
full    = every 10-digit subheading of the HS8 is listed (or the HS8 is element-specific and the element is listed)
partial = only some 10-digit subheadings are listed, or listing is by technical grade within the HS8
none    = HS8 belongs to a treated HS6 line but no subheading is listed (within-line comparator)
pre2022 = bismuth codes that expired in 2021 (not used)
Reference codes as quoted in MOFCOM-GACC Announcements 2023 No. 23 (Ga/Ge), 2023 No. 39 (graphite), 2024 No. 33 (Sb),
2025 No. 10 (W/Te/Bi/Mo/In) and 2025 No. 18 (Sm, Gd, Tb, Dy, Lu, Sc, Y). Tungsten oxides (2825901200/1910/1920) are listed
but HS6 282590 is not in the download set. 28469096 (other yttrium compounds) is split into 2846909601 (LED phosphors,
not listed) and 2846909690 (listed), so it is partially listed.
Output: data/processed/hs8_legal_status.csv"""
import pandas as pd
from common import REF, PROC
H=pd.read_csv(REF/"hs8_codes.csv",dtype=str)
W={"W1":("2023-23","2023-07-03","2023-08"),"W2":("2023-39","2023-10-20","2023-12"),"W3":("2024-33","2024-08-15","2024-09"),
   "W4":("2025-10","2025-02-04","2025-02"),"W5":("2025-18","2025-04-04","2025-04")}
R=[  # hs8, wave, status, listed reference codes / basis, element
("81129210","W1","full","8112921010, 8112921090","Ge"),("81129910","W1","full","8112991000","Ge"),
("81129290","W1","full","8112929010 (quoted as 8110929010), 8112929090","Ga"),("81129990","W1","full","8112999000","Ga"),
("28256000","W1","partial","2825600002 (GeO2; line shared with ZrO2)","Ge"),
("81129220","W1","none","not listed","V"),("81129230","W1","none","not listed (2025-10 lists only In phosphide/organics)","In"),
("81129240","W1","none","not listed","Nb"),("81129920","W1","none","not listed","V"),("81129930","W1","none","not listed","In"),("81129940","W1","none","not listed","Nb"),
("25041010","W2","full","2504101000","graphite"),("25041091","W2","full","2504109100","graphite"),("25041099","W2","none","not listed","graphite"),
("38011000","W2","partial","3801100030 (high-purity/strength/density only)","graphite"),("38019010","W2","full","3801901000","graphite"),
("38019090","W2","partial","3801909010","graphite"),
("26171010","W3","full","2617101000","Sb"),("26171090","W3","full","2617109001, 2617109090","Sb"),("28258000","W3","partial","2825800010","Sb"),
("81101010","W3","full","8110101000","Sb"),("81101020","W3","full","8110102000","Sb"),("81102000","W3","full","8110200000","Sb"),("81109000","W3","full","8110900000","Sb"),
("28418010","W4","full","2841801000","W"),("28418020","W4","none","not listed","W"),("28418030","W4","none","not listed","W"),("28418040","W4","none","not listed","W"),("28418090","W4","none","not listed","W"),
("28499020","W4","full","2849902000","W"),("28499010","W4","none","not listed","B"),("28499090","W4","none","not listed","other"),
("81019400","W4","partial","8101940001 (solid W >=97%, W-Cu, W-Ni-Fe/Cu alloys)","W"),("81019910","W4","partial","8101991001","W"),("81019990","W4","partial","8101999001","W"),
("81011000","W4","none","not listed","W"),("72028010","W4","none","not listed","W"),("72028020","W4","none","not listed","W"),
("28045000","W4","partial","2804500001 (Te; line shared with B)","Te"),("81021000","W4","partial","8102100001 (>=97% Mo, <=50um)","Mo"),
("81061010","W4","partial","8106101091, 8106101092, 8106101099","Bi"),("81061090","W4","partial","8106109090","Bi"),
("81069010","W4","partial","8106901019, 8106901029, 8106901099","Bi"),("81069090","W4","partial","8106909090","Bi"),("81060010","W4","pre2022","pre-2022 code","Bi"),("81060090","W4","pre2022","pre-2022 code","Bi"),
]
# rare earths (W5): element-specific HS8 lines
el={"11":"Nd","12":"Dy","13":"Tb","14":"La","15":"Ce","16":"Pr","17":"Y","18":"Sc"}
ctrl={"Dy","Tb","Y","Sc","Sm","Gd","Lu"}
for k,e in el.items(): R.append(("280530"+k,"W5","full" if e in ctrl else "none","280530"+k+"00" if e in ctrl else "not listed",e))
R+= [("28053019","W5","partial","2805301910 (Sm, Gd, Lu metal)","Sm/Gd/Lu+other"),("28053021","W5","partial","alloys of listed elements","mixed"),("28053029","W5","partial","alloys of listed elements","mixed")]
ox={"11":"Y","12":"La","13":"Nd","14":"Eu","15":"Dy","16":"Tb","17":"Pr","18":"Lu","21":"Tb","22":"Dy","23":"La","24":"Nd","25":"Pr","26":"Y","31":"Tb","32":"Dy","33":"La","34":"Nd","35":"Pr","36":"Y",
    "41":"La","42":"Tb","43":"Dy","44":"Nd","45":"Pr","46":"Y","91":"La","92":"Nd","93":"Tb","94":"Dy","95":"Pr","96":"Y"}
for k,e in ox.items():
    if k=="96": R.append(("28469096","W5","partial","2846909690 only (2846909601 LED phosphors not listed)","Y")); continue
    R.append(("284690"+k,"W5","full" if e in ctrl else "none","284690"+k+"00" if e in ctrl else "not listed"+(" (Eu: 2025-57, suspended before entry into force)" if e=="Eu" else ""),e))
for k in ["19","28","29","39","48","49","99"]: R.append(("284690"+k,"W5","partial","10-digit subheadings for Sm/Gd/Lu/Sc compounds and mixtures","mixed"))
R+= [("85051110","W5","partial","Dy/Tb-containing NdFeB and SmCo only (2025-18; 2025-61 suspended)","magnets"),("85051190","W5","none","not listed","magnets")]
C=pd.DataFrame(R,columns=["hs8","wave","legal_status","basis","element"])
C["announcement"]=C.wave.map(lambda w:W[w][0]); C["announced"]=C.wave.map(lambda w:W[w][1]); C["effective_month"]=C.wave.map(lambda w:W[w][2])
M=H[H.role!="control"].drop(columns=["announced"]).merge(C,on="hs8",how="left")
print("unclassified:",M[M.legal_status.isna()].hs8.tolist())
M=M[["hs8","hs6","gacc_description","element","wave","announcement","announced","effective_month","legal_status","basis","years_in_tariff"]]
M.to_csv(PROC/"hs8_legal_status.csv",index=False); print(M.groupby(["wave","legal_status"]).size().unstack(fill_value=0))
