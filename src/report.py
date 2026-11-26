"""Writes reports/findings.md from the processed data so every number is traceable."""
from __future__ import annotations
import pandas as pd
from . import analysis


def build(panel_path="data/processed/panel.csv", out="reports/findings.md") -> str:
    panel = pd.read_csv(panel_path)
    w = analysis.add_metrics(analysis.wide(panel))
    m = w[w.municipality != "Norway"]
    L = ["# Findings (auto-generated from SSB StatBank data)", ""]
    for col, title in [("population", "Population growth"), ("immigrants", "Immigrants and Norwegian-born to immigrant parents")]:
        if col in m:
            t = analysis.summary_table(m, col)
            L += [f"## {title}", "", t.round(2).to_markdown(index=False), ""]
            top = t.iloc[0]
            L += [f"- Fastest CAGR: **{top.municipality}** at {top.cagr_pct:.2f}% per year ({top.first_year}-{top.last_year}).", ""]
    if "immigrant_share_pct" in m:
        last = m.dropna(subset=["immigrant_share_pct"]).sort_values("year").groupby("municipality").tail(1)
        L += ["## Immigrant share of population (latest year)", "", last[["municipality", "year", "immigrant_share_pct"]].round(1).to_markdown(index=False), ""]
    if "population" in m:
        L += ["## Five-year population forecast (OLS trend, 95% prediction interval)", ""]
        for name, d in m.dropna(subset=["population"]).groupby("municipality"):
            f = analysis.linear_forecast(d.year, d.population, 5); mape = analysis.backtest_mape(d.year, d.population)
            last = f.iloc[-1]
            L.append(f"- {name}: {last.forecast:,.0f} in {int(last.year)} ({last.lower:,.0f} to {last.upper:,.0f}); backtest MAPE {mape:.2f}%.")
        L.append("")
        L += ["## Growth versus national unemployment", ""]
        for name in sorted(m.municipality.unique()):
            c = analysis.growth_vs_unemployment(w, name)
            if c:
                L.append(f"- {name}: Pearson r = {c['pearson_r']:.2f} over {c['n_years']} years (correlation, not causation).")
    text = "\n".join(L) + "\n"
    open(out, "w", encoding="utf-8").write(text)
    return text


if __name__ == "__main__":
    build()
