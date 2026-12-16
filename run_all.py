#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""TempCycle - master replication script (Python stage).

    "So alike, yet so different: A non-parametric variance decomposition
     of unstable employment cycles"
    Guell, Lafuente, Peters, Sanchez, Turon

This script is the single entry point. It runs, in order:

  [NO-GERMANY-STAGE COMMENTED OUT] old text of step 1:
  #  1. Stata stage (Spain, Germany): `code/<country>/master.do`, but only if a
  #     Stata executable is on PATH (or $TEMPCYCLE_STATA) AND the restricted
  #     microdata are in place (Germany: only inside the FDZ, $TEMPCYCLE_FDZ=1).
  #     Otherwise the stage is skipped with a message.
  [NO-GERMANY-STAGE ADDED] new text of step 1:
  1. Stata stage (Spain only): `code/spain/master.do`, but only if a Stata
     executable is on PATH (or $TEMPCYCLE_STATA) AND the MCVL is in place.
     Otherwise the stage is skipped with a message. The German Stata code
     (`code/germany/`) only runs inside the FDZ, so it is never tried here;
     the shipped German logs in `data/intermediate/germany/` are used.
  [NO-GERMANY-STAGE ADDED END]
  2. Python stage: turns the Stata decomposition and descriptive-statistics
     output in `data/intermediate/` into the LaTeX tables and figures.

Every skip is reported and the script still exits 0; it exits 1 only if a
step that did run fails. See `data/raw/README.md` for how to obtain the
SIAB (Germany) and the MCVL (Spain).

Run from the repository root:

    python run_all.py

Without microdata or Stata, every Python step runs against the intermediate
files that ship with this package, so all tables and figures are rebuilt --
with one exception (the Spain GMM re-estimation), flagged REQUIRES_RAW below.
"""

import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# Steps run with cwd=ROOT, so the scripts' relative paths resolve.
#   script, description, expected output, needs_restricted_microdata
STEPS = [
    # >>>>>>>>>>>>>>>>>>>>>>>>> [TABLE-REORG COMMENTED OUT] >>>>>>>>>>>>>>>>>>>>>>>>>
    # Old entries: these scripts no longer write the combined .tex files.
    # ("code/python/results_tables.py",
    #  "Decomposition tables -> output/tables/results_tables.tex",
    #  "output/tables/results_tables.tex",
    #  False),
    # ("code/python/descriptive_stats_tables.py",
    #  "Descriptive statistics -> output/tables/descriptive_stats_tables.tex",
    #  "output/tables/descriptive_stats_tables.tex",
    #  False),
    # <<<<<<<<<<<<<<<<<<<<<<< [TABLE-REORG COMMENTED OUT END] <<<<<<<<<<<<<<<<<<<<<<<
    # >>>>>>>>>>>>>>>>>>>>>>>>>>>> [TABLE-REORG ADDED] >>>>>>>>>>>>>>>>>>>>>>>>>>>>
    ("code/python/results_tables.py",
     "Decomposition tables -> output/tables/fragments/",
     "output/tables/main_tables.tex",  # fragments are deleted once assembled
     False),
    ("code/python/descriptive_stats_tables.py",
     "Descriptive statistics -> output/tables/fragments/",
     "output/tables/main_tables.tex",  # fragments are deleted once assembled
     False),
    # <<<<<<<<<<<<<<<<<<<<<<<<<<< [TABLE-REORG ADDED END] <<<<<<<<<<<<<<<<<<<<<<<<<<
    ("code/python/sample_selection_germany.py",
     "Sample selection, Germany (discrete 2x2 GMM)",
     # [JSON-TO-DATA] was "output/sample_selection/selection_germany.json"
     "data/intermediate/selection_germany.json",
     False),
    ("code/python/sample_selection_spain.py",
     "Sample selection, Spain (discrete 2x2 GMM)",
     # [JSON-TO-DATA] was "output/sample_selection/selection_spain.json"
     "data/intermediate/selection_spain.json",
     True),
    # >>>>>>>>>>>>>>>>>>>>>>>>> [TABLE-REORG COMMENTED OUT] >>>>>>>>>>>>>>>>>>>>>>>>>
    # ("code/python/sample_selection_tables.py",
    #  "Sample-selection tables -> output/tables/sample_selection_tables.tex",
    #  "output/tables/sample_selection_tables.tex",
    #  False),
    # <<<<<<<<<<<<<<<<<<<<<<< [TABLE-REORG COMMENTED OUT END] <<<<<<<<<<<<<<<<<<<<<<<
    # >>>>>>>>>>>>>>>>>>>>>>>>>>>> [TABLE-REORG ADDED] >>>>>>>>>>>>>>>>>>>>>>>>>>>>
    ("code/python/sample_selection_tables.py",
     "Sample-selection tables -> output/tables/fragments/",
     "output/tables/main_tables.tex",  # fragments are deleted once assembled
     False),
    ("code/python/assemble_tables.py",
     "Assemble paper tables -> output/tables/main_tables.tex + appendix_tables.tex",
     "output/tables/appendix_tables.tex",
     False),
    # <<<<<<<<<<<<<<<<<<<<<<<<<<< [TABLE-REORG ADDED END] <<<<<<<<<<<<<<<<<<<<<<<<<<
    ("code/python/results_interpretation_figures.py",
     "Expected-remaining-duration figures -> output/figures/*.png",
     # [FIGURE-REORG] was "output/figures/het_DD_base_a.png"
     "output/figures/figure_A01.png",
     False),
    ("code/python/sample_selection_figures.py",
     "Spain sample-selection figures (from shipped estimates)",
     # [SCRATCH-CLEANUP] was "output/sample_selection/type_grid_2x2.png"; that
     # folder is deleted at the end of the run, so check the paper figure instead.
     "output/figures/figure_06.png",
     False),
      ("code/python/plot_atypical.py",
     "Atypical employment incidence figure -> data/aggregate/",
     # [FIGURE-REORG] was "output/figures/atypical_incidence_by_year.png"
     "output/figures/figure_01.png",
     False),
    # >>>>>>>>>>>>>>>>>>>>>>>> [SIMULATION-FIGURE ADDED] >>>>>>>>>>>>>>>>>>>>>>>>
    # Methodological Appendix simulation figure. Pure simulation: it needs no
    # data at all, so it runs even on a checkout with no microdata and no
    # aggregate series.
    ("code/python/simulation_figures.py",
     "Method simulation figure -> output/figures/simulation2.{eps,png}",
     "output/figures/simulation2.eps",
     False),
    # <<<<<<<<<<<<<<<<<<<<<< [SIMULATION-FIGURE ADDED END] <<<<<<<<<<<<<<<<<<<<<<
]


# ---------------------------------------------------------------------------
# Stage 1 (Stata). Runs only when BOTH a Stata executable and the restricted
# microdata are present; otherwise it is skipped with a message and the
# shipped intermediate output in data/intermediate/ is used instead, so the
# script still exits 0.
#   name, folder, master do-file, data marker, extra env requirement
# ---------------------------------------------------------------------------
STATA_CANDIDATES = ["stata-mp", "stata-se", "stata", "StataMP", "StataSE"]

# >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>> [RAW-PATHS ADDED] >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
# Folder holding the MCVL (with its 2021/ subfolder) and the duration CSVs.
# Must match raw_dir and dur_dir in code/spain/master.do and DUR_DIR in
# code/python/sample_selection_spain.py.
# >>>>>>>>>>>>>>>>>>>>>>>>>> [LOCAL-RAW-PATH COMMENTED OUT] >>>>>>>>>>>>>>>>>>>>>>>>>>
# Temporary local folder used for the test run (MCVL and duration CSVs in one
# place). To use it again, un-comment this line, set SPAIN_DUR_DIR below to
# the same folder, and comment out the REPO-RAW-PATH ADDED block.
# SPAIN_RAW_DIR = Path("/Users/darasoboleva/TempRawMCVL")
# SPAIN_DUR_DIR = SPAIN_RAW_DIR
# <<<<<<<<<<<<<<<<<<<<<<<< [LOCAL-RAW-PATH COMMENTED OUT END] <<<<<<<<<<<<<<<<<<<<<<<<
# >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>> [REPO-RAW-PATH ADDED] >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
# Back to the folders inside the repository (see data/raw/README.md).
SPAIN_RAW_DIR = ROOT / "data" / "raw" / "spain" / "rawfiles"
SPAIN_DUR_DIR = ROOT / "data" / "raw" / "spain" / "duration"
# <<<<<<<<<<<<<<<<<<<<<<<<<<<< [REPO-RAW-PATH ADDED END] <<<<<<<<<<<<<<<<<<<<<<<<<<<<
# <<<<<<<<<<<<<<<<<<<<<<<<<<<<< [RAW-PATHS ADDED END] <<<<<<<<<<<<<<<<<<<<<<<<<<<<<

STATA_STAGES = [
    # Spain: MCVL placed as described in data/raw/README.md.
    # >>>>>>>>>>>>>>>>>>>>>>>>>>> [RAW-PATHS COMMENTED OUT] >>>>>>>>>>>>>>>>>>>>>>>>>>>
    # ("Spain (MCVL)", "code/spain", "master.do",
    #  ROOT / "data" / "raw" / "spain" / "rawfiles" / "2021", None),
    # <<<<<<<<<<<<<<<<<<<<<<<<< [RAW-PATHS COMMENTED OUT END] <<<<<<<<<<<<<<<<<<<<<<<<<
    # >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>> [RAW-PATHS ADDED] >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
    ("Spain (MCVL)", "code/spain", "master.do",
     SPAIN_RAW_DIR / "2021", None),
    # <<<<<<<<<<<<<<<<<<<<<<<<<<<<< [RAW-PATHS ADDED END] <<<<<<<<<<<<<<<<<<<<<<<<<<<<<
    # >>>>>>>>>>>>>>>>>>>>>>>>>>> [NO-GERMANY-STAGE COMMENTED OUT] >>>>>>>>>>>>>>>>>>>>>>>>>>>
    # The SIAB is never available outside the FDZ, so run_all.py no longer
    # checks for or tries the Germany stage. To restore, un-comment these lines.
    # # Germany: the SIAB never leaves the FDZ, so this stage is opt-in and only
    # # meaningful inside the FDZ/JoSuA environment (set TEMPCYCLE_FDZ=1 there).
    # ("Germany (SIAB)", "code/germany", "master.do",
    #  None, "TEMPCYCLE_FDZ"),
    # <<<<<<<<<<<<<<<<<<<<<<<<< [NO-GERMANY-STAGE COMMENTED OUT END] <<<<<<<<<<<<<<<<<<<<<<<<<
]

# >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>> [SCRATCH-CLEANUP ADDED] >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
SCRATCH_DIRS = ["output/intermediate", "output/sample_selection"]
# <<<<<<<<<<<<<<<<<<<<<<<<<<<<< [SCRATCH-CLEANUP ADDED END] <<<<<<<<<<<<<<<<<<<<<<<<<<<<<

# Fresh Stata logs written by the Spain pipeline -> where the Python stage reads them.
SPAIN_LOG_SYNC = [("code/spain/results", "data/intermediate/spain/results"),
                  ("code/spain/descriptive_stats", "data/intermediate/spain/descriptive_stats")]


def find_stata():
    """Stata executable: $TEMPCYCLE_STATA if set, else the first of STATA_CANDIDATES on PATH."""
    override = os.environ.get("TEMPCYCLE_STATA")
    if override:
        return shutil.which(override) or (override if Path(override).exists() else None)
    for name in STATA_CANDIDATES:
        found = shutil.which(name)
        if found:
            return found
    return None


def stata_log_has_error(log_path):
    """`stata -b` exits 0 even when a do-file fails; a failure leaves a line `r(<code>);`."""
    if not log_path.exists():
        return True
    return any(re.match(r"^r\(\d+\);", line) for line in log_path.read_text(errors="ignore").splitlines())


def run_stata_stage(name, folder, master, stata_exe):
    """Run one master do-file in batch mode from its own folder; return True on success."""
    print(f"\n{'=' * 78}\n>>> Stata stage: {name}\n    ({folder}/{master})\n{'=' * 78}", flush=True)
    t0 = time.time()
    workdir = ROOT / folder
    subprocess.run([stata_exe, "-b", "do", master], cwd=workdir)
    log_path = workdir / (Path(master).stem + ".log")
    ok = not stata_log_has_error(log_path)
    print(f"\n    {'OK' if ok else 'FAILED (see ' + str(log_path) + ')'} ({time.time() - t0:.1f}s)", flush=True)
    return ok


def sync_spain_logs():
    """Copy fresh Spain logs over the shipped ones; say so, since this overwrites them."""
    for src_rel, dst_rel in SPAIN_LOG_SYNC:
        src, dst = ROOT / src_rel, ROOT / dst_rel
        if not src.is_dir():
            continue
        logs = list(src.glob("*.log"))
        for log in logs:
            shutil.copy2(log, dst / log.name)
        print(f"    Replaced {len(logs)} shipped log(s) in {dst_rel}/ with fresh Stata output.")


def run_stata_stages():
    """Run every Stata stage whose prerequisites are present; return (failed, skipped) names."""
    failed, skipped = [], []
    stata_exe = find_stata()
    for name, folder, master, data_marker, env_flag in STATA_STAGES:
        reasons = []
        if stata_exe is None:
            reasons.append("no Stata executable on PATH (set TEMPCYCLE_STATA to override)")
        if data_marker is not None and not data_marker.is_dir():
            reasons.append(f"restricted microdata not found at {data_marker.relative_to(ROOT)}")
        if env_flag is not None and not os.environ.get(env_flag):
            reasons.append(f"environment variable {env_flag} not set (FDZ-only stage)")
        if reasons:
            print(f"\n--- SKIPPED Stata stage: {name}")
            for reason in reasons:
                print(f"    - {reason}")
            print("    Shipped output in data/intermediate/ is used instead.", flush=True)
            skipped.append(name)
            continue
        if run_stata_stage(name, folder, master, stata_exe):
            if name.startswith("Spain"):
                sync_spain_logs()
        else:
            failed.append(name)
    return failed, skipped

# Inputs that only exist if the user has placed restricted microdata.
# >>>>>>>>>>>>>>>>>>>>>>>>>>> [RAW-PATHS COMMENTED OUT] >>>>>>>>>>>>>>>>>>>>>>>>>>>
# RAW_MARKER = ROOT / "data" / "raw" / "spain" / "duration"
# <<<<<<<<<<<<<<<<<<<<<<<<< [RAW-PATHS COMMENTED OUT END] <<<<<<<<<<<<<<<<<<<<<<<<<
# >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>> [RAW-PATHS ADDED] >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
# The duration CSVs now sit in SPAIN_RAW_DIR next to the MCVL. That folder
# exists before Stata has written them, so check for one of the CSVs that
# sample_selection_spain.py reads instead of for the folder.
# >>>>>>>>>>>>>>>>>>>>>>>>>> [LOCAL-RAW-PATH COMMENTED OUT] >>>>>>>>>>>>>>>>>>>>>>>>>>
# RAW_MARKER = SPAIN_RAW_DIR / "dur_2011_T_1obs_unfin_v21.csv"
# <<<<<<<<<<<<<<<<<<<<<<<< [LOCAL-RAW-PATH COMMENTED OUT END] <<<<<<<<<<<<<<<<<<<<<<<<
# >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>> [REPO-RAW-PATH ADDED] >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
RAW_MARKER = SPAIN_DUR_DIR / "dur_2011_T_1obs_unfin_v21.csv"
# <<<<<<<<<<<<<<<<<<<<<<<<<<<< [REPO-RAW-PATH ADDED END] <<<<<<<<<<<<<<<<<<<<<<<<<<<<
# <<<<<<<<<<<<<<<<<<<<<<<<<<<<< [RAW-PATHS ADDED END] <<<<<<<<<<<<<<<<<<<<<<<<<<<<<


def run_step(script, description):
    print(f"\n{'=' * 78}\n>>> {description}\n    ({script})\n{'=' * 78}", flush=True)
    t0 = time.time()
    result = subprocess.run([sys.executable, script], cwd=ROOT)
    dt = time.time() - t0
    if result.returncode != 0:
        print(f"\n!!! {script} FAILED (exit {result.returncode}) after {dt:.1f}s",
              flush=True)
        return False
    print(f"\n    OK ({dt:.1f}s)", flush=True)
    return True


def main():
    print("TempCycle - replication (Stata stage if possible, then Python stage)")
    failed, skipped = [], []

    # >>>>>>>>>>>>>>>>>>>>>>>>>>>> [BC-CONTROLS ADDED] >>>>>>>>>>>>>>>>>>>>>>>>>>>>
    # Build data/aggregate/bc_controls_ext.csv BEFORE the Stata stage, because
    # code/spain/create_cycle_controls.do (called by Main_harmonized.do) reads it.
    bc_script = "code/python/build_bc_controls.py"
    if not run_step(bc_script, "Business-cycle controls -> data/aggregate/bc_controls_ext.csv"):
        failed.append(bc_script)
    # <<<<<<<<<<<<<<<<<<<<<<<<<<< [BC-CONTROLS ADDED END] <<<<<<<<<<<<<<<<<<<<<<<<<<

    stata_failed, stata_skipped = run_stata_stages()
    failed.extend(stata_failed)

    # >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>> [SCRATCH-CLEANUP ADDED] >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
    # Scratch folders the Python steps write into (temporary German CSVs, and
    # sample-selection PNGs not used in the paper). Created here, deleted at the
    # end of the run (see below). To undo: delete both SCRATCH-CLEANUP blocks.
    for scratch in SCRATCH_DIRS:
        (ROOT / scratch).mkdir(parents=True, exist_ok=True)
    # <<<<<<<<<<<<<<<<<<<<<<<<<<<<< [SCRATCH-CLEANUP ADDED END] <<<<<<<<<<<<<<<<<<<<<<<<<<<<<

    for script, description, _output, needs_raw in STEPS:
        if not (ROOT / script).exists():
            print(f"!!! missing script: {script}")
            failed.append(script)
            continue

        # >>>>>>>>>>>>>>>>>>>>>>>>> [RAW-PATHS COMMENTED OUT] >>>>>>>>>>>>>>>>>>>>>>>>>
        # if needs_raw and not RAW_MARKER.is_dir():
        # <<<<<<<<<<<<<<<<<<<<<<< [RAW-PATHS COMMENTED OUT END] <<<<<<<<<<<<<<<<<<<<<<<
        # >>>>>>>>>>>>>>>>>>>>>>>>>>>>>> [RAW-PATHS ADDED] >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
        if needs_raw and not RAW_MARKER.is_file():
        # <<<<<<<<<<<<<<<<<<<<<<<<<<< [RAW-PATHS ADDED END] <<<<<<<<<<<<<<<<<<<<<<<<<<<
            print(f"\n{'=' * 78}\n--- SKIPPED: {description}\n    ({script})")
            print("    This step needs restricted Spanish microdata (MCVL), which")
            print("    is not distributed with this package. The fitted estimates it")
            print("    would produce ship pre-computed at")
            # [JSON-TO-DATA] was: print("    output/sample_selection/selection_spain.json, so the step")
            print("    data/intermediate/selection_spain.json, so the step")
            print("    below still builds the paper's table.")
            print("    See data/raw/README.md to obtain the MCVL.")
            print('=' * 78, flush=True)
            skipped.append(script)
            continue

        if not run_step(script, description):
            failed.append(script)

    print(f"\n{'=' * 78}\nSUMMARY\n{'=' * 78}")
    # >>>>>>>>>>>>>>>>>>>>>>>>>>>> [BC-CONTROLS ADDED] >>>>>>>>>>>>>>>>>>>>>>>>>>>>
    bc_status = "FAILED" if bc_script in failed else (
        "ok" if (ROOT / "data/aggregate/bc_controls_ext.csv").exists() else "ran, output missing")
    print(f"  [{bc_status:>22}]  {Path(bc_script).name:<30} -> data/aggregate/bc_controls_ext.csv")
    # <<<<<<<<<<<<<<<<<<<<<<<<<<< [BC-CONTROLS ADDED END] <<<<<<<<<<<<<<<<<<<<<<<<<<
    for script, _description, output, _needs_raw in STEPS:
        if script in skipped:
            status = "skipped (no microdata)"
        elif script in failed:
            status = "FAILED"
        elif (ROOT / output).exists():
            status = "ok"
        else:
            status = "ran, output missing"
        print(f"  [{status:>22}]  {Path(script).name:<30} -> {output}")

    for name in stata_skipped:
        print(f"  [{'skipped (no Stata/data)':>22}]  Stata stage: {name}")

    # >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>> [SCRATCH-CLEANUP ADDED] >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
    # Delete the scratch folders so output/ only holds figures/ and tables/.
    for scratch in SCRATCH_DIRS:
        shutil.rmtree(ROOT / scratch, ignore_errors=True)
    print(f"\n  Deleted scratch folders: {', '.join(SCRATCH_DIRS)}")
    # <<<<<<<<<<<<<<<<<<<<<<<<<<<<< [SCRATCH-CLEANUP ADDED END] <<<<<<<<<<<<<<<<<<<<<<<<<<<<<

    if failed:
        print(f"\n{len(failed)} step(s) failed: {', '.join(failed)}")
        sys.exit(1)
    if skipped:
        print(f"\nCompleted. {len(skipped)} Python step(s) skipped for lack of restricted "
              f"microdata; all paper tables were still produced.")
    else:
        print("\nAll steps completed successfully.")


if __name__ == "__main__":
    main()
