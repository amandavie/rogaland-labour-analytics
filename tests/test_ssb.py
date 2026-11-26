import pandas as pd
import pytest
from src import ssb_client, pipeline, config

META_POP = {"variables": [
    {"code": "Region", "text": "region", "values": ["1103", "1108", "9999"], "elimination": True},
    {"code": "Kjonn", "text": "sex", "values": ["2", "1"], "elimination": True},
    {"code": "Alder", "text": "age", "values": ["000", "001"], "elimination": True},
    {"code": "ContentsCode", "text": "contents", "values": ["Personer1"]},
    {"code": "Tid", "text": "year", "values": ["2005", "2010", "2011"], "time": True}]}

META_IMM = {"variables": [
    {"code": "Region", "text": "region", "values": ["1103"], "elimination": True},
    {"code": "InnvandrKat", "text": "cat", "values": ["B-C", "B", "C"], "elimination": True},
    {"code": "Landbakgrunn", "text": "country", "values": ["999", "VES"]},
    {"code": "ContentsCode", "text": "contents", "values": ["Personer1", "AndelBefolkning"]},
    {"code": "Tid", "text": "year", "values": ["2010", "2011"], "time": True}]}

META_LFS = {"variables": [
    {"code": "Kjonn", "text": "sex", "values": ["0", "2", "1"], "elimination": True},
    {"code": "Alder", "text": "age", "values": ["15-74", "15-24"], "elimination": True},
    {"code": "Justering", "text": "adj", "values": ["T", "S"]},
    {"code": "ContentsCode", "text": "contents", "values": ["Arbeidsstyrken", "ArbledProsArbstyrk"]},
    {"code": "Tid", "text": "month", "values": ["2009M12", "2010M01", "2010M02"], "time": True}]}

def sel(q, code):
    return next(x["selection"]["values"] for x in q["query"] if x["code"] == code)

def test_query_population_keeps_region_drops_sex_age():
    q = ssb_client.build_query(META_POP, ["1103"], 2010)
    assert [x["code"] for x in q["query"]] == ["Region", "ContentsCode", "Tid"]
    assert sel(q, "Region") == ["1103"] and sel(q, "Tid") == ["2010", "2011"]

def test_query_immigrants_uses_fixed_totals():
    q = ssb_client.build_query(META_IMM, ["1103"], 2010, "Personer1", {"InnvandrKat": "B-C", "Landbakgrunn": "999"})
    assert sel(q, "InnvandrKat") == ["B-C"] and sel(q, "Landbakgrunn") == ["999"] and sel(q, "ContentsCode") == ["Personer1"]

def test_query_lfs_national_rate():
    q = ssb_client.build_query(META_LFS, None, 2010, "ArbledProsArbstyrk", {"Kjonn": "0", "Alder": "15-74", "Justering": "S"})
    assert sel(q, "ContentsCode") == ["ArbledProsArbstyrk"] and sel(q, "Tid") == ["2010M01", "2010M02"]
    assert "Region" not in [x["code"] for x in q["query"]]

def test_fixed_value_must_exist():
    with pytest.raises(ValueError):
        ssb_client.build_query(META_LFS, None, 2010, None, {"Justering": "XX"})

def js(dims):
    ids = list(dims)
    cats = {k: {"category": {"index": {c: i for i, c in enumerate(v)}, "label": {c: c for c in v}}} for k, v in dims.items()}
    n = 1
    for v in dims.values(): n *= len(v)
    return {"id": ids, "size": [len(v) for v in dims.values()], "dimension": cats, "value": list(range(1, n + 1))}

def test_jsonstat_parser_order():
    df = ssb_client.jsonstat_to_df(js({"Region": ["1103", "1108"], "Tid": ["2020", "2021"]}))
    assert len(df) == 4 and df[(df.Region == "1108") & (df.Tid == "2021")].value.iloc[0] == 4

def test_tidy_regional_and_national_mean():
    df = ssb_client.jsonstat_to_df(js({"Region": ["1103", "1108"], "ContentsCode": ["Personer1"], "Tid": ["2020", "2021"]}))
    t = pipeline.tidy(df, "population", ["1103", "1108"], "sum")
    assert set(t.municipality) == {"Stavanger", "Sandnes"} and len(t) == 4
    nat = ssb_client.jsonstat_to_df(js({"ContentsCode": ["x"], "Tid": ["2020M01", "2020M02", "2021M01"]}))
    nat["value"] = [4.0, 6.0, 5.0]
    t = pipeline.tidy(nat, "unemployment_rate_lfs", None, "mean")
    assert t[t.year == 2020].value.iloc[0] == 5.0 and set(t.municipality) == {"Norway"}

def test_config_tables_exist():
    assert {"population", "immigrants", "unemployment_rate_lfs"} <= set(config.DATASETS)
