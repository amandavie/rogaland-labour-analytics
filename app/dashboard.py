"""Interactive dashboard: streamlit run app/dashboard.py"""
import sys, pathlib
sys.path.append(str(pathlib.Path(__file__).resolve().parents[1]))
import pandas as pd, plotly.express as px, streamlit as st
from src import analysis

st.set_page_config(page_title="Rogaland demography and labour market", layout="wide")
st.title("Rogaland: population, immigration and unemployment")
st.caption("Source: Statistics Norway (SSB) StatBank. Refresh with `python -m src.pipeline`.")

panel = pd.read_csv("data/processed/panel.csv")
w = analysis.add_metrics(analysis.wide(panel))
m = w[w.municipality != "Norway"]
munis = st.sidebar.multiselect("Municipalities", sorted(m.municipality.unique()), default=sorted(m.municipality.unique()))
lo, hi = int(m.year.min()), int(m.year.max())
years = st.sidebar.slider("Years", lo, hi, (lo, hi))
d = m[m.municipality.isin(munis) & m.year.between(*years)]
options = [c for c in ["population", "immigrants", "immigrant_share_pct", "pop_yoy_pct", "immigrants_yoy_pct"] if c in d]
metric = st.selectbox("Metric", options)
st.plotly_chart(px.line(d, x="year", y=metric, color="municipality", markers=True), use_container_width=True)

if "unemployment_rate_lfs" in w:
    u = w[(w.municipality == "Norway") & w.year.between(*years)].dropna(subset=["unemployment_rate_lfs"])
    st.subheader("Norway unemployment rate (LFS, annual mean)")
    st.plotly_chart(px.line(u, x="year", y="unemployment_rate_lfs", markers=True), use_container_width=True)

if "population" in d and munis:
    st.subheader("Growth ranking (CAGR)")
    st.dataframe(analysis.summary_table(d).round(2), use_container_width=True)
    st.subheader("Five-year forecast with 95% prediction interval")
    name = st.selectbox("Municipality", munis)
    s = d[d.municipality == name].dropna(subset=["population"])
    if len(s) > 6:
        f = analysis.linear_forecast(s.year, s.population)
        fig = px.line(s, x="year", y="population")
        fig.add_scatter(x=f.year, y=f.forecast, name="forecast")
        fig.add_scatter(x=f.year, y=f.upper, name="upper", line=dict(dash="dot"))
        fig.add_scatter(x=f.year, y=f.lower, name="lower", line=dict(dash="dot"))
        st.plotly_chart(fig, use_container_width=True)
        st.caption(f"Backtest MAPE (last 3 years held out): {analysis.backtest_mape(s.year, s.population):.2f}%")
