"""Pick on 2024, judge on 2025-26. Same half hours for every method. Uncertainty: 4-week block bootstrap over days."""
import os, sys, numpy as np, pandas as pd
sys.stdout.reconfigure(encoding="utf-8"); pd.set_option("display.width", 200)
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data"); d = pd.read_pickle(os.path.join(D, "features.pkl")); N = ["own", "correct", "correct_small", "correct_no_sun"]
for n in N: d = d.merge(pd.read_pickle(os.path.join(D, f"pred_{n}.pkl")).rename(columns={"p": n}), on=["Date", "sp"], how="left")
d["official"] = d.f; d["last_week"] = d.y_lag7; d["lag_fix"] = d.f + .4 * d.e_m7.fillna(0); d["blend"] = (d.own + d.correct + d.correct_small) / 3
M = ["official", "last_week", "lag_fix", *N, "blend"]; d = d[d.Date >= "2024-01-01"]; n0 = len(d); d = d.dropna(subset=M); print("scored", len(d), "of", n0)
A = pd.DataFrame({m: (d.y - d[m]).abs() for m in M}); yr = d.Date.dt.year; print("\nMAE, MW\n", A.groupby(yr).mean().round(0).to_string()); print("\nRMSE\n", (A ** 2).groupby(yr).mean().pow(.5).round(0).to_string())
pick = A[yr == 2024][[*N, "blend"]].mean().idxmin(); print("\npicked on 2024:", pick)
def boot(a, b, days, L=28, n=4000):
    g = (a - b).groupby(days).mean(); base = a.groupby(days).mean(); k = len(g); r = np.random.default_rng(1); s = r.integers(0, k - L + 1, (n, k // L + 1)); ix = (s[..., None] + np.arange(L)).reshape(n, -1)[:, :k]
    q = g.values[ix].mean(1) / base.values[ix].mean(1) * 100; return 100 * g.mean() / base.mean(), np.percentile(q, [2.5, 97.5]).round(1), (g > 0).mean() * 100
for m in [pick, "own", "correct_no_sun"]:
    for lab, k in {"2025": yr == 2025, "2026": yr == 2026, "2025-26": yr >= 2025}.items():
        i, c, w = boot(A.official[k], A[m][k], d.Date[k]); print(f"{m:15} {lab:8} improvement {i:5.1f}%  95% range {c.tolist()}  days won {w:.0f}%")
k = yr >= 2025; part = pd.cut(d.sp, [0, 12, 22, 32, 42, 48], labels=["00-06", "06-11", "11-16", "16-21", "21-24"]); sea = np.where(d.Date.dt.month.between(4, 9), "Apr-Sep", "Oct-Mar")
print("\nwhere it helps, 2025-26 MAE\n", A[k].groupby([sea[k], part[k]], observed=True)[["official", pick, "correct_no_sun"]].mean().round(0).assign(gain_pct=lambda x: (100 * (1 - x[pick] / x.official)).round(1)).to_string())
imp = 100 * (1 - A[pick].groupby(d.Date.dt.to_period("M")).mean() / A.official.groupby(d.Date.dt.to_period("M")).mean()); print("\nmonthly improvement %", {str(a): round(b, 1) for a, b in imp.items()}); print("months won in test:", (imp[imp.index >= "2025-01"] > 0).sum(), "of", (imp.index >= "2025-01").sum())
dd = pd.DataFrame({"o": A.official[k], "m": A[pick][k]}).groupby(d.Date[k]).mean(); print("\nworst 5% of days: official", round(dd.o.quantile(.95)), "model", round(dd.m.quantile(.95)))

import json
i, c, w = boot(A.official[k], A[pick][k], d.Date[k]); mid = k & d.sp.between(23, 32) & d.Date.dt.month.between(4, 9)
json.dump({"pick": pick, "mae": {m: round(float(A[m][k].mean()), 1) for m in M}, "gain": round(i, 1), "ci": c.tolist(), "days_won": round(w), "nosun": round(boot(A.official[k], A.correct_no_sun[k], d.Date[k])[0], 1), "own": round(boot(A.official[k], A.own[k], d.Date[k])[0], 1), "midday": round(100 * (1 - A[pick][mid].mean() / A.official[mid].mean()), 1),
 "months": [int((imp[imp.index >= "2025-01"] > 0).sum()), int((imp.index >= "2025-01").sum())], "scored_days": int(d.Date[k].nunique())}, open(os.path.join(D, "model.json"), "w"))
