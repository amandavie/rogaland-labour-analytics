"""ETL: SSB API -> data/raw (CSV) -> data/processed/panel.csv -> DuckDB."""
from __future__ import annotations
import argparse, logging, os
import duckdb, pandas as pd
from . import config, ssb_client

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
log = logging.getLogger("pipeline")
RAW, PROC = "data/raw", "data/processed"


def find_columns(df: pd.DataFrame, regions) -> tuple[str | None, str]:
    """Find region/time columns by content, not by name."""
    base = [c for c in df.columns if not c.endswith("_label") and c not in ("value", "table_id")]
    region = None
    if regions:
        region = next((c for c in base if df[c].astype(str).isin(regions).any()), None)
        if region is None:
            raise ValueError(f"No column contains region codes {regions}. Columns: {list(df.columns)}")
    time = next((c for c in base if c != region and df[c].astype(str).str[:4].str.fullmatch(r"(19|20)\d\d").all()), None)
    if time is None:
        raise ValueError(f"No time column found. Columns: {list(df.columns)}")
    return region, time


def tidy(df: pd.DataFrame, measure: str, regions, agg: str = "sum") -> pd.DataFrame:
    region, time = find_columns(df, regions)
    if region:
        code = df[region].astype(str)
        name = code.map(config.MUNICIPALITIES).fillna(df[f"{region}_label"])
    else:
        code = pd.Series("0", index=df.index)
        name = pd.Series("Norway", index=df.index)
    out = pd.DataFrame({
        "municipality_code": code, "municipality": name,
        "year": pd.to_numeric(df[time].astype(str).str[:4], errors="coerce"),
        "measure": measure, "value": pd.to_numeric(df["value"], errors="coerce"),
    }).dropna(subset=["year", "value"])
    keys = ["municipality_code", "municipality", "year", "measure"]
    return out.groupby(keys, as_index=False)["value"].agg(agg)


def run() -> pd.DataFrame:
    os.makedirs(RAW, exist_ok=True); os.makedirs(PROC, exist_ok=True)
    frames = []
    for name, cfg in config.DATASETS.items():
        try:
            raw = ssb_client.fetch_table(cfg["table_id"], cfg["regions"], config.START_YEAR, cfg["contents"], cfg["fixed"])
            raw.to_csv(f"{RAW}/{name}_{cfg['table_id']}.csv", index=False)
            frames.append(tidy(raw, name, cfg["regions"], cfg["agg"]))
            log.info("%s: %d rows from table %s", name, len(raw), cfg["table_id"])
        except Exception as exc:
            log.error("Skipping %s: %s", name, exc)
    if not frames:
        raise SystemExit("No dataset could be downloaded.")
    panel = pd.concat(frames, ignore_index=True)
    panel.to_csv(f"{PROC}/panel.csv", index=False)
    con = duckdb.connect(f"{PROC}/labour.duckdb")
    con.execute("CREATE OR REPLACE TABLE panel AS SELECT * FROM read_csv_auto(?)", [f"{PROC}/panel.csv"])
    con.close()
    log.info("Done: %d rows, measures: %s", len(panel), sorted(panel.measure.unique()))
    return panel


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--discover", help="search SSB tables by keyword")
    a = ap.parse_args()
    if a.discover:
        for h in ssb_client.search_tables(a.discover)[:15]:
            print(h["id"], "|", h["text"])
    else:
        run()
