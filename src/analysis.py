"""Analytics: growth, shares, correlation, forecast with prediction interval, backtest."""
from __future__ import annotations
import numpy as np, pandas as pd


def wide(panel: pd.DataFrame) -> pd.DataFrame:
    return panel.pivot_table(index=["municipality", "year"], columns="measure", values="value").reset_index()


def add_metrics(w: pd.DataFrame) -> pd.DataFrame:
    w = w.sort_values(["municipality", "year"]).copy()
    g = w.groupby("municipality")
    if "population" in w:
        w["pop_yoy_pct"] = g["population"].pct_change(fill_method=None) * 100
    if "immigrants" in w:
        w["immigrants_yoy_pct"] = g["immigrants"].pct_change(fill_method=None) * 100
    if {"immigrants", "population"} <= set(w.columns):
        w["immigrant_share_pct"] = w["immigrants"] / w["population"] * 100
    return w


def cagr(series: pd.Series, years: pd.Series) -> float:
    s, e, n = series.iloc[0], series.iloc[-1], years.iloc[-1] - years.iloc[0]
    return float((e / s) ** (1 / n) - 1) * 100 if s > 0 and n > 0 else float("nan")


def summary_table(w: pd.DataFrame, col: str = "population") -> pd.DataFrame:
    rows = []
    for m, d in w.dropna(subset=[col]).groupby("municipality"):
        d = d.sort_values("year")
        rows.append({"municipality": m, "first_year": int(d.year.iloc[0]), "last_year": int(d.year.iloc[-1]),
                     "start": d[col].iloc[0], "end": d[col].iloc[-1], "cagr_pct": cagr(d[col], d.year)})
    return pd.DataFrame(rows).sort_values("cagr_pct", ascending=False).reset_index(drop=True)


def linear_forecast(years, values, horizon: int = 5, z: float = 1.96) -> pd.DataFrame:
    """OLS trend with a prediction interval (z approximates the t quantile)."""
    x, y = np.asarray(years, float), np.asarray(values, float)
    n = len(x)
    b, a = np.polyfit(x, y, 1)
    s = np.sqrt(((y - (a + b * x)) ** 2).sum() / (n - 2))
    xf = np.arange(x.max() + 1, x.max() + 1 + horizon)
    se = s * np.sqrt(1 + 1 / n + (xf - x.mean()) ** 2 / ((x - x.mean()) ** 2).sum())
    pred = a + b * xf
    return pd.DataFrame({"year": xf.astype(int), "forecast": pred, "lower": pred - z * se, "upper": pred + z * se})


def backtest_mape(years, values, holdout: int = 3) -> float:
    years, values = np.asarray(years), np.asarray(values, float)
    fc = linear_forecast(years[:-holdout], values[:-holdout], horizon=holdout)
    return float(np.mean(np.abs((values[-holdout:] - fc.forecast.values) / values[-holdout:])) * 100)


def growth_vs_unemployment(w: pd.DataFrame, municipality: str) -> dict:
    """Pearson correlation between a municipality's yearly population growth and national LFS unemployment."""
    if "unemployment_rate_lfs" not in w:
        return {}
    u = w[w.municipality == "Norway"][["year", "unemployment_rate_lfs"]].dropna()
    p = w[w.municipality == municipality][["year", "pop_yoy_pct"]].dropna()
    d = p.merge(u, on="year")
    if len(d) < 5:
        return {}
    return {"n_years": len(d), "pearson_r": float(d.pop_yoy_pct.corr(d.unemployment_rate_lfs))}
