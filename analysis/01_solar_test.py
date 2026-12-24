"""Test 1: did solar cause the midday collapse in grid demand, and does the forecast miss more on days when solar matters?
Solar and embedded wind here are NESO's own ESTIMATES (they are not metered)."""
import sys, glob, os
import numpy as np, pandas as pd
sys.stdout.reconfigure(encoding="utf-8")
RAW = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "raw")
def date(s):
    a = pd.to_datetime(s, format="%Y-%m-%d", errors="coerce")
    t = s.astype(str).str.title()
    b = pd.to_datetime(t, format="%d-%b-%Y", errors="coerce")
    c = pd.to_datetime(t, format="%d-%b-%y", errors="coerce")  # 2023 file only
    return a.fillna(b).fillna(c)
h = []
for p in sorted(glob.glob(os.path.join(RAW, "demand_20*.csv"))):
    x = pd.read_csv(p); x["Date"] = date(x["SETTLEMENT_DATE"]); print(os.path.basename(p), len(x), "bad dates", x.Date.isna().sum(), x.Date.min().date(), x.Date.max().date()); h.append(x)
assert all(x.Date.notna().all() for x in h), "unparsed dates"
h = pd.concat(h).rename(columns={"SETTLEMENT_PERIOD": "sp", "ND": "nd", "EMBEDDED_SOLAR_GENERATION": "solar", "EMBEDDED_SOLAR_CAPACITY": "cap", "EMBEDDED_WIND_GENERATION": "ewind"})[["Date", "sp", "nd", "solar", "cap", "ewind"]].drop_duplicates(["Date", "sp"])
f = pd.read_csv(os.path.join(RAW, "demand_forecast_performance.csv"), encoding="utf-8-sig").rename(columns={"Settlement_Period": "sp", "Demand_Forecast": "f", "Demand_Outturn": "y"})
f["Date"] = pd.to_datetime(f["Date"]); f = f.drop_duplicates(["Date", "sp"], keep="last")
d = f.merge(h, on=["Date", "sp"], how="inner"); d = d[d.sp <= 48]
print("joined", len(d), "of", len(f), "| outturn agrees with historic demand within 50 MW:", round(((d.y - d.nd).abs() < 50).mean() * 100, 1), "%")
d["yr"] = d.Date.dt.year; d["e"] = d.y - d.f; d["a"] = d.e.abs()
mid, night, summ = d.sp.between(23, 32), d.sp.between(1, 12), d.Date.dt.month.between(4, 9)
s = d[summ]; t = pd.DataFrame({"midday_grid": s[mid].groupby("yr").nd.mean(), "midday_solar": s[mid].groupby("yr").solar.mean(), "night_grid": s[night].groupby("yr").nd.mean(), "solar_capacity": s.groupby("yr").cap.mean()})
t["midday_if_no_solar"] = t.midday_grid + t.midday_solar
print("\nApr-Sep averages, MW\n", t.round(0).astype(int).to_string())
b, c = t.loc[2021], t.loc[2026]; print("midday fall 2021->2026:", round(b.midday_grid - c.midday_grid), "MW; solar rise:", round(c.midday_solar - b.midday_solar), "MW; share matched by solar:", round((c.midday_solar - b.midday_solar) / (b.midday_grid - c.midday_grid) * 100), "%")
day = d[mid].groupby("Date").agg(a=("a", "mean"), e=("e", "mean"), solar=("solar", "mean"), nd=("nd", "mean")); day["yr"] = day.index.year
day["surprise"] = day.solar - day.solar.shift(1)
nx = d[night].groupby("Date").nd.mean(); day["below_night"] = day.nd < nx.reindex(day.index)
print("\ndays when midday grid demand was below the same day's night\n", day.groupby("yr").below_night.agg(["sum", "count"]).to_string())
su = day[day.index.month.isin(range(4, 10))]
print("\nApr-Sep midday: correlation of forecast error (actual - forecast) with day-on-day solar change, by year\n", su.groupby("yr").apply(lambda g: round(g.e.corr(g.surprise), 2)).to_dict())
print("night error MAE Apr-Sep", s[night].groupby("yr").a.mean().round(0).to_dict()); print("midday error MAE Apr-Sep", s[mid].groupby("yr").a.mean().round(0).to_dict())

d.to_pickle(os.path.join(os.path.dirname(RAW), "joined.pkl"))
