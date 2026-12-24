"""Walk-forward test. usage: 09_model.py CONFIG. Each month is predicted by a model trained only on days that ended
at least 2 days before that month began. Settings compared on 2024 only; 2025-26 is the test."""
import os, sys, time, numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor as G
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data"); d = pd.read_pickle(os.path.join(D, "features.pkl")); t0 = time.time()
CAL = ["sp", "dow", "hol", "hol_near", "xmas", "doy_s", "doy_c", "trend"]; SUN = ["solar_f", "solar_cap", "wind_f"]; WX = ["temperature_2m", "shortwave_radiation", "wind_speed_10m", "cloud_cover", "temp24"]
ERR = ["f", "e_lag2", "e_lag7", "e_m7", "e_m28", "e_early", "e_day2", "f_early_gap"]; DEM = ["y_lag2", "y_lag7", "y_m7", "y_m28", "y_early", "y_day2"]
C = {"own": ("y", CAL + SUN + WX + DEM, {}), "correct": ("e", CAL + SUN + WX + ERR, {}), "correct_small": ("e", CAL + SUN + WX + ERR, dict(max_leaf_nodes=8, min_samples_leaf=600)), "correct_no_sun": ("e", CAL + ["temperature_2m", "temp24"] + ERR, {})}
tgt, X, kw = C[sys.argv[1]]; out = []
for m in pd.period_range("2024-01", "2026-12", freq="M"):
    s = m.start_time; tr = d[(d.Date < s - pd.Timedelta(days=2)) & d[tgt].notna() & d.y_m28.notna()]; te = d[(d.Date >= s) & (d.Date <= m.end_time)]
    base = tr.y_m7 if tgt == "y" else 0  # own model learns the change from last week's average, so it can follow the trend
    g = G(**{**dict(loss="absolute_error", learning_rate=.06, max_iter=220, max_leaf_nodes=20, min_samples_leaf=250, l2_regularization=5, early_stopping=False, random_state=0), **kw}).fit(tr[X], tr[tgt] - base, sample_weight=.5 ** ((s - tr.Date).dt.days / 540))
    out.append(te[["Date", "sp"]].assign(p=g.predict(te[X]) + (te.y_m7 if tgt == "y" else te.f)))
pd.concat(out).to_pickle(os.path.join(D, f"pred_{sys.argv[1]}.pkl")); print(sys.argv[1], f"{time.time()-t0:.0f}s", flush=True)
