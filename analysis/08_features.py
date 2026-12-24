"""Features for a day-ahead demand forecast. Everything must be known by ~09:45 on D-1, when NESO publishes.
 - weather: archived forecasts issued at least 48 h before each hour (Open-Meteo previous_day2), so never later than D-1 00:00
 - NESO solar/wind forecasts issued 08:00-08:59 on D-1
 - demand outturn: full days up to D-2, plus 00:00-08:00 of D-1"""
import os, sys, json, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd, holidays
sys.stdout.reconfigure(encoding="utf-8")
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data"); W = os.path.join(D, "raw", "weather_lead2.csv")
CITY = {"London": (51.5, -.12, .34), "Birmingham": (52.48, -1.9, .2), "Manchester": (53.48, -2.24, .2), "Bristol": (51.45, -2.59, .1), "Glasgow": (55.86, -4.25, .1), "Norwich": (52.63, 1.3, .06)}
V = ["temperature_2m", "shortwave_radiation", "wind_speed_10m", "cloud_cover"]
def wx(c):
    u = "https://previous-runs-api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode({"latitude": CITY[c][0], "longitude": CITY[c][1], "start_date": "2024-01-01", "end_date": "2026-12-22", "hourly": ",".join(v + "_previous_day2" for v in V), "timezone": "GMT"})
    x = pd.DataFrame(json.load(urllib.request.urlopen(u, timeout=80))["hourly"]); x["city"] = c; return x
if not os.path.exists(W):
    with ThreadPoolExecutor(3) as ex: pd.concat(ex.map(wx, CITY)).to_csv(W, index=False)
w = pd.read_csv(W); w["t"] = pd.to_datetime(w.time, utc=True); print("weather rows", len(w), "missing %", (w.isna().mean() * 100).round(1).to_dict())
w["wt"] = w.city.map(lambda c: CITY[c][2]); cols = {v + "_previous_day2": v for v in V}
z = pd.DataFrame({n: w.pivot(index="t", columns="city", values=c).mul(pd.Series({k: v[2] for k, v in CITY.items()})).sum(axis=1, min_count=6) for c, n in cols.items()})
z = z.resample("30min").interpolate(limit=1); z["temp24"] = z.temperature_2m.rolling(48, min_periods=40).mean()
f = pd.read_csv(os.path.join(D, "raw", "demand_forecast_performance.csv"), encoding="utf-8-sig").rename(columns={"Settlement_Period": "sp", "Demand_Forecast": "f", "Demand_Outturn": "y"})
f["Date"] = pd.to_datetime(f.Date); f = f.drop_duplicates(["Date", "sp"], keep="last"); f = f[f.sp <= 48][["Date", "sp", "f", "y"]]; f["e"] = f.y - f.f
pub = 0
p = pd.concat([pd.read_csv(os.path.join(D, "raw", f"solar_dayahead_{y}.csv")) for y in range(2021, 2027)]); p["Date"] = pd.to_datetime(p.Date); p = p.sort_values("issued").drop_duplicates(["Date", "sp"], keep="last")
d = f.merge(p[["Date", "sp", "solar_f", "solar_cap", "wind_f"]], on=["Date", "sp"], how="left")
loc = (d.Date + pd.to_timedelta((d.sp - 1) * 30, unit="min")).dt.tz_localize("Europe/London", ambiguous="NaT", nonexistent="NaT"); d["t"] = loc.dt.tz_convert("UTC")
d = d.merge(z, left_on="t", right_index=True, how="left")
for v in ("e", "y"):
    P = f.pivot(index="Date", columns="sp", values=v); P = P.reindex(pd.date_range(P.index.min(), P.index.max()))
    for n, x in {"lag2": P.shift(2), "lag7": P.shift(7), "m7": P.shift(2).rolling(7, min_periods=4).mean(), "m28": P.shift(2).rolling(28, min_periods=14).mean()}.items():
        d = d.merge(x.stack().rename(f"{v}_{n}").rename_axis(["Date", "sp"]).reset_index(), on=["Date", "sp"], how="left")
    d[f"{v}_early"] = d.Date.map(P.loc[:, 1:16].mean(axis=1).shift(1)); d[f"{v}_day2"] = d.Date.map(P.mean(axis=1).shift(2))
F = d.pivot(index="Date", columns="sp", values="f"); d["f_early_gap"] = d.Date.map(F.loc[:, 1:16].mean(axis=1)) - d.Date.map(F.loc[:, 1:16].mean(axis=1).shift(1))
H = holidays.UnitedKingdom(subdiv="ENG", years=range(2021, 2028)); d["hol"] = d.Date.dt.date.isin(H).astype(int); d["hol_near"] = (d.Date + pd.Timedelta(days=1)).dt.date.isin(H).astype(int) + (d.Date - pd.Timedelta(days=1)).dt.date.isin(H).astype(int)
md = d.Date.dt.month * 100 + d.Date.dt.day; d["xmas"] = ((md >= 1221) | (md <= 103)).astype(int)
d["dow"] = d.Date.dt.day_of_week; d["doy_s"] = np.sin(2 * np.pi * d.Date.dt.day_of_year / 365.25); d["doy_c"] = np.cos(2 * np.pi * d.Date.dt.day_of_year / 365.25); d["trend"] = (d.Date - pd.Timestamp("2021-04-01")).dt.days
d.to_pickle(os.path.join(D, "features.pkl")); print("rows", len(d), "| weather coverage by year", d.groupby(d.Date.dt.year).temperature_2m.apply(lambda s: round(s.notna().mean() * 100)).to_dict())
