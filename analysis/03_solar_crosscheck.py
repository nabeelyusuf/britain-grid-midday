"""Are NESO's solar estimates comparable across years? Cross-check with Sheffield Solar's PV_Live (independent national estimate)."""
import sys, os, json, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
sys.stdout.reconfigure(encoding="utf-8")
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data"); P = os.path.join(D, "raw", "pvlive.csv")
def get(y):
    u = f"https://api.pvlive.uk/pvlive/api/v4/gsp/0?start={y}-01-01T00:30:00&end={y+1}-01-01T00:00:00&extra_fields=capacity_mwp"
    r = json.load(urllib.request.urlopen(u, timeout=60)); return pd.DataFrame(r["data"], columns=r["meta"])
if not os.path.exists(P):
    with ThreadPoolExecutor(2) as ex: pd.concat(ex.map(get, range(2021, 2027))).to_csv(P, index=False)
v = pd.read_csv(P); print("pvlive rows", len(v), v.datetime_gmt.min(), v.datetime_gmt.max(), "missing", v.generation_mw.isna().sum())
t = (pd.to_datetime(v.datetime_gmt, utc=True) - pd.Timedelta(minutes=30)).dt.tz_convert("Europe/London")  # PV_Live stamps the END of the half hour
v["Date"] = t.dt.tz_localize(None).dt.normalize(); v["sp"] = t.dt.hour * 2 + t.dt.minute // 30 + 1
d = pd.read_pickle(os.path.join(D, "joined.pkl")).merge(v[["Date", "sp", "generation_mw", "capacity_mwp"]].drop_duplicates(["Date", "sp"]), on=["Date", "sp"], how="left").rename(columns={"generation_mw": "pv", "capacity_mwp": "pvcap"})
d.to_pickle(os.path.join(D, "joined_pv.pkl"))
m = d[d.sp.between(23, 32) & d.Date.dt.month.between(4, 9)]
print("alignment check, corr NESO vs PV_Live at shifts", {k: round(d.solar.corr(d.pv.shift(k)), 4) for k in (-1, 0, 1)})
print("\nApr-Sep 11:00-16:00 averages\n", m.groupby("yr")[["nd", "solar", "pv", "cap", "pvcap"]].mean().round(0).to_string())
q = d.groupby(d.Date.dt.to_period("Q"))[["cap", "pvcap"]].mean().round(0); print("\ncapacity by quarter\n", q.T.to_string())
c = d.groupby("Date").cap.mean().diff(); print("\nbiggest one-day jumps in NESO capacity\n", c[c.abs() > 300].round(0).to_string())
day = m.groupby("Date")[["e", "solar", "pv", "nd"]].mean(); day["yr"] = day.index.year
s = pd.concat([pd.read_csv(os.path.join(D, "raw", f"solar_dayahead_{y}.csv")) for y in range(2021, 2027)]); s["Date"] = pd.to_datetime(s.Date); s = s[s.sp.between(23, 32)].groupby("Date").solar_f.mean(); day["sf"] = s
day = day.dropna()
for name in ("solar", "pv"):
    print(f"\nslope of demand error on solar error, using {name}:", {y: round(np.polyfit(g[name] - g.sf, g.e, 1)[0], 2) for y, g in day.groupby("yr")}, "| mean solar error:", (day[name] - day.sf).groupby(day.yr).mean().round(0).to_dict())
g = day[day.yr >= 2025]; print("\nmonthly slope 2025-26 (pv)", {str(k): round(np.polyfit(x.pv - x.sf, x.e, 1)[0], 2) for k, x in g.groupby(g.index.to_period("M"))})
