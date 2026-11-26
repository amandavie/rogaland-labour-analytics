"""Project configuration. SSB table ids and selections were checked against the StatBank API metadata."""
MUNICIPALITIES = {"1103": "Stavanger", "1108": "Sandnes", "1124": "Sola", "1127": "Randaberg"}
START_YEAR = 2010
API_BASE = "https://data.ssb.no/api/v0/en/table"

DATASETS = {
    # Table 07459: Population by region, sex, age and year (sex and age are summed by the API).
    "population": {
        "table_id": "07459", "regions": list(MUNICIPALITIES), "agg": "sum",
        "contents": "Personer1", "fixed": {},
    },
    # Table 09817: Immigrants and Norwegian-born to immigrant parents, by region (2010-).
    "immigrants": {
        "table_id": "09817", "regions": list(MUNICIPALITIES), "agg": "sum",
        "contents": "Personer1", "fixed": {"InnvandrKat": "B-C", "Landbakgrunn": "999"},
    },
    # Table 13760: Labour force survey, national, monthly. Annual mean of the seasonally adjusted rate.
    "unemployment_rate_lfs": {
        "table_id": "13760", "regions": None, "agg": "mean",
        "contents": "ArbledProsArbstyrk", "fixed": {"Kjonn": "0", "Alder": "15-74", "Justering": "S"},
    },
}
