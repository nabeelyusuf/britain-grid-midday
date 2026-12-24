"""Leak and luck checks. usage: 11_audit.py timing | seed N | shuffle"""
import os, sys, numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor as G
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data"); d = pd.read_pickle(os.path.join(D, "features.pkl")); mode = sys.argv[1]
if mode == "timing":
    f = pd.read_csv(os.path.join(D, "raw", "demand_forecast_performance.csv"), encoding="utf-8-sig"); pub = pd.to_datetime(f.Publish_Datetime, utc=True).groupby(pd.to_datetime(f.Date)).min()
    p = pd.concat([pd.read_csv(os.path.join(D, "raw", f"solar_dayahead_{y}.csv")) for y in range(2021, 2027)]); iss = pd.to_datetime(p.issued, utc=True, format="mixed").groupby(pd.to_datetime(p.Date)).max()
    j = pd.concat([pub.rename("pub"), iss.rename("iss")], axis=1).dropna(); late = j.iss > j["pub"]; print("days", len(j), "| solar forecast issued after the official demand forecast:", int(late.sum()), "| of which 2025-26:", int(late[late.index >= "2025"].sum()))
    early = (pd.Series(j.index, index=j.index).dt.tz_localize("Europe/London") - pd.Timedelta(hours=16)).dt.tz_convert("UTC"); print("D-1 08:00 outturn after publication on", int((early > j["pub"]).sum()), "days"); P = f.assign(Date=pd.to_datetime(f.Date)).drop_duplicates(["Date", "Settlement_Period"], keep="last").pivot(index="Date", columns="Settlement_Period", values="Demand_Outturn")
    s = d.sample(300, random_state=0); bad = sum(abs(r.y_lag2 - P[r.sp].get(r.Date - pd.Timedelta(days=2), np.nan)) > 0 for r in s.itertuples()); print("lag spot checks wrong:", bad, "of 300"); sys.exit()
CAL = ["sp", "dow", "hol", "hol_near", "xmas", "doy_s", "doy_c", "trend"]; X = CAL + ["solar_f", "solar_cap", "wind_f", "temperature_2m", "shortwave_radiation", "wind_speed_10m", "cloud_cover", "temp24", "f", "e_lag2", "e_lag7", "e_m7", "e_m28", "e_early", "e_day2", "f_early_gap"]
seed = int(sys.argv[2]) if mode == "seed" else 0; rng = np.random.default_rng(seed); r = []
for q in pd.period_range("2025Q1", "2026Q4", freq="Q"):
    s = q.start_time; tr = d[(d.Date < s - pd.Timedelta(days=2)) & d.y_m28.notna()]; te = d[(d.Date >= s) & (d.Date <= q.end_time)].dropna(subset=["y"]); y = tr.e
    if mode == "seed": days = tr.Date.unique(); keep = rng.choice(days, int(len(days) * .8), replace=False); tr = tr[tr.Date.isin(keep)]; y = tr.e
    if mode == "shuffle": u = tr.Date.unique(); mp = dict(zip(u, rng.permutation(u))); k = tr.set_index(["Date", "sp"]).e; y = pd.Series(k.reindex(pd.MultiIndex.from_arrays([tr.Date.map(mp), tr.sp])).values, index=tr.index).fillna(0)
    g = G(loss="absolute_error", learning_rate=.06, max_iter=220, max_leaf_nodes=8, min_samples_leaf=600, l2_regularization=5, early_stopping=False, random_state=seed).fit(tr[X], y, sample_weight=.5 ** ((s - tr.Date).dt.days / 540))
    r.append(pd.DataFrame({"o": te.e.abs(), "m": (te.e - g.predict(te[X])).abs()}))
r = pd.concat(r); print(mode, seed, f"improvement 2025-26 {100*(1-r.m.mean()/r.o.mean()):.1f}%", flush=True)
