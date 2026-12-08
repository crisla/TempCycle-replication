"""
Build the three German business-cycle files that 034_decomp_prep.do merges in
(they must be uploaded to the FDZ as $orig/071_*.dta):

    data/aggregate/germany_aggs_to_upload/071_unemp.dta
    data/aggregate/germany_aggs_to_upload/071_gdp_growth.dta
    data/aggregate/germany_aggs_to_upload/071_tightness.dta

NOT part of the pipeline: run_all.py does not call this script. Run it by hand
from the repository root:

    .venv/bin/python code/python/extra/build_germany_aggs.py

Output layout (variable names, order, Stata types, file format 118) matches
the earlier hand-made files, kept for comparison in
data/aggregate/germany_aggs_to_upload/old/.

Sources
-------
Unemployment (071_unemp.dta)
    World Bank (2026). Unemployment, total (% of total labor force) (national
    estimate) [SL.UEM.TOTL.NE.ZS], Germany. World Development Indicators,
    last updated 11 November 2026.
    https://data.worldbank.org/indicator/SL.UEM.TOTL.NE.ZS?end=2024&locations=DE&start=1990
    Local file: data/aggregate/API_SL.UEM.TOTL.NE.ZS_DS2_en_csv_v2_78532.csv

Real GDP growth (071_gdp_growth.dta)
    International Monetary Fund (2026). Real GDP growth (annual percent
    change), Germany. World Economic Outlook, IMF DataMapper.
    https://www.imf.org/external/datamapper
    Local file: data/aggregate/imf-dm-export-20261118.xls (exported 18 Nov 2026)

    The earlier file also had a real_GDP column (billions of USD). It is not
    rebuilt: the IMF level series available
        International Monetary Fund (2026). GDP, current prices (billions of
        U.S. dollars) [NGDPD], Germany. World Economic Outlook, IMF DataMapper.
        https://www.imf.org/external/datamapper/NGDPD@WEO/DEU/EU
        Local file: data/aggregate/imf-dm-export-20261125.xls
    is nominal, not real, and the German code never uses the level.

Labour-market tightness (071_tightness.dta)
    Institut fuer Arbeitsmarkt- und Berufsforschung (2023). IAB-Kurzbericht
    12/2023, Figure A1 "Arbeitsmarktanspannung und Fachkraeftemangel im
    Zeitverlauf": ratio of vacancies to jobseekers in Germany, June of each
    year, 2010-2022 (underlying sources: BA-Statistik and IAB-Stellenerhebung;
    figure follows Bossler/Popp 2023, Figure C2).
    https://doku.iab.de/kurzber/2023/kb2023-12.pdf
    Local copy of the figure: data/aggregate/kb2023-12_A1.pdf
    The values are the data labels printed in that figure, typed in below.

Change variables (growth_unemp, growth_tight) are proportional changes on the
previous year, x_t / x_{t-1} - 1, as in the earlier files; the first year of
each file is missing.
"""

import os
import sys

import pandas as pd
import xlrd

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
AGG = os.path.join(ROOT, "data", "aggregate")
OUT = os.path.join(AGG, "germany_aggs_to_upload")
OLD = os.path.join(OUT, "old")

WB_CSV = os.path.join(AGG, "API_SL.UEM.TOTL.NE.ZS_DS2_en_csv_v2_78532.csv")
IMF_GROWTH_XLS = os.path.join(AGG, "imf-dm-export-20261118.xls")

FIRST_YEAR, LAST_YEAR = 1991, 2023  # same coverage as the earlier files

# IAB-Kurzbericht 12/2023, Figure A1 (data labels), June of each year
IAB_TIGHTNESS = {
    2010: 0.17, 2011: 0.22, 2012: 0.24, 2013: 0.22, 2014: 0.25, 2015: 0.27,
    2016: 0.29, 2017: 0.35, 2018: 0.42, 2019: 0.47, 2020: 0.33, 2021: 0.40,
    2022: 0.56,
}


def pct_change(s):
    return (s / s.shift(1) - 1).astype("float32")


def build_unemp():
    wb = pd.read_csv(WB_CSV, skiprows=4)
    row = wb.loc[wb["Country Code"] == "DEU"].iloc[0]
    years = [str(y) for y in range(FIRST_YEAR, LAST_YEAR + 1)]
    df = pd.DataFrame({
        "unemp_rate": row[years].astype("float32").values,
        "year": [int(y) for y in years],
    })
    df["year"] = df["year"].astype("int16")
    df["growth_unemp"] = pct_change(df["unemp_rate"])
    labels = {
        "unemp_rate": "Unemployment rate, % of labour force (national estimate)",
        "year": "Year",
        "growth_unemp": "Proportional change in unemp_rate on previous year",
    }
    title = "Yearly unemployment rate, DE. Source: World Bank WDI SL.UEM.TOTL.NE.ZS, 2026"
    return df, labels, title


def read_imf(path):
    # IMF DataMapper exports are flagged as corrupt by xlrd but read fine.
    wb = xlrd.open_workbook(path, ignore_workbook_corruption=True, logfile=open(os.devnull, "w"))
    raw = pd.read_excel(wb, header=None, engine="xlrd")
    header = raw.iloc[0]
    de = raw.loc[raw[0] == "Germany"].iloc[0]
    out = {}
    for col in raw.columns[1:]:
        try:
            year = int(float(header[col]))
        except (TypeError, ValueError):
            continue
        out[year] = float(de[col])
    return pd.Series(out)


def build_gdp_growth():
    growth = read_imf(IMF_GROWTH_XLS)
    years = list(range(FIRST_YEAR, LAST_YEAR + 1))
    df = pd.DataFrame({
        "year": pd.Series(years, dtype="int16"),
        "real_gdp_growth": growth.loc[years].astype("float32").values,
    })
    labels = {
        "year": "Year",
        "real_gdp_growth": "Real GDP growth, annual % change (IMF WEO)",
    }
    title = "Yearly real GDP growth, DE. Source: IMF World Economic Outlook, 2026"
    return df, labels, title


def build_tightness():
    df = pd.DataFrame({
        "year": pd.Series(list(IAB_TIGHTNESS), dtype="int16"),
        "lab_tightness": pd.Series(list(IAB_TIGHTNESS.values()), dtype="float32"),
    })
    df["growth_tight"] = pct_change(df["lab_tightness"])
    labels = {
        "year": "Year",
        "lab_tightness": "Vacancies per jobseeker, June (IAB-Kurzbericht 12/2023)",
        "growth_tight": "Proportional change in lab_tightness on previous year",
    }
    title = "Labour market tightness, DE (vacancies/jobseekers). Source: IAB KB 12/2023"
    return df, labels, title


def compare(name, new):
    path = os.path.join(OLD, name)
    if not os.path.isfile(path):
        print(f"  (no old file at {os.path.relpath(path, ROOT)} to compare with)")
        return
    old = pd.read_stata(path)
    m = old.merge(new, on="year", how="outer", suffixes=("_old", "_new"), indicator=True)
    for col in [c for c in new.columns if c != "year"]:
        if f"{col}_old" not in m:
            print(f"  {col}: not in old file")
            continue
        d = (m[f"{col}_new"] - m[f"{col}_old"]).abs()
        diff = m.loc[d > 1e-4, ["year", f"{col}_old", f"{col}_new"]]
        print(f"  {col}: {len(diff)} year(s) differ by more than 1e-4")
        if len(diff):
            print(diff.to_string(index=False))
    dropped = [c for c in old.columns if c not in new.columns]
    if dropped:
        print(f"  dropped from old file: {dropped}")
    if (m["_merge"] != "both").any():
        print(f"  years only in one file: {m.loc[m['_merge'] != 'both', 'year'].tolist()}")


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, builder in [("071_unemp.dta", build_unemp),
                          ("071_gdp_growth.dta", build_gdp_growth),
                          ("071_tightness.dta", build_tightness)]:
        df, labels, title = builder()
        path = os.path.join(OUT, name)
        df.to_stata(path, write_index=False, version=118,
                    data_label=title, variable_labels=labels)
        print(f"Wrote {os.path.relpath(path, ROOT)} ({len(df)} rows, "
              f"{df['year'].min()}-{df['year'].max()})")
        compare(name, df)


if __name__ == "__main__":
    sys.exit(main())
