import os
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker

# Resolve paths relative to this script so it runs from any working directory.
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
DATA_DIR = os.path.join(ROOT, "data", "aggregate")

# Adjust the file name if yours differs. Columns: year, country, atypical, N
CSV_PATH = os.path.join(DATA_DIR, "atypical_incidence.csv")
# >>>>>>>>>>>>>>>>>>>>>>>>>>> [FIGURE-REORG COMMENTED OUT] >>>>>>>>>>>>>>>>>>>>>>>>>>>
# Old file name. To restore, un-comment this line and delete the ADDED block below.
# PNG_PATH = os.path.join(ROOT, "output", "figures", "atypical_incidence_by_year.png")
# <<<<<<<<<<<<<<<<<<<<<<<<< [FIGURE-REORG COMMENTED OUT END] <<<<<<<<<<<<<<<<<<<<<<<<<
# >>>>>>>>>>>>>>>>>>>>>>>>>>>>>> [FIGURE-REORG ADDED] >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
# PAPER: Figure 1 -- Incidence of Atypical Employment
PNG_PATH = os.path.join(ROOT, "output", "figures", "figure_01.png")
# <<<<<<<<<<<<<<<<<<<<<<<<<<<< [FIGURE-REORG ADDED END] <<<<<<<<<<<<<<<<<<<<<<<<<<<<


# >>>>>>>>>>>>>>>>>>>>>>>>>>> [ATYPICAL-LOGS COMMENTED OUT] >>>>>>>>>>>>>>>>>>>>>>>>>>>
# Old loader: read both countries from the hand-filled data/aggregate CSV.
# To restore, un-comment this function, delete the ATYPICAL-LOGS ADDED blocks
# (here and at the bottom of the file) and un-comment the old __main__ line.
# def load_data(path):
#     df = pd.read_csv(path)
#     missing = {"year", "country", "atypical", "N"} - set(df.columns)
#     if missing:
#         raise ValueError(f"Missing columns in {path}: {sorted(missing)}")
#     return df.sort_values(["country", "year"])
# <<<<<<<<<<<<<<<<<<<<<<<<< [ATYPICAL-LOGS COMMENTED OUT END] <<<<<<<<<<<<<<<<<<<<<<<<<


# >>>>>>>>>>>>>>>>>>>>>>>>>>>>>> [ATYPICAL-LOGS ADDED] >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
# New loader: read the yearly table straight from the Stata logs.
#   Germany: data/intermediate/germany/05_descriptives.log
#            (code/germany/05_descriptives.do, "list year atypical N")
#   Spain:   data/intermediate/spain/descriptive_stats/incidence_atypical_by_year.log
#            (code/spain/incidence_atypical.do; run_all.py copies it here from
#            code/spain/descriptive_stats/ after the Spain Stata stage)
# Stops with an error if either log, or the table inside it, is missing.
import re

INTERMEDIATE_DIR = os.path.join(ROOT, "data", "intermediate")
GERMANY_LOG = os.path.join(INTERMEDIATE_DIR, "germany", "05_descriptives.log")
SPAIN_LOG = os.path.join(INTERMEDIATE_DIR, "spain", "descriptive_stats",
                         "incidence_atypical_by_year.log")

# One row of Stata's `list` output, e.g. "  1. | 2011   .3257515   5513430 |"
_ROW = re.compile(r"^\s*\d+\.\s*\|\s*(\d{4})\s+([-+0-9.eE]+)\s+(\d+)\s*\|\s*$")


def read_atypical_log(path, country):
    """Parse the first `list year atypical N` table in a Stata log."""
    if not os.path.isfile(path):
        raise FileNotFoundError(
            f"{country} atypical-incidence log not found: {path}\n"
            "Run the Stata stage that produces it (see the header of this file)."
        )
    with open(path, encoding="utf-8", errors="replace") as fh:
        lines = fh.read().splitlines()

    start = next((i for i, l in enumerate(lines)
                  if l.strip().startswith(". list year atypical N")), None)
    if start is None:
        raise ValueError(f"No '. list year atypical N' table in {path}")

    rows = []
    for line in lines[start + 1:]:
        m = _ROW.match(line)
        if m:
            rows.append((int(m.group(1)), country, float(m.group(2)), int(m.group(3))))
        elif rows and line.strip().startswith("+"):
            break  # closing border of the table
    if not rows:
        raise ValueError(f"Found the table header but no rows in {path}")
    return pd.DataFrame(rows, columns=["year", "country", "atypical", "N"])


def load_data_from_logs():
    df = pd.concat([read_atypical_log(SPAIN_LOG, "Spain"),
                    read_atypical_log(GERMANY_LOG, "Germany")], ignore_index=True)
    return df.sort_values(["country", "year"])
# <<<<<<<<<<<<<<<<<<<<<<<<<<<< [ATYPICAL-LOGS ADDED END] <<<<<<<<<<<<<<<<<<<<<<<<<<<<


def make_plot(df):
    spain = df[df["country"] == "Spain"]
    germany = df[df["country"] == "Germany"]

    fig, ax = plt.subplots(figsize=(9, 5))

    ax.plot(spain["year"], spain["atypical"], marker="o", label="Spain (Temporary Contracts)", color="darkred")
    ax.plot(germany["year"], germany["atypical"], marker="s", label="Germany (Mini Jobs and Temporary Contracts)", color="navy")

    ax.set_xlabel("Year", fontsize=12)
    ax.set_ylabel("Incidence of Atypical Employment", fontsize=12)
    ax.set_xticks(range(2011, 2022))
    ax.set_ylim(0, 1)
    ax.yaxis.set_major_formatter(mticker.FormatStrFormatter("%.1f"))
    ax.legend(fontsize=11)
    ax.grid(axis="y", linestyle="--", alpha=0.5)

    plt.tight_layout()
    plt.savefig(PNG_PATH, dpi=150)
    print(f"Saved: {PNG_PATH}")


if __name__ == "__main__":
    # >>>>>>>>>>>>>>>>>>>>>>>>>>> [ATYPICAL-LOGS COMMENTED OUT] >>>>>>>>>>>>>>>>>>>>>>>>>>>
    # make_plot(load_data(CSV_PATH))
    # <<<<<<<<<<<<<<<<<<<<<<<<< [ATYPICAL-LOGS COMMENTED OUT END] <<<<<<<<<<<<<<<<<<<<<<<<<
    # >>>>>>>>>>>>>>>>>>>>>>>>>>>>>> [ATYPICAL-LOGS ADDED] >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
    make_plot(load_data_from_logs())
    # <<<<<<<<<<<<<<<<<<<<<<<<<<<< [ATYPICAL-LOGS ADDED END] <<<<<<<<<<<<<<<<<<<<<<<<<<<<
