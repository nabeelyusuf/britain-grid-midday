"""Test 2: when the day-ahead SOLAR forecast misses, does the day-ahead DEMAND forecast miss by the same amount?
demand error = actual - forecast; solar error = NESO's solar estimate - solar forecast issued ~08:00 the day before.
If solar drives the misses, 1 MW of extra sun should mean about 1 MW less grid demand (slope near -1)."""
import sys, os, glob
import numpy as np, pandas as pd
sys.stdout.reconfigure(encoding="utf-8")
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
d = pd.read_pickle(os.path.join(D, "joined.pkl"))
p = pd.concat([pd.read_csv(x) for x in sorted(glob.glob(os.path.join(D, "raw", "solar_dayahead_*.csv")))])
p["Date"] = pd.to_datetime(p["Date"]); p = p.sort_values("issued").drop_duplicates(["Date", "sp"], keep="last")
n0 = len(d); d = d.merge(p[["Date", "sp", "solar_f", "wind_f"]], on=["Date", "sp"], how="left")
print("solar forecast coverage by year %", (d.solar_f.notna().groupby(d.yr).mean() * 100).round(1).to_dict())
d = d.dropna(subset=["solar_f", "solar", "e"]); d["se"] = d.solar - d.solar_f; d["we"] = d.ewind - d.wind_f
m = d[d.sp.between(23, 32) & d.Date.dt.month.between(4, 9)].copy()
def fit(g):
    X = np.column_stack([np.ones(len(g)), g.se, g.we]); b = np.linalg.lstsq(X, g.e, rcond=None)[0]
    r = g.e - X @ b; return pd.Series({"solar_slope": b[1], "wind_slope": b[2], "R2": 1 - r.var() / g.e.var()})
day = m.groupby("Date")[["e", "se", "we"]].mean(); day["yr"] = day.index.year
r = day.groupby("yr")[["e", "se", "we"]].apply(fit).round(2)
r["corr"] = day.groupby("yr").apply(lambda g: g.e.corr(g.se)).round(2)
# what the demand error would have been had the solar and wind forecasts been right (fixed slope -1, not fitted)
m["clean"] = (m.e + m.se).abs(); m["clean2"] = (m.e + m.se + m.we).abs()
r["days"] = day.groupby("yr").size(); r["demand_MAE"] = m.groupby("yr").a.mean().round(0); r["solar_MAE"] = m.se.abs().groupby(m.yr).mean().round(0)
r["MAE_if_solar_right"] = m.groupby("yr").clean.mean().round(0); r["MAE_if_solar_wind_right"] = m.groupby("yr").clean2.mean().round(0)
print("\nApr-Sep, 11:00-16:00\n", r.to_string())
rng = np.random.default_rng(0)
for y, g in day.groupby("yr"):
    wk = g.groupby(np.arange(len(g)) // 7); parts = [x for _, x in wk]
    s = [fit(pd.concat([parts[i] for i in rng.integers(0, len(parts), len(parts))])).solar_slope for _ in range(400)]
    print(y, "solar slope 95% range (weekly blocks)", np.percentile(s, [2.5, 97.5]).round(2))
# placebo: at night there is no sun, so a solar-shaped problem should not appear
nt = d[d.sp.between(1, 12) & d.Date.dt.month.between(4, 9)]
print("\nplacebo, night MAE by year", nt.groupby("yr").a.mean().round(0).to_dict())
