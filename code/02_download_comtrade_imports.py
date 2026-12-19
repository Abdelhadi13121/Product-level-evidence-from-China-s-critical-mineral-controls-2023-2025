"""Mirror data for the transshipment test: monthly imports of 19 HS6 products by the US, Japan, Germany,
the Netherlands, India and Korea, by origin, 2022-01 .. 2026-08 (UN Comtrade public preview API).
Every call is cached in data_raw/cache_mirror, so the script can be stopped (Ctrl+C) and restarted at any time.
Output: data/raw/comtrade/mirror_imports_hs6_monthly.csv
Run:   python code/02_download_comtrade_imports.py
The file used in the analysis was downloaded in November 2026; a new download returns later revisions."""
import json, os, time, sys, csv
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RAW = os.path.join(ROOT, "data", "raw", "comtrade"); CACHE = os.path.join(RAW, "cache_imports"); os.makedirs(CACHE, exist_ok=True)
OUT = os.path.join(RAW, "mirror_imports_hs6_monthly.csv"); LOG = os.path.join(RAW, "mirror_download_log.txt")

TREATED = ["282580", "811010", "250410", "284180", "810610", "811292", "811299", "284690", "280530"]
CONTROL = ["810411", "811100", "280469", "720221", "282300", "281820", "283691", "251110", "252922", "800110"]
CODES = TREATED + CONTROL
REPORTERS = {842: "USA", 392: "Japan", 276: "Germany", 528: "Netherlands", 699: "India", 410: "Korea"}
LAST = {410: "202512"}                      # Korea is published only to Dec 2025
PERIODS = [f"{y}{m:02d}" for y in range(2022, 2027) for m in range(1, 13) if f"{y}{m:02d}" <= "202608"]
URL = "https://comtradeapi.un.org/public/v1/preview/C/M/HS"

def log(msg):
    print(msg, flush=True)
    with open(LOG, "a", encoding="utf-8") as f: f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + msg + "\n")

def fetch(rep, per, codes):
    """Return list of rows; splits the code list when the 500-row cap is hit. Caches non-error responses."""
    key = os.path.join(CACHE, f"{rep}_{per}_{codes[0]}_{len(codes)}.json")
    if os.path.exists(key):
        with open(key, encoding="utf-8") as f: data = json.load(f)
    else:
        params = dict(reporterCode=rep, period=per, cmdCode=",".join(codes), flowCode="M",
                      customsCode="C00", motCode=0, partner2Code=0, includeDesc="false")
        data = None
        for attempt in range(10):
            try:
                r = requests.get(URL, params=params, timeout=60)
            except requests.RequestException as e:
                log(f"  network error {e.__class__.__name__}; retry"); time.sleep(10); continue
            if r.status_code == 200:
                j = r.json()
                if j.get("error"): log(f"  API error {rep} {per}: {j['error']}"); time.sleep(10); continue
                data = j.get("data") or []; break
            wait = min(120, 8 * (attempt + 1))
            log(f"  HTTP {r.status_code} for {rep} {per}; waiting {wait}s"); time.sleep(wait)
        if data is None:
            log(f"  GAVE UP {rep} {per} ({len(codes)} codes)"); return None
        with open(key, "w", encoding="utf-8") as f: json.dump(data, f)
        time.sleep(1.5)
    if len(data) >= 500 and len(codes) > 1:           # truncated: split
        h = (len(codes) + 1) // 2
        a, b = fetch(rep, per, codes[:h]), fetch(rep, per, codes[h:])
        return None if a is None or b is None else a + b
    return data

def main():
    jobs = [(rep, per) for rep in REPORTERS for per in PERIODS if per <= LAST.get(rep, "999999")]
    rows, failed = [], []
    for i, (rep, per) in enumerate(jobs, 1):
        d = fetch(rep, per, CODES)
        if d is None: failed.append((rep, per)); continue
        for x in d:
            if x.get("partnerCode") == 0: continue          # drop the World total
            rows.append([x["period"], rep, REPORTERS[rep], x["cmdCode"], x["partnerCode"], x.get("partnerISO") or "",
                         x.get("netWgt"), x.get("qty"), x.get("qtyUnitAbbr") or "", x.get("primaryValue")])
        if i % 10 == 0 or i == len(jobs): log(f"[{i}/{len(jobs)}] {REPORTERS[rep]} {per}: {len(rows)} rows so far")
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["period", "reporterCode", "reporter", "cmdCode", "partnerCode", "partnerISO", "netWgt", "qty", "qtyUnit", "primaryValue"]); w.writerows(rows)
    log(f"DONE: {len(rows)} rows written to {OUT}; failed calls: {len(failed)} {failed[:10]}")
    if failed: log("Run the script again to retry the failed calls (finished calls are cached).")

if __name__ == "__main__":
    main()
