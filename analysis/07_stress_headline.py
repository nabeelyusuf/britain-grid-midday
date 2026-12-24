"""Does the headline survive other definitions, and what makes up the midday fall?"""
import os, sys, glob, numpy as np, pandas as pd
sys.stdout.reconfigure(encoding="utf-8"); pd.set_option("display.width", 220)
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
def date(s):
    t = s.astype(str).str.title(); a = pd.to_datetime(s, format="%Y-%m-%d", errors="coerce")
    for f in ("%d-%b-%Y", "%d-%b-%y"): a = a.fillna(pd.to_datetime(t, format=f, errors="coerce"))
    return a
h = pd.concat([pd.read_csv(p).assign(Date=lambda x: date(x.SETTLEMENT_DATE)) for p in sorted(glob.glob(os.path.join(D, "raw", "demand_20*.csv")))])
assert h.Date.notna().all(); h = h.rename(columns={"SETTLEMENT_PERIOD": "sp"}).drop_duplicates(["Date", "sp"]); h = h[(h.sp <= 48) & h.Date.dt.month.between(4, 9)]; h["yr"] = h.Date.dt.year
print("columns", [c for c in h.columns if c not in ("SETTLEMENT_DATE", "Date", "sp", "yr")])
w = h.pivot(index="Date", columns="sp", values="ND"); yr = w.index.year
print("\n1. Days (of 183) midday was below overnight, by definition of the windows")
rows = {}
for mn, (a, b) in {"11-16 (used)": (23, 32), "10-15": (21, 30), "12-15": (25, 30), "11-14": (23, 28), "10-17": (21, 34)}.items():
    for nn, (c, d) in {"00-06 (used)": (1, 12), "01-05": (3, 10), "00-05": (1, 10), "02-04": (5, 8)}.items():
        rows[mn, nn] = (w.loc[:, a:b].mean(axis=1) < w.loc[:, c:d].mean(axis=1)).groupby(yr).sum()
t = pd.DataFrame(rows).T; print(t.to_string()); print("every definition rises 2021->2026:", (t[2026] > 5 * t[2021].clip(lower=1)).all())
print("lowest half hour of the day falls between 10:00 and 17:00, days:", (w.idxmin(axis=1).between(21, 34)).groupby(yr).sum().to_dict())
wk = w.index.dayofweek < 5; g = w.loc[:, 23:32].mean(axis=1) < w.loc[:, 1:12].mean(axis=1); print("weekdays only", g[wk].groupby(yr[wk]).agg(["sum", "size"]).to_dict("index"))
print("\n2. Midday 11-16 and overnight averages by component (MW)")
num = [c for c in ["ND", "EMBEDDED_SOLAR_GENERATION", "EMBEDDED_WIND_GENERATION", "PUMP_STORAGE_PUMPING"] if c in h]
for name, (a, b) in {"midday": (23, 32), "overnight": (1, 12)}.items():
    x = h[h.sp.between(a, b)].copy(); x[num] = x[num].apply(pd.to_numeric, errors="coerce"); y = x.groupby("yr")[num].mean(); y["underlying"] = y.ND + y.EMBEDDED_SOLAR_GENERATION + y.EMBEDDED_WIND_GENERATION
    print(name, "\n", y.round(0).to_string(), "\n change 2021->2026", (y.loc[2026] - y.loc[2021]).round(0).to_dict(), "\n change 2022->2026", (y.loc[2026] - y.loc[2022]).round(0).to_dict())
print("\n3. Counterfactual: days midday would be below overnight with solar held at 2021 capacity")
h["alt"] = h.ND + h.EMBEDDED_SOLAR_GENERATION * (1 - h[h.yr == 2021].EMBEDDED_SOLAR_CAPACITY.mean() / h.EMBEDDED_SOLAR_CAPACITY); v = h.pivot(index="Date", columns="sp", values="alt")
print((v.loc[:, 23:32].mean(axis=1) < v.loc[:, 1:12].mean(axis=1)).groupby(yr).sum().to_dict())

import json
r = lambda x: {int(k): int(round(v)) for k, v in x.items()}
a = h[h.sp.between(23, 32)].groupby("yr")[["ND", "EMBEDDED_SOLAR_GENERATION"]].mean()
json.dump({"range": {int(y): [int(t[y].min()), int(t[y].max())] for y in t}, "defs": len(t), "weekday": r(g[wk].groupby(yr[wk]).sum()), "actual": r(g.groupby(yr).sum()), "no_growth": r((v.loc[:, 23:32].mean(axis=1) < v.loc[:, 1:12].mean(axis=1)).groupby(yr).sum()),
 "since2022": [int(round(a.ND[2026] - a.ND[2022])), int(round(a.EMBEDDED_SOLAR_GENERATION[2026] - a.EMBEDDED_SOLAR_GENERATION[2022]))]}, open(os.path.join(D, "stress.json"), "w"))
