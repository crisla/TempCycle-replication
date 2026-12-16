# Replication package

### So alike, yet so different: A non-parametric variance decomposition of unstable employment cycles

Maia Güell (CUNEF Universidad, University of Edinburgh, CEPR, FEDEA, IZA) ·
Cristina Lafuente (University of Bath) ·
Jenny Peters (University of Edinburgh) ·
Hélène Turon (University of Bristol, IZA)

---

## What this package contains

Code and intermediate output to reproduce every table and figure in the paper.

The analysis has two stages. The **Stata stage** turns restricted administrative
microdata into aggregated decomposition and descriptive-statistics output. The
**Python stage** turns that output into the paper's LaTeX tables and figures.

Because the microdata cannot be redistributed, this package ships the
*intermediate* output of the Stata stage. That means **the entire Python stage
runs out of the box, and all paper tables can be rebuilt with no data access
whatsoever.** The Stata code is included for inspection and for anyone who
obtains the microdata themselves; see [`data/raw/README.md`](data/raw/README.md)
for how to request it.

## Quick start

```bash
pip install -r requirements.txt
python run_all.py
```

`run_all.py` is the single entry point. It first tries the Spanish **Stata
stage** and then runs the **Python stage**. The Stata stage runs only if a
Stata executable is on `PATH` (or named in `$TEMPCYCLE_STATA`) *and* the
Spanish microdata (MCVL) are in place; otherwise it is skipped with a message
and the shipped intermediate output is used. The German Stata code only runs
inside the FDZ, so `run_all.py` never tries it and always uses the shipped
German `.log` files.

It writes LaTeX tables to `output/tables/` and figures to `output/figures/`.

## Full replication from the microdata

The package can never be run end to end on one machine. The German data (SIAB)
cannot be stored locally. They stay inside the FDZ and code can only be run
on them remotely by the FDZ.
`run_all.py` therefore never runs the German code; it uses the German `.log`
files in `data/intermediate/germany/`.

If you have access to both microdata sources, the full replication has two
steps: Germany first, then Spain.

### Step 1: Germany

**1.1 Upload the code to the FDZ.**
Submit all the do-files in `code/germany/` to the FDZ for remote execution on
the SIAB (see [`data/raw/README.md`](data/raw/README.md) for access).

**1.2 Build the aggregate series and email them to the FDZ.**
The German code also needs three aggregate series that are not part of the
SIAB. Build them from the repository root with

```bash
python code/python/extra/build_germany_aggs.py
```

This script reads the public World Bank, IMF
and IAB series and writes

- `data/aggregate/germany_aggs_to_upload/071_unemp.dta`
- `data/aggregate/germany_aggs_to_upload/071_gdp_growth.dta`
- `data/aggregate/germany_aggs_to_upload/071_tightness.dta`

Only do-files can be submitted to the FDZ, so these three files should be emailed to
[iab.fdz@iab.de](mailto:iab.fdz@iab.de) to be uploaded.

**1.3 Download the log files.**
Once the FDZ has run the code and approved the output for disclosure, download
the `.log` files and put them in `data/intermediate/germany/`, overwriting the
ones shipped there.

### Step 2: Spain

Add the MCVL files to `data/raw/spain/rawfiles/2021/`, and run

```bash
python run_all.py
```

This one command does two things. First it runs the Spanish microdata code
(the Stata do-files in `code/spain/`) on the MCVL. Then it puts the results of both
countries together: it builds all tables and figures in `output/` from the
fresh Spanish output and the German logs from step 1.3.

## Software, runtime and seeds

| | |
|---|---|
| Python | 3.12.9 (run end-to-end on macOS, Darwin 23.4.0) |
| Python packages | pinned in `requirements.txt`: pandas 2.2.3, NumPy 2.0.0, SciPy 1.14.1, Matplotlib 3.9.2, seaborn 0.13.2, xlrd 2.0.1 |
| Stata | release 17 (`version 17` is set in both master do-files; see note below) |
| Stata user-written packages | none identified in `code/` (a text search for common ssc commands found none) |
| Runtime | about 11 s for the Python stage on a laptop; no special hardware |
| Seeds | `42` in both sample-selection scripts (`np.random.seed(42)` and `seed=42` in the GMM optimiser); the figure scripts use no random draws |

The Stata release for the Spanish pipeline is not recorded in the original
files; `version 17` in `code/spain/master.do` is set to match Germany.

## Repository layout

```
├── run_all.py                  Single entry point: business-cycle controls, Stata stage (if possible), then Python stage
├── requirements.txt
├── code/
│   ├── germany/                Stata: SIAB pipeline (run inside the FDZ environment)
│   ├── spain/                  Stata: MCVL pipeline
│   │   ├── rawfiles/           Raw-file formatting and cleaning helpers
│   │   └── extra/              Do-files not run by the pipeline (kept for reference)
│   └── python/                 The ten scripts run_all.py calls
├── data/
│   ├── raw/                    EMPTY — restricted microdata goes here; see its README
│   ├── intermediate/           Aggregated Stata output (ships with the package)
│   │   ├── germany/            19 disclosure-cleared .log files
│   │   └── spain/              Decomposition and descriptive-statistics logs
│   └── aggregate/              Public World Bank / IMF series
├── output/
│   ├── tables/                 Generated .tex
│   ├── figures/                Generated figures
│   ├── sample_selection/       GMM estimates (.json) and selection figures
│   └── intermediate/           Parsed CSVs written en route to the tables
└── paper/                      Manuscript — added before submission; see its README
```

### List of tables and figures

- [x] All tables and figures in the paper
- [ ] Selected tables and figures, as listed below

Every table and figure in the paper is listed below. Each table in `main_tables.tex` and `appendix_tables.tex` starts with a `% Table N: <caption>` comment.

Each table is a complete `threeparttable` float with its caption, label and notes, so it can be pasted into the manuscript as it is. Captions, labels and notes are listed at the top of `code/python/assemble_tables.py`. The preamble needs `booktabs`, `threeparttable`, `multirow` and `graphicx`, plus a centred fixed-width column for Tables A.16-A.17:

```latex
\newcolumntype{C}[1]{>{\centering\arraybackslash}p{#1}}
```

| Paper | Program | Output file |
|---|---|---|
| Figure 1 | `plot_atypical.py` | `output/figures/figure_01.png` |
| Figure 2 | — (illustrative figure) | not produced by code |
| Tables 1–3 | `descriptive_stats_tables.py` | `main_tables.tex` |
| Table 4 | `results_tables.py` | `main_tables.tex` |
| Table 5 | `results_tables.py` | `main_tables.tex` |
| Table 6 | `results_tables.py` | `main_tables.tex` |
| Figure 3 | `results_interpretation_figures.py` | `output/figures/figure_03.png` |
| Figure 4 | `results_interpretation_figures.py` | `output/figures/figure_04.png` |
| Figure 5 | — (illustrative figure) | not produced by code |
| Table 7 | `results_tables.py` | `main_tables.tex` |
| Table 8 | `sample_selection_spain.py` → `sample_selection_tables.py` | `main_tables.tex` |
| Figure 6 | `sample_selection_spain.py` → `sample_selection_figures.py` | `output/figures/figure_06.png` |
| Table 9 | `sample_selection_germany.py` → `sample_selection_tables.py` | `main_tables.tex` |
| Table 10 | `sample_selection_{spain,germany}.py` → `sample_selection_tables.py` | `main_tables.tex` |
| Figure 7 | `sample_selection_germany.py` | `output/figures/figure_07.png` |
| Table A.1 | — (table of formuli) | not produced by code |
| Table A.2 | `descriptive_stats_tables.py` | `appendix_tables.tex` |
| Table A.3 | `descriptive_stats_tables.py` | `appendix_tables.tex` |
| Tables A.4–A.13 | `results_tables.py` | `appendix_tables.tex` |
| Figure A.1 | `results_interpretation_figures.py` | `output/figures/figure_A01.png` |
| Tables A.14–A.15 | `sample_selection_{spain,germany}.py` → `sample_selection_tables.py` | `appendix_tables.tex` |
| Tables A.16–A.17 | `sample_selection_{spain,germany}.py` → `sample_selection_tables.py` | `appendix_tables.tex` |
| Table A.18 | `results_tables.py` | `appendix_tables.tex` |
| Table A.19 | `descriptive_stats_tables.py` | `appendix_tables.tex` |
| Table A.21 | `results_tables.py` | `appendix_tables.tex` |
| Methodological Appendix, Simulations (`fig:simulations`) | `simulation_figures.py` | `output/figures/simulation2.eps` and `.png` |

## Data Availability and Provenance Statements

Neither the SIAB nor the MCVL may be redistributed, and no microdata appears in
this repository. The German `.log` files included here were disclosure-cleared
by the FDZ and approved for publication. The Spanish files included here are
aggregated estimation and descriptive output only. Full details, including the
request process for both sources, are in
[`data/raw/README.md`](data/raw/README.md).

### Statement about rights

- [x] I certify that the authors have legitimate access to and permission to use the data used in this manuscript.
- [ ] I certify that the authors have documented permission to redistribute the data contained in this package.

### Summary of availability

- [ ] All data are publicly available.
- [x] Some data cannot be made publicly available.
- [ ] No data can be made publicly available.

### Details on each data source

| Data | Files | Location | Provided | Source |
|---|---|---|---|---|
| SIAB 7521 v1 (Sample of Integrated Labour Market Biographies, 1975–2021), Germany | microdata | FDZ environment only | No | FDZ of the BA at the IAB; [access](data/raw/README.md) |
| MCVL *con datos fiscales*, 2021 edition (Muestra Continua de Vidas Laborales), Spain | `MCVL2021PERSONAL_CDF.txt`, `MCVL2021PRESTAC_CDF.txt`, `MCVL2021AFILIAD1–4_CDF.txt` | `data/raw/spain/rawfiles/2021/` | No | Seguridad Social (DGOSS); [access](data/raw/README.md) |
| Derived from SIAB: decomposition and descriptive-statistics output | 19 Stata `.log` files | `data/intermediate/germany/` | Yes | Produced by `code/germany/` inside the FDZ; disclosure-cleared and released by the FDZ |
| Derived from MCVL: decomposition output | Stata `.log` files and parsed `.csv` | `data/intermediate/spain/results/` | Yes | Produced by `code/spain/`; aggregated estimates only (variance components, N, moments) |
| Derived from MCVL: descriptive statistics | Stata `.log` files and parsed `.csv` | `data/intermediate/spain/descriptive_stats/` | Yes | Produced by `code/spain/`; aggregated counts and summary statistics only |
| Unemployment rate, total (% of labour force, national estimate), Spain, 1991–2025 | `API_SL.UEM.TOTL.NE.ZS_DS2_en_csv_v2_78532.csv` | `data/aggregate/` | Yes | [World Bank, 2026](#ref-wb-unemp) |
| Real GDP growth, Germany, Spain and EU, 1980–2031 | `imf-dm-export-20261118.xls` | `data/aggregate/` | Yes | [IMF](#ref-imf-gdp) |

### Access to the restricted data

How to request the SIAB and the MCVL, the conditions of access, and where to
place the files are described in [`data/raw/README.md`](data/raw/README.md).

### Limitations

Without access to the SIAB and the MCVL, a replicator can rebuild every table
and generated figure in the paper from the shipped intermediate output, but
cannot re-run the Stata stage or the Spanish sample-selection estimation
(`sample_selection_spain.py`).

## Data References

- <a id="ref-wb-unemp"></a>World Bank. 2026. “Unemployment, total (% of total labor force) (national estimate)” (SL.UEM.TOTL.NE.ZS). *World Development Indicators*, last updated 11 November 2026. Washington, DC: World Bank. https://data.worldbank.org/indicator/SL.UEM.TOTL.NE.ZS. Accessed on 12 November 2026.
- Graf, Tobias; Grießemer, Stephan; Köhler, Markus; Lehnert, Claudia; Moczall, Andreas; Oertel, Martina; Schmucker, Alexandra; Schneider, Andreas; Seth, Stefan; Thomsen, Ulrich; vom Berge, Philipp (2023): "Weakly anonymous Version of the Sample of Integrated Labour Market Biographies (SIAB) – Version 7521 v1". Research Data Centre of the Federal Employment Agency (BA) at the Institute for Employment Research (IAB). DOI: 10.5164/IAB.SIAB7521.de.en.v1
The data access was provided via on-site use at the Research Data Centre (FDZ) of the German Federal Employment Agency (BA) at the Institute for Employment Research (IAB)  and subsequently remote data access. Accessed on 7 July 2026.
- Dirección General de Ordenación de la Seguridad Social (DGOSS). 2024. *Muestra Continua de Vidas Laborales con Datos Fiscales (MCVL-CDF)*, waves 2005–2023. Madrid: Ministerio de Inclusión, Seguridad Social y Migraciones. Obtained under a data-use agreement; not publicly available. Access: see [`data/raw/README.md`](data/raw/README.md). Accessed on 18 March 2025.
- <a id="ref-imf-gdp"></a>International Monetary Fund (IMF). 2026. *World Economic Outlook Database, October 2026*: Real GDP growth (annual percent change) (NGDP_RPCH). https://www.imf.org/external/datamapper/NGDP_RPCH@WEO/DEU/ESP/EU. Accessed on 18 November 2026.

## Software Citations

- Python Software Foundation. Python 3.12. https://www.python.org
- The pandas development team. pandas 2.2.3. https://doi.org/10.5281/zenodo.3509134. McKinney, W. 2010. "Data Structures for Statistical Computing in Python." *Proceedings of the 9th Python in Science Conference*: 56–61.
- Harris, C. R., et al. 2020. "Array Programming with NumPy." *Nature* 585: 357–362. https://doi.org/10.1038/s41586-020-2649-2
- Virtanen, P., et al. 2020. "SciPy 1.0: Fundamental Algorithms for Scientific Computing in Python." *Nature Methods* 17: 261–272. https://doi.org/10.1038/s41592-019-0686-2
- Hunter, J. D. 2007. "Matplotlib: A 2D Graphics Environment." *Computing in Science & Engineering* 9(3): 90–95. https://doi.org/10.1109/MCSE.2007.55
- Waskom, M. L. 2021. "seaborn: Statistical Data Visualization." *Journal of Open Source Software* 6(60): 3021. https://doi.org/10.21105/joss.03021
- The xlrd developers. xlrd 2.0.1. https://github.com/python-excel/xlrd
- StataCorp. 2021. *Stata Statistical Software: Release 17*. College Station, TX: StataCorp LLC.

## Contact

For questions about the code, please contact Cristina Lafuente (clm96@bath.ac.uk) or Jenny Peters (jenny.peters@ed.ac.uk).
