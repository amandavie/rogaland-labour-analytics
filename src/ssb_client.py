"""Small client for the SSB StatBank API (PxWebApi v0, json-stat2 output)."""
from __future__ import annotations
import itertools, logging
import pandas as pd
import requests
from .config import API_BASE

log = logging.getLogger(__name__)
TIMEOUT = 90


def search_tables(query: str, lang: str = "en") -> list[dict]:
    r = requests.get(f"https://data.ssb.no/api/v0/{lang}/table/", params={"query": query}, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def get_metadata(table_id: str) -> dict:
    r = requests.get(f"{API_BASE}/{table_id}", timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def build_query(meta: dict, regions: list[str] | None, start_year: int,
                contents: str | None = None, fixed: dict | None = None) -> dict:
    """Build a PxWeb query.
    - time: all periods whose year >= start_year
    - Region: the requested codes (if the table has a region variable)
    - ContentsCode: the requested measure (or the first one)
    - fixed: explicit single-value selections (e.g. total categories)
    - other variables: dropped when eliminable (the API then returns the total), else first value
    """
    fixed = fixed or {}
    query = []
    for var in meta["variables"]:
        code, values = var["code"], var["values"]
        if code in fixed:
            if fixed[code] not in values:
                raise ValueError(f"{fixed[code]!r} not in {code}")
            sel = [fixed[code]]
        elif var.get("time"):
            sel = [v for v in values if v[:4].isdigit() and int(v[:4]) >= start_year]
        elif code == "Region" and regions:
            sel = [v for v in regions if v in values]
            if not sel:
                raise ValueError(f"None of {regions} found in Region")
        elif code == "ContentsCode":
            sel = [contents] if contents else values[:1]
            if sel[0] not in values:
                raise ValueError(f"{sel[0]!r} not in ContentsCode {values}")
        elif var.get("elimination"):
            continue
        else:
            sel = values[:1]
        query.append({"code": code, "selection": {"filter": "item", "values": sel}})
    return {"query": query, "response": {"format": "json-stat2"}}


def jsonstat_to_df(js: dict) -> pd.DataFrame:
    """json-stat2 -> tidy DataFrame with one row per cell (codes and labels)."""
    ids = js["id"]
    labels = []
    for dim in ids:
        cat = js["dimension"][dim]["category"]
        index = cat["index"]
        order = sorted(index, key=index.get) if isinstance(index, dict) else list(index)
        names = cat.get("label", {})
        labels.append([(c, names.get(c, c)) for c in order])
    rows = []
    for combo, value in zip(itertools.product(*labels), js["value"]):
        row = {}
        for dim, (code, label) in zip(ids, combo):
            row[dim] = code
            row[f"{dim}_label"] = label
        row["value"] = value
        rows.append(row)
    return pd.DataFrame(rows)


def fetch_table(table_id: str, regions, start_year: int, contents=None, fixed=None) -> pd.DataFrame:
    meta = get_metadata(table_id)
    body = build_query(meta, regions, start_year, contents, fixed)
    r = requests.post(f"{API_BASE}/{table_id}", json=body, timeout=TIMEOUT)
    r.raise_for_status()
    df = jsonstat_to_df(r.json())
    df["table_id"] = table_id
    return df
