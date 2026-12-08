*
* TempCycle - Spain master do-file
* "So alike, yet so different: A non-parametric variance decomposition of
*  unstable employment cycles" - Güell, Lafuente, Peters, Sánchez, Turon
*
* Runs the full Spain pipeline from formatting the MCVL panel to the
* Stata .log files that the root-level Python scripts parse into the paper
* tables (results_tables.py and descriptive_stats_tables.py).
*
* * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * *
*
* YOU NEED THE MICRODATA TO RUN THIS FILE
* ---------------------------------------
* The MCVL is confidential and is NOT distributed with this replication
* package. Everything downstream of it -- the aggregated .log output this
* pipeline produces -- ships in data/intermediate/spain/, so the paper's
* tables can be rebuilt with `python run_all.py` WITHOUT running this file.
* Run this file only if you have obtained the microdata yourself.
*
* WHAT TO REQUEST
*   Muestra Continua de Vidas Laborales (MCVL) con datos fiscales,
*   2021 edition. Three components are needed:
*       MCVL2021PERSONAL_CDF.txt            (personal records)
*       MCVL2021PRESTAC_CDF.txt             (benefits / pensions)
*       MCVL2021AFILIAD1_CDF.txt .. 4       (affiliation records)
*   Older editions name these PERSANON.trs, PREANON.trs and AFILANON<i>.trs;
*   format_all.do detects and handles both conventions.
*
* WHERE TO REQUEST IT
*   Ministerio de Inclusion, Seguridad Social y Migraciones, through the
*   Seguridad Social "Portal del Dato" (its data platform for academic
*   institutions and researchers). Eligibility is limited to non-commercial
*   scientific research on social protection. Accredited on-site research
*   rooms also exist in Madrid, Barcelona and Albacete. Confirm the current
*   application form and turnaround on the portal before applying.
*   See data/raw/README.md in this package for the full details.
*
* >>>>>>>>>>>>>>>>>>>>>>>>>>> [RAW-PATHS COMMENTED OUT] >>>>>>>>>>>>>>>>>>>>>>>>>>>
* WHERE TO SAVE IT
*   Put the three components in a year-named folder under rawfiles/:
*       <spain_dir>/rawfiles/2021/MCVL2021PERSONAL_CDF.txt
*       <spain_dir>/rawfiles/2021/MCVL2021PRESTAC_CDF.txt
*       <spain_dir>/rawfiles/2021/MCVL2021AFILIAD1_CDF.txt   (through 4)
*   This pipeline then writes, and you must NOT redistribute:
*       <spain_dir>/rawfiles/MCVL_2021_retro.dta   (formatted panel)
*       <spain_dir>/baseline_SE_21.dta             (estimation sample)
* <<<<<<<<<<<<<<<<<<<<<<<<< [RAW-PATHS COMMENTED OUT END] <<<<<<<<<<<<<<<<<<<<<<<<<
* >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>> [RAW-PATHS ADDED] >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
* WHERE TO SAVE IT
*   Put the three components in a year-named folder under data/raw/spain/rawfiles/
*   (paths from the repository root):
*       data/raw/spain/rawfiles/2021/MCVL2021PERSONAL_CDF.txt
*       data/raw/spain/rawfiles/2021/MCVL2021PRESTAC_CDF.txt
*       data/raw/spain/rawfiles/2021/MCVL2021AFILIAD1_CDF.txt   (through 4)
*   This pipeline then writes, and you must NOT redistribute:
*       data/raw/spain/rawfiles/MCVL_2021_retro.dta   (formatted panel)
*       data/raw/spain/duration/dur_*.csv             (per-spell duration extracts)
*       data/raw/spain/baseline_SE_21.dta             (estimation sample)
* <<<<<<<<<<<<<<<<<<<<<<<<<<<<< [RAW-PATHS ADDED END] <<<<<<<<<<<<<<<<<<<<<<<<<<<<<
*
* * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * *

* Stata release. Set to 17 to match code/germany/master.do; the release the
* Spanish results were originally produced with is not recorded in the
* original files -- confirm before submission.
version 17
clear all
set more off
* >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>> [LINESIZE ADDED] >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
* Batch mode (stata -b, used by run_all.py) defaults to 79-character lines,
* which splits wide tabstat tables into two blocks in the logs; the Python
* parsers only read the first block (e.g. days_p~l and days_tu were lost from
* desstats_sple_id_basic2011_classic.log). Use wide lines, as in the original
* interactive runs. To undo: delete this block.
set linesize 255
* <<<<<<<<<<<<<<<<<<<<<<<<<<<<< [LINESIZE ADDED END] <<<<<<<<<<<<<<<<<<<<<<<<<<<<<

* ---------------------------------------------------------------------------
* 0. Settings - EDIT THESE
* ---------------------------------------------------------------------------

* Path to this spain/ folder. Must be set: the do-files use relative paths
* (e.g. rawfiles/..., ../../data/aggregate/...) so Stata's working dir has to
* be here. EDIT THIS to the code/spain/ folder of your checkout.
* 2026-10-20: hard-coded placeholder commented out, not deleted. run_all.py
* launches this file from code/spain/, so default to the working directory;
* set the global yourself beforehand to override.
* global spain_dir = "/path/to/TempCycle-replication/code/spain"
if "${spain_dir}" == "" global spain_dir = "`c(pwd)'"
cd "${spain_dir}"

* >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>> [RAW-PATHS ADDED] >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
* Where the restricted MCVL data live (outside code/, see data/raw/README.md).
* Paths are relative to code/spain/. Set the globals yourself beforehand to
* override.
*   raw_dir : MCVL .txt files (in a 2021/ subfolder) and the .dta files made
*             from them (format_all.do, main_retro.do, baseline_SE.do)
*   dur_dir : per-spell duration extracts (Main_harmonized.do, Main_Export1obs.do),
*             read by code/python/sample_selection_spain.py
*   sample_dir : estimation sample baseline_SE_21.dta (written by baseline_SE.do,
*             read by Main_harmonized.do, Descriptive_stats_main.do,
*             incidence_atypical.do, Main_Export1obs.do)
* >>>>>>>>>>>>>>>>>>>>>>>>>>> [LOCAL-RAW-PATH COMMENTED OUT] >>>>>>>>>>>>>>>>>>>>>>>>>>>
* Temporary local folder used for the test run. To use it again, un-comment
* these three lines and comment out the REPO-RAW-PATH ADDED block below.
// if "${raw_dir}" == "" global raw_dir = "/Users/darasoboleva/TempRawMCVL"
// if "${dur_dir}" == "" global dur_dir = "/Users/darasoboleva/TempRawMCVL"
// if "${sample_dir}" == "" global sample_dir = "/Users/darasoboleva/TempRawMCVL"
* <<<<<<<<<<<<<<<<<<<<<<<<< [LOCAL-RAW-PATH COMMENTED OUT END] <<<<<<<<<<<<<<<<<<<<<<<<<
* >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>> [REPO-RAW-PATH ADDED] >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
* Back to the folders inside the repository (see data/raw/README.md).
* (The earlier commented-out raw_dir line tested ${dur_dir} by mistake; fixed here.)
if "${raw_dir}" == "" global raw_dir = "../../data/raw/spain/rawfiles"
if "${dur_dir}" == "" global dur_dir = "../../data/raw/spain/duration"
if "${sample_dir}" == "" global sample_dir = "../../data/raw/spain"
* <<<<<<<<<<<<<<<<<<<<<<<<<<<<< [REPO-RAW-PATH ADDED END] <<<<<<<<<<<<<<<<<<<<<<<<<<<<<
capture mkdir "${dur_dir}"
* <<<<<<<<<<<<<<<<<<<<<<<<<<<<< [RAW-PATHS ADDED END] <<<<<<<<<<<<<<<<<<<<<<<<<<<<<

* ---------------------------------------------------------------------------
* 0. Clean dataset
* ---------------------------------------------------------------------------
* clean dataset
run "main_retro.do"

* ---------------------------------------------------------------------------
* 1. Baseline sample
* ---------------------------------------------------------------------------

run "baseline_SE.do"

* ---------------------------------------------------------------------------
* >>>>>>>>>>>>>>>>>>>>>>>>>>> [RAW-PATHS COMMENTED OUT] >>>>>>>>>>>>>>>>>>>>>>>>>>>
* Main_harmonized.do writes to results/, not results/v21/.
* * 2. Variance decomposition  ->  results/v21/results*_T_harm.log
* ---------------------------------------------------------------------------
* <<<<<<<<<<<<<<<<<<<<<<<<< [RAW-PATHS COMMENTED OUT END] <<<<<<<<<<<<<<<<<<<<<<<<<
* >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>> [RAW-PATHS ADDED] >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
* 2. Variance decomposition  ->  results/results*_T_harm.log
* ---------------------------------------------------------------------------
* <<<<<<<<<<<<<<<<<<<<<<<<<<<<< [RAW-PATHS ADDED END] <<<<<<<<<<<<<<<<<<<<<<<<<<<<<
* Main_harmonized.do loops over years and sample splits (no-outliers, by sex,
* by age, by education, business-cycle controls, quits) and writes one log per
* specification. Make sure the output folder exists.

capture mkdir "results"
* >>>>>>>>>>>>>>>>>>>>>>>>>>> [RAW-PATHS COMMENTED OUT] >>>>>>>>>>>>>>>>>>>>>>>>>>>
* capture mkdir "results/v21"
* <<<<<<<<<<<<<<<<<<<<<<<<< [RAW-PATHS COMMENTED OUT END] <<<<<<<<<<<<<<<<<<<<<<<<<
* >>>>>>>>>>>>>>>>>>>>>>>>>>> [RUN-TO-DO COMMENTED OUT] >>>>>>>>>>>>>>>>>>>>>>>>>>>
* `run` hides all output, so the result logs opened inside came out empty.
* To restore, un-comment this line and delete the ADDED block below.
* run "Main_harmonized.do"
* <<<<<<<<<<<<<<<<<<<<<<<<< [RUN-TO-DO COMMENTED OUT END] <<<<<<<<<<<<<<<<<<<<<<<<<
* >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>> [RUN-TO-DO ADDED] >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
do "Main_harmonized.do"
* <<<<<<<<<<<<<<<<<<<<<<<<<<<<< [RUN-TO-DO ADDED END] <<<<<<<<<<<<<<<<<<<<<<<<<<<<<
* >>>>>>>>>>>>>>>>>>>>>>>>>>> [RAW-PATHS COMMENTED OUT] >>>>>>>>>>>>>>>>>>>>>>>>>>>
* di as txt "Stage 2 done: see results/v21/."
* <<<<<<<<<<<<<<<<<<<<<<<<< [RAW-PATHS COMMENTED OUT END] <<<<<<<<<<<<<<<<<<<<<<<<<
* >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>> [RAW-PATHS ADDED] >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
di as txt "Stage 2 done: see results/."
* <<<<<<<<<<<<<<<<<<<<<<<<<<<<< [RAW-PATHS ADDED END] <<<<<<<<<<<<<<<<<<<<<<<<<<<<<

* ---------------------------------------------------------------------------
* 3. Descriptive statistics  ->  descriptive_stats/desstats_*2011.log
* ---------------------------------------------------------------------------
* Descriptive_stats_main.do produces the three logs used by the main paper
* descriptive tables. incidence_atypical.do adds the by-year incidence log that
* Figure 1 is drawn from. For the full original set of descriptives, see
* Descriptive_stats_long.do (kept for reference, not part of this package).
* [EXTRA-MOVE] Descriptive_stats_long.do is now in extra/, with the other
* do-files the pipeline does not run.

capture mkdir "descriptive_stats"
* >>>>>>>>>>>>>>>>>>>>>>>>>>> [RUN-TO-DO COMMENTED OUT] >>>>>>>>>>>>>>>>>>>>>>>>>>>
* `run` hides all output, so the descriptive logs opened inside came out empty.
* To restore, un-comment these lines and delete the ADDED block below.
* run "Descriptive_stats_main.do"
* run "incidence_atypical.do"
* <<<<<<<<<<<<<<<<<<<<<<<<< [RUN-TO-DO COMMENTED OUT END] <<<<<<<<<<<<<<<<<<<<<<<<<
* >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>> [RUN-TO-DO ADDED] >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
do "Descriptive_stats_main.do"
do "incidence_atypical.do"
* <<<<<<<<<<<<<<<<<<<<<<<<<<<<< [RUN-TO-DO ADDED END] <<<<<<<<<<<<<<<<<<<<<<<<<<<<<
di as txt "Stage 3 done: see descriptive_stats/."

* >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>> [RAW-PATHS ADDED] >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
* ---------------------------------------------------------------------------
* 4. Per-spell duration extracts  ->  data/raw/spain/duration/dur_*_1obs_*.csv
* ---------------------------------------------------------------------------
* Main_Export1obs.do writes the individual-level files that
* code/python/sample_selection_spain.py reads (Tables 8, A.14, A.16 and
* Figure 6), plus hazard_*.log in descriptive_stats/. Runs after stage 3,
* which creates descriptive_stats/. The .csv files must NOT be redistributed.
* [HAZARD-LOGS] The hazard_*.log writes are now commented out in
* Main_Export1obs.do, so it only writes the .csv files.
* >>>>>>>>>>>>>>>>>>>>>>>>>>> [RUN-TO-DO COMMENTED OUT] >>>>>>>>>>>>>>>>>>>>>>>>>>>
* Switched to `do` for consistency with stages 2-3 (this file writes no logs).
* To restore, un-comment this line and delete the ADDED block below.
* run "Main_Export1obs.do"
* <<<<<<<<<<<<<<<<<<<<<<<<< [RUN-TO-DO COMMENTED OUT END] <<<<<<<<<<<<<<<<<<<<<<<<<
* >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>> [RUN-TO-DO ADDED] >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
do "Main_Export1obs.do"
* <<<<<<<<<<<<<<<<<<<<<<<<<<<<< [RUN-TO-DO ADDED END] <<<<<<<<<<<<<<<<<<<<<<<<<<<<<
di as txt "Stage 4 done: see ${dur_dir}/."
* <<<<<<<<<<<<<<<<<<<<<<<<<<<<< [RAW-PATHS ADDED END] <<<<<<<<<<<<<<<<<<<<<<<<<<<<<


di as txt ""
di as txt "All requested Spain stages complete."
di as txt "Now, from the REPO ROOT, run:"
di as txt "    python run_all.py"

