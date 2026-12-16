#!/usr/bin/env python3
# >>>>>>>>>>>>>>>>>>>>>>>>>>>>>> [TABLE-REORG ADDED] >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
# This whole file is NEW (added for the table reorganisation). Delete it, and
# its step in run_all.py, to undo.
"""Assemble the paper tables, in paper order, into two LaTeX files.

    output/tables/main_tables.tex      -- Tables 1-9   (main text)
    output/tables/appendix_tables.tex  -- Tables A.1-A.21 (appendix)

Inputs: one fragment per table in output/tables/fragments/, written by
    results_tables.py           (Tables 3-7, A.4-A.13, A.18)
    descriptive_stats_tables.py (Tables 1, 2, A.2, A.3, A.19, A.20)
    sample_selection_tables.py  (Tables 8, 9, A.14-A.17)

Each fragment is a bare tabular. This script wraps it in the paper's float:

    \\begin{table}[htbp!]
    \\centering
    \\caption{...}
    \\label{...}
    \\begin{threeparttable}
    <the fragment>
    \\begin{tablenotes}[flushleft]
    ...
    \\end{tablenotes}
    \\end{threeparttable}
    \\end{table}

Captions, labels and table notes are listed below, so a note can be added or
reworded here without touching the scripts that read the Stata output.

The paper preamble needs \\usepackage{threeparttable}, booktabs, multirow and
graphicx, plus a centred fixed-width column type for Tables A.16-A.17:
    \\newcolumntype{C}[1]{>{\\centering\\arraybackslash}p{#1}}

The fragments are deleted once both files are written.

A paper table with no fragment is FLAGGED: a placeholder comment is written in
its place in the .tex file and a warning is printed.

Run from the repo root, after the three scripts above:
    python code/python/assemble_tables.py
"""

import os
import re

FRAG_DIR = "./output/tables/fragments/"
OUT_MAIN = "./output/tables/main_tables.tex"
OUT_APPENDIX = "./output/tables/appendix_tables.tex"

# Float placement used for every table.
FLOAT = "[htbp!]"

# (paper number, fragment file, paper caption, label)
# The order follows the paper. Table 5, Decomposition by sex, moved to the
# appendix; Tables 3 and 10 are new.
MAIN_TABLES = [
    ("1", "table_01.tex", "Descriptive Statistics",
     "tab:desstats_2+spell"),
    ("2", "table_02.tex", "Descriptive Statistics: Duration unstable spells",
     "tab:desstats_dur"),
    ("3", "table_03.tex", "Descriptive Statistics: Distribution Dispersion",
     "tab:desstats_dur2"),
    ("4", "table_04.tex", "Baseline Results: Variance Decomposition of Unstable Spells",
     "tab:results_main"),
    ("5", "table_05.tex", "Temporary contracts: variance decomposition of unstable spells",
     "tab:results_mixed"),
    ("6", "table_06.tex", "Decomposition with Business cycle controls",
     "tab:results_spain_BC"),
    ("7", "table_07.tex", "Spain, different time windows",
     "tab:results_spain_sample"),
    ("8", "table_08.tex", "Parameter estimates --- Spain",
     "tab:params_spain"),
    ("9", "table_09.tex", "Parameter estimates --- Germany",
     "tab:params_germany"),
    ("10", "table_10.tex", "Parameter estimates --- Spain and Germany",
     "tab:params"),
]

APPENDIX_TABLES = [
    ("A.1",  "table_A01.tex", "Moment-Parameter Mapping for the Weibull Mixture",
     "tab:moment_mapping"),
    ("A.2",  "table_A02.tex", "Industry of last employment, Germany",
     "tab:industry_germany"),
    ("A.3",  "table_A03.tex", "Industry of last employment, Spain",
     "tab:industry_spain"),
    ("A.4",  "table_A04.tex", "Main decomposition, no outliers",
     "tab:results_noout"),
    ("A.5",  "table_A05.tex", "Decomposition by age group",
     "tab:results_age"),
    ("A.6",  "table_A06.tex", "Decomposition with age controls",
     "tab:results_agecontrols"),
    ("A.7",  "table_A07.tex", "Germany, by educational level",
     "tab:results_educ_germany"),
    ("A.8",  "table_A08.tex", "Spain, by educational level",
     "tab:results_educ_spain"),
    ("A.9",  "table_A09.tex", "Pure Temporary Spells",
     "tab:purespells"),
    ("A.10", "table_A10.tex", "Mixed Spells: Germany",
     "tab:germany_mixed"),
    ("A.11", "table_A11.tex", "Mixed Spells: Spain",
     "tab:spain_mixed"),
    ("A.12", "table_A12.tex", "Germany, different time windows",
     "tab:results_germany_sample"),
    ("A.13", "table_A13.tex", "Spain, large gaps between spells",
     "tab:spain_9yeargap"),
    ("A.14", "table_A14.tex", "Empirical bin shares by observation window --- Spain",
     "tab:binshares_spain"),
    ("A.15", "table_A15.tex", "Empirical bin shares by observation window --- Germany",
     "tab:binshares_germany"),
    ("A.16", "table_A16.tex", "Type composition by sample group and observation window --- Spain",
     "tab:composition_spain"),
    ("A.17", "table_A17.tex", "Type composition by sample group and observation window --- Germany",
     "tab:composition_germany"),
    ("A.18", "table_A18.tex", "Spain, quits",
     "tab:spain_quits"),
    ("A.19", "table_A19.tex", "Descriptive Statistics by Number of Completed Unstable Spells",
     "tab:descriptive_stats_bins"),
    ("A.20", "table_A20.tex", "Sample bins by number of completed unstable spells",
     "tab:desstats_bins"),
    # Moved out of the main text. The appendix has not been renumbered to the
    # new paper order yet, so this sits at the end for now.
    ("A.21", "table_A21.tex", "Decomposition by sex",
     "tab:decomp_sex"),
]

# Tables too wide for the text block; scaled down to \textwidth.
WIDE = {"A.16", "A.17"}

# ---- Table notes -----------------------------------------------------------
# Every table carries a \textit{Sources:} line. A single-country table names
# only that country's data, and a table showing longer windows names the span
# it actually covers.
SIAB = "SIAB (2011--2021)"
MCVL = "MCVL (2011--2021)"
MCVL_LONG = "MCVL (1992--2021)"

SOURCES = {
    "1":    [SIAB, MCVL],
    "2":    [SIAB, MCVL],
    "3":    [SIAB, MCVL],
    "4":    [SIAB, MCVL],
    "5":    [SIAB, MCVL],
    "6":    [SIAB, MCVL],
    "7":    [MCVL_LONG],
    "8":    [MCVL_LONG],
    "9":    [SIAB],
    "10":   [SIAB, MCVL_LONG],
    "A.2":  [SIAB],
    "A.3":  [MCVL],
    "A.4":  [SIAB, MCVL],
    "A.5":  [SIAB, MCVL],
    "A.6":  [SIAB, MCVL],
    "A.7":  [SIAB],
    "A.8":  [MCVL],
    "A.9":  [SIAB, MCVL],
    "A.10": [SIAB],
    "A.11": [MCVL],
    "A.12": [SIAB],
    "A.13": [MCVL_LONG],
    "A.14": [MCVL_LONG],
    "A.15": [SIAB],
    "A.16": [MCVL_LONG],
    "A.17": [SIAB],
    "A.18": [MCVL],
    "A.19": [SIAB, MCVL],
    "A.20": [SIAB, MCVL],
    "A.21": [SIAB, MCVL],
}

# The decomposition tables also carry the reading of a negative sigma^2_e.
RESULTS_TABLES = {"4", "5", "6", "7",
                  "A.4", "A.5", "A.6", "A.7", "A.8", "A.9", "A.10", "A.11",
                  "A.12", "A.13", "A.18", "A.21"}

DD_SENTENCE = r"""$\sigma^{2}_e<0$ indicates that
the exit rate increases with duration."""

# Sentences added to one table's \textit{Notes:} item, after DD_SENTENCE.
NOTE_SENTENCES = {
    "A.6": r"Age controls are dummies for age younger or equal to 30, "
           r"age between 30 and 45, age 45+.",
    "A.8": r"``Higher'' means \textit{bachillerato}, secondary means "
           r"\textit{secundaria}, primary means \textit{primaria}.",
}

# Notes that belong to one table only; they replace DD_NOTE above the sources.
EXTRA_NOTES = {
    "A.16": r"""\item \textit{Notes:} Type shares are $P(\text{type} \mid \text{group})$ computed via
Bayes' rule from the estimated type distribution and type-specific bin probabilities.
$\mathbb{E}[\lambda]$ and $\mathbb{E}[\delta]$ are the group-conditional means of the
unstable and stable spell exit hazards. ``Share'' is the fraction of all workers
falling in each group at the given horizon. Hazard rates are per month.""",
}
EXTRA_NOTES["A.17"] = EXTRA_NOTES["A.16"]


def notes_for(no):
    """The \\item lines of one table's tablenotes block."""
    items = []
    if no in EXTRA_NOTES:
        items.append(EXTRA_NOTES[no])
    else:
        sentences = []
        if no in RESULTS_TABLES:
            sentences.append(DD_SENTENCE)
        if no in NOTE_SENTENCES:
            sentences.append(NOTE_SENTENCES[no])
        if sentences:
            items.append(r"\item \textit{Notes:} " + " ".join(sentences))
    if no in SOURCES:
        items.append(r"\item \textit{Sources:} " + ", ".join(SOURCES[no]) + ".")
    return "\n".join(items)


# FLAG: paper tables that NO script produces. They are flagged in the output.
#   A.1 is a table of formulas (no data); it is written by hand in the paper.
NOT_PRODUCED_BY_CODE = {
    "A.1": "Table of formulas only (no data); not produced by any script.",
}

SEP = "% " + "=" * 76


def strip_comments(body):
    """Drop the fragment's leading comment lines; the label is set here now."""
    lines = body.split("\n")
    while lines and lines[0].lstrip().startswith("%"):
        lines.pop(0)
    return "\n".join(lines).strip("\n")


def drop_empty_rows(body):
    """Drop a row whose every cell but the first is empty. pandas writes one
    (``Variable & & \\\\``) for the index name; it only adds a blank line."""
    keep = []
    for line in body.split("\n"):
        cells = line.rstrip("\\").split("&")
        if len(cells) > 1 and not any(c.strip() for c in cells[1:]):
            continue
        keep.append(line)
    return "\n".join(keep)


def center_data_columns(body):
    """Centre the data columns, so every table is aligned the same way. pandas
    writes an all-left spec; some generators write right-aligned numeric
    columns. A spec with fixed widths (Tables A.16-A.17) is left as it is."""
    def repl(m):
        spec = m.group(1)
        if set(spec) == {"l"}:               # pandas default: label + data
            spec = "l" + "c" * (len(spec) - 1)
        else:                                # hand-written numeric columns
            spec = spec.replace("r", "c")
        return "\\begin{tabular}{" + spec + "}"
    return re.sub(r"\\begin\{tabular\}\{([lr]{2,})\}", repl, body, count=1)


def wrap(no, caption, label, body):
    """Put one bare tabular into the paper's float."""
    out = ["\\begin{table}" + FLOAT,
           "\\centering",
           "\\caption{" + caption + "}",
           "\\label{" + label + "}"]
    if no in WIDE:
        out.append("\\resizebox{\\textwidth}{!}{")
    out.append("\\begin{threeparttable}")
    out.append(center_data_columns(drop_empty_rows(strip_comments(body))))
    notes = notes_for(no)
    if notes:
        out += ["",
                "\\begin{tablenotes}[flushleft]",
                "\\footnotesize",
                notes,
                "\\end{tablenotes}"]
    out.append("\\end{threeparttable}")
    if no in WIDE:
        out.append("}")
    out.append("\\end{table}")
    return "\n".join(out)


def build(tables, header):
    parts = [header]
    missing = []
    for no, fname, caption, label in tables:
        path = os.path.join(FRAG_DIR, fname)
        parts.append(SEP)
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                body = f.read().rstrip("\n")
            parts.append("% Table {}: {}\n".format(no, caption)
                         + wrap(no, caption, label, body))
        else:
            reason = NOT_PRODUCED_BY_CODE.get(
                no, "Fragment {} not found -- the script that builds it did not run.".format(fname))
            parts.append("% Table {}: {}\n"
                         "% !!! FLAG: IN THE PAPER BUT NOT PRODUCED BY THE CODE !!!\n"
                         "% {}".format(no, caption, reason))
            missing.append((no, reason))
    return "\n\n".join(parts) + "\n", missing


def main():
    header_main = ("% Main-text tables (Tables 1-9), in paper order.\n"
                   "% Auto-generated by code/python/assemble_tables.py -- do not edit manually.")
    header_app = ("% Appendix tables (Tables A.1-A.21), in paper order.\n"
                  "% Auto-generated by code/python/assemble_tables.py -- do not edit manually.")

    all_missing = []
    for tables, header, out in [(MAIN_TABLES, header_main, OUT_MAIN),
                                (APPENDIX_TABLES, header_app, OUT_APPENDIX)]:
        text, missing = build(tables, header)
        with open(out, "w", encoding="utf-8") as f:
            f.write(text)
        print("Saved {} tables ({} flagged) to {}".format(len(tables) - len(missing), len(missing), out))
        all_missing += missing

    for no, reason in all_missing:
        print("  FLAG: Table {} is in the paper but not produced by the code. {}".format(no, reason))

    # The fragments have now been used, so delete them (and the folder if empty).
    # Only the fragment files listed above are removed, nothing else.
    for _no, fname, _caption, _label in MAIN_TABLES + APPENDIX_TABLES:
        path = os.path.join(FRAG_DIR, fname)
        if os.path.exists(path):
            os.remove(path)
    if os.path.isdir(FRAG_DIR) and not os.listdir(FRAG_DIR):
        os.rmdir(FRAG_DIR)
    print("Deleted the used fragments in {}".format(FRAG_DIR))


if __name__ == "__main__":
    main()
# <<<<<<<<<<<<<<<<<<<<<<<<<<<< [TABLE-REORG ADDED END] <<<<<<<<<<<<<<<<<<<<<<<<<<<<
