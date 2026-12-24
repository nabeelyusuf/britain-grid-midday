"""Put the numbers into the page and refuse to build if the written copy disagrees with the data."""
import os, sys, json, datetime as dt
sys.stdout.reconfigure(encoding="utf-8")
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = json.load(open(os.path.join(R, "data", "page_data.json")))
D["stress"] = json.load(open(os.path.join(R, "data", "stress.json"))); D["model"] = json.load(open(os.path.join(R, "data", "model.json"))); X, Q = D["stress"], D["model"]
h = open(os.path.join(R, "site", "template.html"), encoding="utf-8").read(); g = lambda k, y: D[k][str(y)]
fall = g("avg", 2021)[0] - g("avg", 2026)[0]; rise = g("solar", 2026) - g("solar", 2021)
facts = {
 "88 of 183 days": g("below", 2026) == [88, 183], "2021 it happened on 5": g("below", 2021)[0] == 5, "49 were weekdays": 88 - D["below_weekend_2026"] == 49,
 "fell by 6,420 MW": round(fall, -1) == 6420, "matches 76% of": round(rise / fall * 100) == 76,
 "grew by 42%": round((g("mae", 2026)[0] / g("mae", 2021)[0] - 1) * 100) == 42, "between 0.91 and 0.98": sorted(-g("slope", y)[0] for y in range(2021, 2025))[::3] == [.91, .98],
 "it took off 0.59": g("slope", 2026)[0] == -.59, "by about 21% in 2025": round((1 - g("fix", 2025)[1] / g("fix", 2025)[0]) * 100) == 21, "helped from July to September and made April and May worse": all(D["fix_2026_months"][m][1] < D["fix_2026_months"][m][0] for m in "789") and all(D["fix_2026_months"][m][1] > D["fix_2026_months"][m][0] for m in "45"),
 "the figure is 0.66": D["slope_2026_without_outlier"] == -.66, "without 11 June": D["outlier_2026"] == "2026-06-11",
 "Saturday 25 April 2026": D["lowest"]["date"] == "2026-04-25" and dt.date(2026, 4, 25).strftime("%A") == "Saturday", "6,860 MW below": D["lowest"]["gap"] == -6860, "100,371 half hours": D["meta"]["halfhours"] == 100371}
missing = 1 - sum(len(v) for v in D["scatter"].values()) / (183 * 6); facts["About 1% of summer days"] = 0.005 <= missing < 0.015
facts.update({"about 6 days": X["no_growth"]["2026"] == 6, "against 1 in 2021": X["weekday"]["2021"] == 1, "across 20 ways": X["defs"] == 20, "3 to 6 days": X["range"]["2021"] == [3, 6], "78 to 102": X["range"]["2026"] == [78, 102],
 "fallen by 4,100 MW and solar has risen by 4,392 MW": X["since2022"] == [-4100, 4392], "beats the official forecast by 4.5%": Q["gain"] == 4.5, "2.8% to 6.2%": Q["ci"] == [2.8, 6.2], "at 7.7%": Q["midday"] == 7.7, "60% of days": Q["days_won"] == 60, "19 of 24 months": Q["months"] == [19, 24], "missed by 55% more": round(-Q["own"]) == 55, "whole gain disappears": Q["nosun"] <= 0,
 "715 megawatts, corrected by the model 683": round(Q["mae"]["official"]) == 715 and round(Q["mae"][Q["pick"]]) == 683, "cloud 717": round(Q["mae"]["correct_no_sun"]) == 717})
bad = [k for k, ok in facts.items() if not ok or k not in h]; assert not bad, bad
out = os.path.join(sys.argv[1], "grid"); os.makedirs(out, exist_ok=True)
open(os.path.join(out, "index.html"), "w", encoding="utf-8", newline="\n").write(h.replace("/*DATA*/", json.dumps(D, separators=(",", ":"))))
print("facts checked", len(facts), "| solar days missing", f"{missing:.1%}", "| wrote", out, os.path.getsize(os.path.join(out, "index.html")) // 1024, "KB")
