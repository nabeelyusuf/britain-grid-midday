"""Is the weaker 2026 link just one odd day? Refit without extremes and with a robust slope."""
import os, sys, numpy as np, pandas as pd
sys.stdout.reconfigure(encoding="utf-8")
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
j = pd.read_pickle(os.path.join(D, "joined_pv.pkl")); p = pd.concat([pd.read_csv(os.path.join(D, "raw", f"solar_dayahead_{y}.csv")) for y in range(2021, 2027)]); p["Date"] = pd.to_datetime(p.Date)
p = p.sort_values("issued").drop_duplicates(["Date", "sp"], keep="last")
q = j[j.sp.between(23, 32) & j.Date.dt.month.between(4, 9)].merge(p[["Date", "sp", "solar_f", "issued"]], on=["Date", "sp"]).dropna(subset=["solar_f"]); q["se"] = q.solar - q.solar_f
d = q.groupby("Date").agg(e=("e", "mean"), se=("se", "mean"), solar=("solar", "mean"), pv=("pv", "mean"), sf=("solar_f", "mean"), y=("y", "mean"), f=("f", "mean"), n=("sp", "size")); d["yr"] = d.index.year
print("most extreme solar misses\n", d.reindex(d.se.abs().sort_values(ascending=False).index).head(7).round(0).to_string())
def ts(g): x, y = g.se.values, g.e.values; i, k = np.triu_indices(len(x), 1); dx = x[k] - x[i]; ok = np.abs(dx) > 1; return np.median((y[k] - y[i])[ok] / dx[ok])
ols = lambda g: np.polyfit(g.se, g.e, 1)[0]
for y, g in d.groupby("yr"):
    dfb = max(((abs(ols(g.drop(i)) - ols(g)), i) for i in g.index)); wo = g.drop(dfb[1])
    print(y, f"n={len(g)} all days {ols(g):.2f} | without most influential day ({dfb[1].date()}) {ols(wo):.2f} | robust median slope {ts(g):.2f} | corr {g.e.corr(g.se):.2f} -> {wo.e.corr(wo.se):.2f}")
rng = np.random.default_rng(0)
for y in (2024, 2025, 2026):
    g = d[d.yr == y]; g = g.drop(max(((abs(ols(g.drop(i)) - ols(g)), i) for i in g.index))[1]); parts = [x for _, x in g.groupby(np.arange(len(g)) // 7)]
    print(y, "95% range without that day", np.percentile([ols(pd.concat([parts[i] for i in rng.integers(0, len(parts), len(parts))])) for _ in range(1500)], [2.5, 97.5]).round(2))
big = d[d.yr == 2026].se.abs().idxmax(); q["fix"] = (q.e + q.se).abs(); z = q[(q.Date.dt.year == 2026)]
print("\n2026 midday miss: official", round(z.a.mean()), "with solar right", round(z.fix.mean()), "| dropping", big.date(), round(z[z.Date != big].a.mean()), round(z[z.Date != big].fix.mean()))
m = z.groupby(z.Date.dt.month)[["a", "fix"]].mean().round(0); print("by month\n", m.T.to_string()); print("\nmean signed error by month 2026", z.groupby(z.Date.dt.month)[["e", "se"]].mean().round(0).T.to_string())
