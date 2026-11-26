import numpy as np, pandas as pd
from src import analysis

def test_cagr():
    assert round(analysis.cagr(pd.Series([100, 121]), pd.Series([2000, 2002])), 2) == 10.0

def test_forecast_interval_and_values():
    y = np.arange(2010, 2020); v = 1000 + 50 * (y - 2010) + np.array([3, -2, 1, -4, 2, 0, -1, 4, -3, 1])
    f = analysis.linear_forecast(y, v, 3)
    assert list(f.year) == [2020, 2021, 2022]
    assert (f.lower < f.forecast).all() and (f.forecast < f.upper).all()
    assert abs(f.forecast.iloc[0] - 1500) < 15

def test_backtest_perfect_trend():
    y = np.arange(2010, 2020); v = 1000 + 50 * (y - 2010)
    assert analysis.backtest_mape(y, v) < 1e-6

def test_metrics_and_summary():
    rows = []
    for m, base in [("A", 1000), ("B", 2000)]:
        for y in range(2010, 2020):
            rows.append((m, y, "population", base * 1.02 ** (y - 2010)))
            rows.append((m, y, "immigrants", base * 0.1))
    p = pd.DataFrame(rows, columns=["municipality", "year", "measure", "value"])
    w = analysis.add_metrics(analysis.wide(p))
    assert abs(w[w.municipality == "A"].immigrant_share_pct.iloc[0] - 10) < 1e-9
    s = analysis.summary_table(w)
    assert abs(s.cagr_pct.iloc[0] - 2.0) < 1e-6
