#!/usr/bin/env python3
# >>>>>>>>>>>>>>>>>>>>>>>>>>>>>> [BC-CONTROLS ADDED] >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
# This whole file is NEW. It replaces the hand-assembled bc_controls_ext.csv
# (the original is kept in data/aggregate/extra/). Delete this file, and its
# step in run_all.py, to undo.
"""Build data/aggregate/bc_controls_ext.csv, the business-cycle controls read by
code/spain/create_cycle_controls.do (Spain columns of Table 6).

Columns (same names and order as the original file):
    year, unemp_rate_DE, real_gdp_growth_ES, real_gdp_growth_DE, unemp_rate_ES

Sources (all in data/aggregate/):
    Unemployment rate, ages 25-54, both sexes, % of the labour force:
      1993-2020  Eurostat une_rt_a_h  une_rt_a_h__custom_24369257_spreadsheet.xlsx
      2021-2025  Eurostat une_rt_a    une_rt_a__custom_24370768_spreadsheet.xlsx
      1976-1992  Spain only: INE EPA table 01001 (01001.xlsx). Yearly mean of
                 the quarterly rate unemployed / labour force, ages 25-54,
                 stored as a FRACTION (e.g. 0.158), as in the original file.
    Real GDP growth (%), 1992-2025:
                 IMF DataMapper NGDP_RPCH, imf-dm-export-20261118.xls

Run from the repository root:
    python code/python/build_bc_controls.py

>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>> [WB-UNEMP ADDED] >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
The description above is the OLD set-up. Now the file has only the Spain
columns, for 1991-2025:
    year, real_gdp_growth_ES, unemp_rate_ES
    unemp_rate_ES  World Bank (2026). Unemployment, total (% of total labor
                   force) (national estimate) [SL.UEM.TOTL.NE.ZS], Spain.
                   World Development Indicators, last updated 11 Nov 2026.
                   https://data.worldbank.org/indicator/SL.UEM.TOTL.NE.ZS?locations=ES
                   File: API_SL.UEM.TOTL.NE.ZS_DS2_en_csv_v2_78532.csv
    real_gdp_growth_ES  IMF, unchanged (from 1992, as before).
The Eurostat and INE files are no longer read; the German columns are
dropped (code/spain/create_cycle_controls.do reads only the _ES columns).
To undo, delete the [WB-UNEMP ADDED] blocks and un-comment the
[WB-UNEMP COMMENTED OUT] blocks in this file.
<<<<<<<<<<<<<<<<<<<<<<<<<<<<< [WB-UNEMP ADDED END] <<<<<<<<<<<<<<<<<<<<<<<<<<<<<
"""

import os
import re
import zipfile
import xml.etree.ElementTree as ET

import pandas as pd
import xlrd

AGG = "./data/aggregate/"
OUT = AGG + "bc_controls_ext.csv"

UNE_H = AGG + "une_rt_a_h__custom_24369257_spreadsheet.xlsx"   # 1992-2020
UNE_A = AGG + "une_rt_a__custom_24370768_spreadsheet.xlsx"     # 2009 onwards
INE = AGG + "01001.xlsx"                                       # 1976-1995 (quarterly)
IMF = AGG + "imf-dm-export-20261118.xls"

LF_UNIT = "Percentage of population in the labour force"
# >>>>>>>>>>>>>>>>>>>>>>>>>>> [WB-UNEMP COMMENTED OUT] >>>>>>>>>>>>>>>>>>>>>>>>>>>
# FIRST_YEAR, LAST_YEAR = 1976, 2025      # year range of the output file
# <<<<<<<<<<<<<<<<<<<<<<<<< [WB-UNEMP COMMENTED OUT END] <<<<<<<<<<<<<<<<<<<<<<<<<
# >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>> [WB-UNEMP ADDED] >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
FIRST_YEAR, LAST_YEAR = 1991, 2025      # year range of the output file
WB = AGG + "API_SL.UEM.TOTL.NE.ZS_DS2_en_csv_v2_78532.csv"   # World Bank WDI
# <<<<<<<<<<<<<<<<<<<<<<<<<<<<< [WB-UNEMP ADDED END] <<<<<<<<<<<<<<<<<<<<<<<<<<<<<
GDP_FIRST_YEAR = 1992                   # GDP columns start here, as in the original
H_LAST_YEAR = 2020                      # une_rt_a_h is used up to and including this year
INE_LAST_YEAR = 1992                    # INE is used up to and including this year

_NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


# ── Reading helpers ─────────────────────────────────────────────────────────
def read_xlsx(path):
    """Return {sheet name: list of rows (list of cell strings)} for an .xlsx file.
    Reads the XML directly, so no extra Excel package is needed."""
    z = zipfile.ZipFile(path)
    names = z.namelist()
    shared = []
    if "xl/sharedStrings.xml" in names:
        root = ET.fromstring(z.read("xl/sharedStrings.xml"))
        shared = ["".join(si.itertext()) for si in root.findall("m:si", _NS)]
    wb = ET.fromstring(z.read("xl/workbook.xml"))
    rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
    target = {r.get("Id"): r.get("Target") for r in rels}
    sheets = {}
    for s in wb.iter("{%s}sheet" % _NS["m"]):
        rid = s.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")
        part = "xl/" + target[rid].lstrip("/").replace("xl/", "", 1)
        rows = []
        for r in ET.fromstring(z.read(part)).iter("{%s}row" % _NS["m"]):
            vals = {}
            for c in r:
                col = re.sub(r"\d", "", c.get("r"))
                v, t = c.find("m:v", _NS), c.get("t")
                if t == "inlineStr":
                    vals[col] = "".join(c.itertext())
                elif v is None:
                    vals[col] = ""
                elif t == "s":
                    vals[col] = shared[int(v.text)]
                else:
                    vals[col] = v.text
            # Turn {column letter: value} into a list in column order.
            width = max((_col_index(k) for k in vals), default=-1) + 1
            row = [""] * width
            for k, val in vals.items():
                row[_col_index(k)] = val
            rows.append(row)
        sheets[s.get("name")] = rows
    return sheets


def _col_index(letters):
    n = 0
    for ch in letters:
        n = n * 26 + (ord(ch) - 64)
    return n - 1


def eurostat_lf_rate(path):
    """Germany and Spain series (% of labour force) from a Eurostat spreadsheet
    export. Picks the sheet whose 'Unit of measure' is the labour-force rate."""
    for name, rows in read_xlsx(path).items():
        # Metadata rows: label in column A, value in the first non-empty cell after it.
        meta = {r[0]: next((v for v in r[1:] if v != ""), "")
                for r in rows[:12] if r and r[0]}
        if meta.get("Unit of measure") != LF_UNIT:
            continue
        if meta.get("Age class") != "From 25 to 54 years" or meta.get("Sex") != "Total":
            raise ValueError(f"{path}, {name}: unexpected filters {meta}")
        header = next(r for r in rows if r and r[0] == "TIME")
        out = {}
        for r in rows:
            if r and r[0] in ("Germany", "Spain"):
                out[r[0]] = pd.Series({
                    int(header[i]): float(r[i])
                    for i in range(1, min(len(header), len(r)))
                    if header[i].isdigit() and r[i] not in ("", ":")
                })
        return out
    raise ValueError(f"{path}: no sheet with unit '{LF_UNIT}'")


def ine_spain_rate(path):
    """Spain, ages 25-54, both sexes: yearly mean of quarterly parados/activos."""
    rows = read_xlsx(path)["tabla-0"]
    blocks_row = next(i for i, r in enumerate(rows) if "Activos" in r)
    blocks, quarters = rows[blocks_row], rows[blocks_row + 1]
    starts = {lab.strip(): i for i, lab in enumerate(blocks) if lab.strip()}

    # Row "De 25 a 54 años" inside the "Ambos sexos" (both sexes) section.
    both = next(i for i, r in enumerate(rows) if r and r[0].strip() == "Ambos sexos")
    age = next(r for r in rows[both + 1:] if r and r[0].strip() == "De 25 a 54 años")

    def block(label):
        i0 = starts[label]
        i1 = min([v for v in starts.values() if v > i0], default=len(quarters))
        return pd.Series({quarters[i]: float(age[i]) for i in range(i0, i1)
                          if i < len(age) and age[i] not in ("", "..")})

    rate = block("Parados") / block("Activos")
    years = [int(q[:4]) for q in rate.index]
    return rate.groupby(years).mean()


def imf_gdp_growth(path):
    """Germany and Spain real GDP growth (%) from an IMF DataMapper .xls export.
    DataMapper files trip xlrd's corruption check, which is safe to skip."""
    book = xlrd.open_workbook(path, ignore_workbook_corruption=True)
    sh = book.sheet_by_index(0)
    header = sh.row_values(0)
    out = {}
    for r in range(sh.nrows):
        row = sh.row_values(r)
        if row and row[0] in ("Germany", "Spain"):
            out[row[0]] = pd.Series({
                int(header[i]): float(row[i])
                for i in range(1, len(header))
                if isinstance(header[i], float) and row[i] not in ("", "no data")
            })
    return out


# >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>> [WB-UNEMP ADDED] >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
def world_bank_rate(path, country_code):
    """One country's yearly rate (%) from a World Bank WDI bulk-download CSV."""
    wb = pd.read_csv(path, skiprows=4)
    row = wb.loc[wb["Country Code"] == country_code].iloc[0]
    years = [c for c in wb.columns if str(c).isdigit()]
    return pd.Series({int(y): float(row[y]) for y in years if pd.notna(row[y])})
# <<<<<<<<<<<<<<<<<<<<<<<<<<<<< [WB-UNEMP ADDED END] <<<<<<<<<<<<<<<<<<<<<<<<<<<<<


# ── Build ───────────────────────────────────────────────────────────────────
def main():
    # >>>>>>>>>>>>>>>>>>>>>>>>>>> [WB-UNEMP COMMENTED OUT] >>>>>>>>>>>>>>>>>>>>>>>>>>>
    # h = eurostat_lf_rate(UNE_H)
    # a = eurostat_lf_rate(UNE_A)
    # ine = ine_spain_rate(INE)
    # <<<<<<<<<<<<<<<<<<<<<<<<< [WB-UNEMP COMMENTED OUT END] <<<<<<<<<<<<<<<<<<<<<<<<<
    gdp = imf_gdp_growth(IMF)

    years = range(FIRST_YEAR, LAST_YEAR + 1)
    df = pd.DataFrame(index=pd.Index(years, name="year"))

    # >>>>>>>>>>>>>>>>>>>>>>>>>>> [WB-UNEMP COMMENTED OUT] >>>>>>>>>>>>>>>>>>>>>>>>>>>
    # for country, col in [("Germany", "unemp_rate_DE"), ("Spain", "unemp_rate_ES")]:
    #     s = pd.Series(index=df.index, dtype=float)
    #     h_part = h[country][h[country].index <= H_LAST_YEAR]
    #     a_part = a[country][a[country].index > H_LAST_YEAR]
    #     s.update(h_part)
    #     s.update(a_part)
    #     df[col] = s
    #
    # # Spain before Eurostat coverage: INE, as a fraction (as in the original file).
    # ine_part = ine[(ine.index >= FIRST_YEAR) & (ine.index <= INE_LAST_YEAR)]
    # df.loc[ine_part.index, "unemp_rate_ES"] = ine_part.values
    #
    # for country, col in [("Spain", "real_gdp_growth_ES"), ("Germany", "real_gdp_growth_DE")]:
    #     g = gdp[country]
    #     df[col] = g[(g.index >= GDP_FIRST_YEAR) & (g.index <= LAST_YEAR)].reindex(df.index)
    #
    # df = df[["unemp_rate_DE", "real_gdp_growth_ES", "real_gdp_growth_DE", "unemp_rate_ES"]]
    # <<<<<<<<<<<<<<<<<<<<<<<<< [WB-UNEMP COMMENTED OUT END] <<<<<<<<<<<<<<<<<<<<<<<<<
    # >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>> [WB-UNEMP ADDED] >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
    # Spain only. Unemployment: World Bank, % of labour force, all years.
    df["unemp_rate_ES"] = world_bank_rate(WB, "ESP").reindex(df.index)

    g = gdp["Spain"]
    df["real_gdp_growth_ES"] = g[(g.index >= GDP_FIRST_YEAR) & (g.index <= LAST_YEAR)].reindex(df.index)

    df = df[["real_gdp_growth_ES", "unemp_rate_ES"]]
    # <<<<<<<<<<<<<<<<<<<<<<<<<<<<< [WB-UNEMP ADDED END] <<<<<<<<<<<<<<<<<<<<<<<<<<<<<
    os.makedirs(AGG, exist_ok=True)
    df.to_csv(OUT)
    print(f"Saved {OUT}: {len(df)} years, {df.index.min()}-{df.index.max()}")


if __name__ == "__main__":
    main()
# <<<<<<<<<<<<<<<<<<<<<<<<<<<< [BC-CONTROLS ADDED END] <<<<<<<<<<<<<<<<<<<<<<<<<<<<
