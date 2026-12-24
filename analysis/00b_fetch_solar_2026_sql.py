"""2026 is still being written, so the full file downloads slowly. Ask the data portal for only the
day-ahead rows (issued 08:00-08:59 UTC on D-1) in one SQL query."""
import json, urllib.request, urllib.parse, csv, os, sys
R = "31861619-0b86-47ba-bac2-d008a760af54"
out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "raw", "solar_dayahead_2026.csv")
q = f'''SELECT "SETTLEMENT_DATE","SETTLEMENT_PERIOD","EMBEDDED_WIND_FORECAST","EMBEDDED_WIND_CAPACITY","EMBEDDED_SOLAR_FORECAST","EMBEDDED_SOLAR_CAPACITY","Forecast_Datetime"
FROM "{R}" WHERE "Forecast_Datetime"::text LIKE '%{sys.argv[1] if len(sys.argv) > 1 else ""} 08:%' AND "SETTLEMENT_DATE"::date - "Forecast_Datetime"::date = 1 LIMIT 32000'''
u = "https://api.neso.energy/api/3/action/datastore_search_sql?" + urllib.parse.urlencode({"sql": q})
try: r = json.load(urllib.request.urlopen(u, timeout=100))["result"]["records"]
except urllib.error.HTTPError as e: sys.exit(f"HTTP {e.code} {e.read()[:600]}")
assert 1000 < len(r) < 32000, len(r)
r.sort(key=lambda x: (x["SETTLEMENT_DATE"], int(x["SETTLEMENT_PERIOD"]), x["Forecast_Datetime"]))
with open(out, "w", newline="") as f:
    w = csv.writer(f); w.writerow(["Date", "sp", "wind_f", "wind_cap", "solar_f", "solar_cap", "issued"])
    for x in r: w.writerow([x["SETTLEMENT_DATE"][:10], x["SETTLEMENT_PERIOD"], x["EMBEDDED_WIND_FORECAST"], x["EMBEDDED_WIND_CAPACITY"], x["EMBEDDED_SOLAR_FORECAST"], x["EMBEDDED_SOLAR_CAPACITY"], x["Forecast_Datetime"]])
print("rows", len(r), r[0]["Forecast_Datetime"], r[-1]["Forecast_Datetime"], r[-1]["SETTLEMENT_DATE"])
