"""Every number on the page comes from here. Demand is metered (NESO); solar is an estimate."""
import os, sys, json
import numpy as np, pandas as pd
sys.stdout.reconfigure(encoding="utf-8")
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = os.path.join(R, "data")
f = pd.read_csv(os.path.join(D, "raw", "demand_forecast_performance.csv"), encoding="utf-8-sig").rename(columns={"Settlement_Period": "sp", "Demand_Forecast": "f", "Demand_Outturn": "y"})
f["Date"] = pd.to_datetime(f.Date); f = f.drop_duplicates(["Date", "sp"], keep="last"); f = f[f.sp <= 48]
f["yr"] = f.Date.dt.year; f["a"] = (f.y - f.f).abs(); s = f[f.Date.dt.month.between(4, 9)]
MID, NIGHT = (23, 32), (1, 12); out = {}
prof = s.pivot_table(index="yr", columns="sp", values="y").round(0).astype(int); out["profile"] = {int(y): r.tolist() for y, r in prof.iterrows()}
a = s[s.sp.between(*MID)].groupby("Date").y.agg(["mean", "size"]); b = s[s.sp.between(*NIGHT)].groupby("Date").y.agg(["mean", "size"])
k = a.join(b, lsuffix="_m", rsuffix="_n"); full = (k.size_m == 10) & (k.size_n == 12); print("incomplete days dropped", (~full).sum()); k = k[full]
k["gap"] = (k.mean_m - k.mean_n).round(0).astype(int)
out["days"] = {int(y): {d.strftime("%m-%d"): int(v) for d, v in g.gap.items()} for y, g in k.groupby(k.index.year)}
out["below"] = {int(y): [int((g.gap < 0).sum()), len(g)] for y, g in k.groupby(k.index.year)}
out["avg"] = {int(y): [int(round(g.mean_m.mean())), int(round(g.mean_n.mean()))] for y, g in k.groupby(k.index.year)}
wk = k.index.dayofweek >= 5; out["below_weekend_2026"] = int(((k.gap < 0) & wk & (k.index.year == 2026)).sum())
out["lowest"] = {"date": str(k.gap.idxmin().date()), "gap": int(k.gap.min())}
out["mae"] = {int(y): [int(round(g[g.sp.between(*MID)].a.mean())), int(round(g[g.sp.between(*NIGHT)].a.mean()))] for y, g in s.groupby("yr")}
j = pd.read_pickle(os.path.join(D, "joined_pv.pkl")); m = j[j.sp.between(*MID) & j.Date.dt.month.between(4, 9)]
out["solar"] = {int(y): int(round(v)) for y, v in m.groupby("yr").solar.mean().items()}
p = pd.concat([pd.read_csv(os.path.join(D, "raw", f"solar_dayahead_{y}.csv")) for y in range(2021, 2027)]); p["Date"] = pd.to_datetime(p.Date); p = p.sort_values("issued").drop_duplicates(["Date", "sp"], keep="last")
q = m.merge(p[["Date", "sp", "solar_f"]], on=["Date", "sp"]).dropna(subset=["solar_f"]); q["se"] = q.solar - q.solar_f
dd = q.groupby("Date")[["e", "se"]].mean(); out["scatter"] = {int(y): [[int(round(r.se)), int(round(r.e))] for r in g.itertuples()] for y, g in dd.groupby(dd.index.year)}
out["slope"] = {int(y): [round(float(v), 2) for v in np.polyfit(g.se, g.e, 1)] for y, g in dd.groupby(dd.index.year)}
q["fix"] = (q.e + q.se).abs(); out["fix"] = {int(y): [int(round(g.a.mean())), int(round(g.fix.mean()))] for y, g in q.groupby("yr")}
z = q[q.yr == 2026]; out["fix_2026_months"] = {int(k): [int(round(g.a.mean())), int(round(g.fix.mean()))] for k, g in z.groupby(z.Date.dt.month)}
g = dd[(dd.index.year == 2026) & (dd.index != "2026-06-11")]; out["slope_2026_without_outlier"] = round(float(np.polyfit(g.se, g.e, 1)[0]), 2); out["outlier_2026"] = str(dd[dd.index.year == 2026].se.idxmin().date())
out["meta"] = {"halfhours": int(len(f)), "from": str(f.Date.min().date()), "to": str(f.Date.max().date())}
json.dump(out, open(os.path.join(D, "page_data.json"), "w"), separators=(",", ":"))
for x in ("below", "avg", "below_weekend_2026", "lowest", "mae", "solar", "slope", "fix", "meta"): print(x, out[x])
print("2026 profile low", min(out["profile"][2026]), "at period", int(np.argmin(out["profile"][2026])) + 1, "| 2021 low at period", int(np.argmin(out["profile"][2021])) + 1)
