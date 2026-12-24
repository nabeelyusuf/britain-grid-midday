"""Stream one year of NESO's embedded solar/wind forecast archive (~500 MB) and keep only the
day-ahead view: forecasts issued 08:00-08:59 UTC on day D-1 for each half hour of day D,
i.e. known before the ~09:45 demand forecast is published. usage: script YEAR RESOURCE_ID"""
import sys, os, csv, json, urllib.request, io, time
from datetime import date
y, rid = sys.argv[1:3]
out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "raw", f"solar_dayahead_{y}.csv")
req = f"https://api.neso.energy/api/3/action/resource_show?id={rid}"
u = json.load(urllib.request.urlopen(req, timeout=30))["result"]["url"]
PART = f".{os.getpid()}.part"; t = time.time(); n = k = 0; cache = {}
def lead(a, b):
    if (a, b) not in cache: cache[a, b] = (date.fromisoformat(a) - date.fromisoformat(b)).days
    return cache[a, b]
with urllib.request.urlopen(u, timeout=60) as r, open(out + PART, "w", newline="") as f:
    rd = csv.reader(io.TextIOWrapper(io.BufferedReader(r, 1 << 20), encoding="utf-8-sig")); w = csv.writer(f)
    head = next(rd); C = [head.index(c) for c in ("SETTLEMENT_DATE", "SETTLEMENT_PERIOD", "EMBEDDED_WIND_FORECAST", "EMBEDDED_WIND_CAPACITY", "EMBEDDED_SOLAR_FORECAST", "EMBEDDED_SOLAR_CAPACITY", "Forecast_Datetime")]
    w.writerow(["Date", "sp", "wind_f", "wind_cap", "solar_f", "solar_cap", "issued"])
    for x in rd:
        n += 1; i = x[C[6]]
        if i[11:13] == "08" and lead(x[C[0]][:10], i[:10]) == 1: w.writerow([x[C[0]][:10], *[x[c] for c in C[1:6]], i]); k += 1
os.replace(out + PART, out)
print(y, "read", n, "kept", k, f"{time.time()-t:.0f}s")
