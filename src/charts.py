"""Static charts for the README (reports/*.png)."""
from __future__ import annotations
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from . import analysis

plt.rcParams.update({"axes.grid": True, "grid.alpha": 0.3, "figure.dpi": 130})


def build(panel_path="data/processed/panel.csv", out_dir="reports"):
    w = analysis.add_metrics(analysis.wide(pd.read_csv(panel_path)))
    m = w[w.municipality != "Norway"]
    if "population" in m:
        fig, ax = plt.subplots(figsize=(9, 4.5))
        for name, d in m.dropna(subset=["population"]).groupby("municipality"):
            d = d.sort_values("year")
            ax.plot(d.year, d.population / d.population.iloc[0] * 100, marker="o", ms=3, label=name)
        ax.set_title("Population index (first year = 100)"); ax.set_xlabel("Year"); ax.legend()
        fig.savefig(f"{out_dir}/population_index.png", bbox_inches="tight"); plt.close(fig)
        s = m[m.municipality == "Stavanger"].dropna(subset=["population"])
        if len(s) > 6:
            f = analysis.linear_forecast(s.year, s.population)
            mape = analysis.backtest_mape(s.year, s.population)
            fig, ax = plt.subplots(figsize=(9, 4.5))
            ax.plot(s.year, s.population, marker="o", label="Observed")
            ax.plot(f.year, f.forecast, "--", label="Forecast")
            ax.fill_between(f.year, f.lower, f.upper, alpha=0.2, label="95% interval")
            ax.set_title(f"Stavanger population forecast (backtest MAPE {mape:.2f}%)"); ax.legend()
            fig.savefig(f"{out_dir}/stavanger_forecast.png", bbox_inches="tight"); plt.close(fig)
    if "immigrant_share_pct" in m:
        fig, ax = plt.subplots(figsize=(9, 4.5))
        for name, d in m.dropna(subset=["immigrant_share_pct"]).groupby("municipality"):
            ax.plot(d.year, d.immigrant_share_pct, marker="o", ms=3, label=name)
        ax.set_title("Immigrants and Norwegian-born to immigrant parents, % of population"); ax.legend()
        fig.savefig(f"{out_dir}/immigrant_share.png", bbox_inches="tight"); plt.close(fig)
    if "unemployment_rate_lfs" in w:
        u = w[w.municipality == "Norway"].dropna(subset=["unemployment_rate_lfs"])
        fig, ax = plt.subplots(figsize=(9, 4.5))
        ax.plot(u.year, u.unemployment_rate_lfs, marker="o", color="darkred")
        ax.set_title("Norway: unemployment rate (LFS, annual mean, %)")
        fig.savefig(f"{out_dir}/unemployment_norway.png", bbox_inches="tight"); plt.close(fig)


if __name__ == "__main__":
    build()
