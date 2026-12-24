# Midday is the new midnight on Britain's grid

![The project page](page.png)

See the [full write-up](https://nabeelyusufanalytics.shop/grid/).

## The problem

Britain's electricity grid used to be quietest overnight. As more homes and businesses generate solar power, they take less from the grid in the middle of the day. Planners need to know how far that has gone, and whether the official forecast keeps up.

## Summary

**On 88 of the 183 days from April to September 2026, grid demand was lower at midday (11:00 to 16:00) than overnight (00:00 to 06:00). In 2021 it was 5 days.**

## Three key findings

1. **Midday was quieter than overnight on 88 of 183 days in 2026**, against 5 in 2021.
2. **Solar matches about 76% of the midday fall.** Most of the rest dates from 2021 to 2022.
3. **Correcting the official forecast cut its average miss by 4.5%** on unseen 2025 and 2026 data (95% range 2.8% to 6.2%). Without sun, wind and cloud inputs, the gain is zero.

## Recommendation to management

Improve the official forecast with weather data instead of replacing it. A forecast built from scratch was 55% worse than the official one. Run the correction alongside the live forecast before relying on it, because it has only been tested on past data.

## Method

1. Join the official demand forecasts, actual demand, solar forecasts and weather.
2. Compare midday and overnight demand for each day from April to September.
3. Train a model on earlier data to predict the official forecast's error, then score it on later data it had not seen.

## Limits

- Demand is metered. Small-scale solar is an estimate, and Sheffield Solar's series appears to share its source.
- Solar matches about 76% of the midday fall. Most of the rest dates from 2021 to 2022. The weaker link between solar and demand errors in 2026 is unexplained.
- The model has not been run live.
- Nothing here covers prices.

## Run it yourself

Python 3.12. Install the packages with `pip install -r requirements.txt`. Raw data is not included; it is public.

1. Save NESO's *Day Ahead Half Hourly Demand Forecast Performance* as `data/raw/demand_forecast_performance.csv` and *Historic Demand Data* 2021 to 2026 as `data/raw/demand_YYYY.csv`.
2. `analysis/00_fetch_solar_forecasts.py YEAR RESOURCE_ID` for 2021 to 2025, then `00b_fetch_solar_2026_sql.py`.
3. Run `01` to `04` in order, then `05_build_page.py OUTPUT_FOLDER`. The build stops if a number in the copy disagrees with the data.

4. For the model: `08_features.py`, `09_model.py CONFIG` for each of the four configs, `10_score.py`, then `11_audit.py`. Stress tests are `06` and `07`. Run these before `05`.

## Tools

Python (pandas, numpy, scikit-learn). I used an AI assistant to help write the code; I chose the question, set the rules and checked the results.

## Data licence

Supported by National Energy SO Open Data. Weather: Open-Meteo (CC BY 4.0). Cross-check: Sheffield Solar PV_Live.
