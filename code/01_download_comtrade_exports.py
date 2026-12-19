"""
Step 1 of the data gate: China's monthly exports by destination, HS 6-digit.
Source: UN Comtrade public preview API (no key needed). China is the reporter,
so these are China's own customs declarations by destination country.

Run:   python code/01_download_comtrade_exports.py
Output: data/raw/comtrade/china_exports_hs6_monthly.csv   (+ a log and a cache folder)
The file used in the analysis was downloaded in November 2026; a new download returns later revisions.

Safe to stop and restart: every answered call is cached on disk and skipped next time.
Optional: put a free Comtrade subscription key in the COMTRADE_KEY environment
variable to use the full API instead of the preview (faster, higher limits).
"""
import csv, json, os, sys, time, itertools, datetime as dt
from pathlib import Path
import requests

HERE = Path(__file__).resolve().parent
RAW = HERE.parent / "data" / "raw" / "comtrade"
REF = HERE.parent / "data" / "reference"
CACHE = RAW / "cache_exports"
RAW.mkdir(parents=True, exist_ok=True); CACHE.mkdir(exist_ok=True)
LOG = RAW / "download_log.txt"

START = (2019, 1)                 # first month requested
REPORTER = "156"                  # China
FLOW = "X"                        # exports
BATCH = 5                         # HS codes per call (preview caps a call at 500 rows)
PAUSE = 1.3                       # seconds between calls
KEY = os.environ.get("COMTRADE_KEY", "").strip()
BASE = ("https://comtradeapi.un.org/data/v1/get/C/M/HS" if KEY
        else "https://comtradeapi.un.org/public/v1/preview/C/M/HS")
ROW_CAP = 100000 if KEY else 500


def log(msg):
    line = f"{dt.datetime.now():%Y-%m-%d %H:%M:%S}  {msg}"
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def months():
    today = dt.date.today()
    y, m = START
    while (y, m) <= (today.year, today.month):
        yield f"{y}{m:02d}"
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def call(period, codes):
    """One API call, cached. Returns the parsed JSON dict."""
    tag = f"{period}_{'-'.join(codes)}.json"
    fp = CACHE / tag
    if fp.exists():
        return json.loads(fp.read_text(encoding="utf-8"))
    params = {"reporterCode": REPORTER, "period": period,
              "cmdCode": ",".join(codes), "flowCode": FLOW}
    headers = {"Ocp-Apim-Subscription-Key": KEY} if KEY else {}
    wait = 5
    for attempt in range(8):
        try:
            r = requests.get(BASE, params=params, headers=headers, timeout=60)
            if r.status_code == 200:
                js = r.json()
                fp.write_text(json.dumps(js), encoding="utf-8")
                time.sleep(PAUSE)
                return js
            log(f"HTTP {r.status_code} for {period} {codes} - retry in {wait}s")
        except Exception as e:                       # network hiccup
            log(f"{type(e).__name__} for {period} {codes} - retry in {wait}s")
        time.sleep(wait); wait = min(wait * 2, 300)
    log(f"GAVE UP on {period} {codes}")
    return None


def fetch(period, codes, out, problems):
    js = call(period, codes)
    if js is None:
        problems.append((period, ",".join(codes), "no_answer")); return
    rows = js.get("data") or []
    n = js.get("count", len(rows))
    if n >= ROW_CAP and len(codes) > 1:              # truncated: split and retry
        for c in codes:
            fetch(period, [c], out, problems)
        return
    if n >= ROW_CAP:
        problems.append((period, codes[0], "possibly_truncated"))
    out.extend(rows)


def main():
    codes = []
    with open(REF / "products.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            codes.append(row["hs6"].strip())
    codes = sorted(set(codes))
    batches = [codes[i:i + BATCH] for i in range(0, len(codes), BATCH)]
    per = list(months())
    log(f"{len(codes)} HS6 codes, {len(per)} months, {len(batches) * len(per)} calls "
        f"({'full API' if KEY else 'public preview'})")
    out, problems, empty_run = [], [], 0
    for i, p in enumerate(per, 1):
        before = len(out)
        for b in batches:
            fetch(p, b, out, problems)
        got = len(out) - before
        log(f"[{i}/{len(per)}] {p}: {got} rows")
        empty_run = empty_run + 1 if got == 0 else 0
    if not out:
        log("No data returned at all - see download_log.txt"); sys.exit(1)
    keys = sorted(set(itertools.chain.from_iterable(r.keys() for r in out)))
    dest = RAW / "china_exports_hs6_monthly.csv"
    with open(dest, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(out)
    with open(RAW / "download_problems.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["period", "codes", "problem"]); w.writerows(problems)
    last = max(str(r.get("period")) for r in out)
    log(f"DONE: {len(out)} rows -> {dest.name}; last month with data {last}; "
        f"{len(problems)} problem calls (see download_problems.csv)")


if __name__ == "__main__":
    main()
