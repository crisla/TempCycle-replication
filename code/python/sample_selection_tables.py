#!/usr/bin/env python3
"""Build the sample-selection LaTeX tables from the JSON emitted by the two
sample-selection scripts, into output/tables/sample_selection_tables.tex.

Inputs (written by sample_selection_discrete.py / sample_selection_germany.py):
    data/intermediate/selection_spain.json      [JSON-TO-DATA: was output/sample_selection/]
    data/intermediate/selection_germany.json    [JSON-TO-DATA: was output/sample_selection/]

Tables produced:
    tab:composition_spain    -- type composition by group & window (Spain)
    tab:composition_germany  -- type composition by group & window (Germany)
    tab:selection_dd         -- selection does not generate duration dependence

[TABLE-REORG NOTE] tab:selection_dd, tab:vdsim_spain and tab:vdsim_germany are
not in the paper and are now commented out in main(). Paper tables from this
script: Table 8, Table 9, A.14, A.15, A.16, A.17 (saved as fragments in
output/tables/fragments/, assembled by assemble_tables.py).

Run from the repo root (after the two sample-selection scripts):
    python sample_selection_tables.py
"""

import json
import os

OUT = "./output/tables/sample_selection_tables.tex"
TYPES = ["HH", "HL", "LH", "LL"]


def _load(country):
    # >>>>>>>>>>>>>>>>>>>>>>>> [JSON-TO-DATA COMMENTED OUT] >>>>>>>>>>>>>>>>>>>>>>>>
    # with open(f"output/sample_selection/selection_{country}.json") as f:
    # <<<<<<<<<<<<<<<<<<<<<< [JSON-TO-DATA COMMENTED OUT END] <<<<<<<<<<<<<<<<<<<<<<
    # >>>>>>>>>>>>>>>>>>>>>>>>>>>>> [JSON-TO-DATA ADDED] >>>>>>>>>>>>>>>>>>>>>>>>>>>>>
    with open(f"data/intermediate/selection_{country}.json") as f:
    # <<<<<<<<<<<<<<<<<<<<<<<<<< [JSON-TO-DATA ADDED END] <<<<<<<<<<<<<<<<<<<<<<<<<<
        return json.load(f)


def _s(x):   # type shares / "Share" column
    return f"{x:.3f}"


def _h(x):   # hazard rates
    return f"{x:.4f}"


def _grp_row(label, g):
    """One data row: label & HH & HL & LH & LL & E[lam] & E[del] & Share."""
    cells = " & ".join(_s(g[t]) for t in TYPES)
    return (f" & {label} & {cells} & {_h(g['Elam'])} & {_h(g['Edel'])} "
            f"& {_s(g['share'])}\\\\")


def composition_table(d):
    # The caption, label, \resizebox and table notes are added by
    # assemble_tables.py, which wraps every fragment in the same float.
    windows = sorted(d["windows"], key=lambda w: w["horizon"])
    body = []
    for j, w in enumerate(windows):
        h = w["horizon"]
        body.append(f"\\multirow{{4}}{{*}}{{{h} yr}}")
        body.append(_grp_row("Population", w["population"]))
        body.append(_grp_row("1 completed spell", w["one_spell"]))
        body.append(_grp_row("2+ completed spells", w["two_spell"]) + "[3pt]")
        rat = w["ratio"]
        ratio_cells = " & ".join(f"\\textit{{{rat[t]:.2f}$\\times$}}" for t in TYPES)
        body.append(" & \\multicolumn{1}{l}{\\textit{Ratio (2+ spells / Pop.)}}\n"
                    f"   & {ratio_cells} & & & \\\\")
        if j < len(windows) - 1:
            body.append("\\midrule")
    body = "\n".join(body)

    return f"""% {d['country']} type composition by sample group and observation window
\\begin{{tabular}}{{llC{{1.2cm}}C{{1.2cm}}C{{1.2cm}}C{{1.2cm}}C{{1.6cm}}C{{1.6cm}}C{{1.2cm}}}}
\\toprule
Window & Group & HH & HL & LH & LL
       & $\\mathbb{{E}}[\\lambda]$ & $\\mathbb{{E}}[\\delta]$ & Share\\\\
\\midrule
{body}
\\bottomrule
\\end{{tabular}}"""


def _dd_panel(d):
    rows = []
    for x in sorted(d["dd"], key=lambda r: r["horizon"]):
        dd = x["dd_share"]
        dd_str = f"$\\phantom{{-}}{dd:.3f}$" if dd >= 0 else f"${dd:.3f}$"
        rows.append(f"{x['horizon']:>2d} & {x['fast_cycler_share']:.2f} & {dd_str} \\\\")
    body = "\n".join(rows)
    return f"""{{\\bfseries {d['country']}}}\\\\[3pt]
\\begin{{tabular}}{{ccc}}
\\toprule
Horizon & Fast-cycler & Duration \\\\
(years) & share & dependence \\\\
\\midrule
{body}
\\bottomrule
\\end{{tabular}}"""


def dd_table(spain, germany):
    return f"""% Selection does not generate duration dependence
\\begin{{table}}[tbp]
\\centering
\\caption{{Selection does not generate duration dependence. Each row simulates the
two-completed-spell estimation sample at the given horizon, using the calibrated
type composition and \\emph{{exponential}} spells (zero duration dependence by
construction), and applies the ABS decomposition. ``Fast-cycler share'' is the
share of high-$\\lambda$ types in the simulated sample; ``Duration dependence'' is
the recovered $\\sigma^{{2}}_{{e}}/\\sigma^{{2}}_{{y}}$.}}
\\label{{tab:selection_dd}}
\\begin{{minipage}}[t]{{0.48\\textwidth}}
\\centering
{_dd_panel(spain)}
\\end{{minipage}}
\\hfill
\\begin{{minipage}}[t]{{0.48\\textwidth}}
\\centering
{_dd_panel(germany)}
\\end{{minipage}}
\\end{{table}}"""


def binshares_table(d):
    # Caption and label are added by assemble_tables.py.
    rows = []
    for w in sorted(d["bin_shares"], key=lambda x: x["horizon"]):
        s = w["shares"]
        rows.append(f"{w['year']}--{d['end_year']} & {w['horizon']:>2d} & "
                    + " & ".join(f"{x:.3f}" for x in s) + " \\\\")
    body = "\n".join(rows)
    return f"""% {d['country']} empirical bin shares by window
\\begin{{tabular}}{{lrrrrrr}}
\\toprule
Window & $T$ (yr) & Bin 0 & Bin 0.5 & Bin 1 & Bin 1.5 & Bin 2\\\\
\\midrule
{body}
\\bottomrule
\\end{{tabular}}"""


def params_table(d):
    # Caption and label are added by assemble_tables.py.
    p = d["params"]
    def dur(x):
        return f"{1.0/x:.1f}" if x > 0 else "--"
    return f"""% {d['country']} parameter estimates
\\begin{{tabular}}{{llrr}}
\\toprule
Parameter & & Estimate & Implied mean dur. (months)\\\\
\\midrule
$\\lambda_H$ & Unstable exit (H type) & {p['lam_H']:.4f} & {dur(p['lam_H'])}\\\\
$\\lambda_L$ & Unstable exit (L type) & {p['lam_L']:.4f} & {dur(p['lam_L'])}\\\\
$\\delta_H$  & Stable exit (H type)   & {p['delta_H']:.4f} & {dur(p['delta_H'])}\\\\
$\\delta_L$  & Stable exit (L type)   & {p['delta_L']:.4f} & {dur(p['delta_L'])}\\\\
\\midrule
$\\pi_{{HH}}$ & Fast cycler     & {p['pi_HH']:.3f} &\\\\
$\\pi_{{HL}}$ & Stable worker   & {p['pi_HL']:.3f} &\\\\
$\\pi_{{LH}}$ & Unstable worker & {p['pi_LH']:.3f} &\\\\
$\\pi_{{LL}}$ & Slow cycler     & {p['pi_LL']:.3f} &\\\\
\\bottomrule
\\end{{tabular}}"""


def params_table_both(spain, germany):
    """Tables 8 and 9 in one: Spain and Germany side by side."""
    ps, pg = spain["params"], germany["params"]

    def dur(x):
        return f"{1.0/x:.1f}" if x > 0 else "--"

    def hazard(sym, label, key):
        return (f"{sym} & {label} & {ps[key]:.4f} & {dur(ps[key])} "
                f"& {pg[key]:.4f} & {dur(pg[key])}\\\\")

    def share(sym, label, key):
        return f"{sym} & {label} & {ps[key]:.3f} & & {pg[key]:.3f} & \\\\"

    return f"""% Spain and Germany parameter estimates
\\begin{{tabular}}{{llcccc}}
\\toprule
 & & \\multicolumn{{2}}{{c}}{{Spain}} & \\multicolumn{{2}}{{c}}{{Germany}} \\\\
\\cmidrule(lr){{3-4}} \\cmidrule(lr){{5-6}}
            & &          & Implied   &          & Implied  \\\\
Parameter   & & Estimate & mean dur. & Estimate & mean dur.\\\\
            & &          & (months)  &          & (months) \\\\
\\midrule
{hazard(r"$\lambda_H$", "Unstable exit (H type)", "lam_H")}
{hazard(r"$\lambda_L$", "Unstable exit (L type)", "lam_L")}
{hazard(r"$\delta_H$ ", "Stable exit (H type)  ", "delta_H")}
{hazard(r"$\delta_L$ ", "Stable exit (L type)  ", "delta_L")}
\\midrule
{share(r"$\pi_{HH}$", "Fast cycler    ", "pi_HH")}
{share(r"$\pi_{HL}$", "Stable worker  ", "pi_HL")}
{share(r"$\pi_{LH}$", "Unstable worker", "pi_LH")}
{share(r"$\pi_{LL}$", "Slow cycler    ", "pi_LL")}
\\bottomrule
\\end{{tabular}}"""


def vdsim_table(d, label):
    rows = []
    for x in sorted(d["dd"], key=lambda r: r["horizon"]):
        rows.append(f"{x['horizon']:>2d} & {x['fast_cycler_share']:.2f} & "
                    f"{x['dd_share']:+.3f} & {x['het_share']:.3f} \\\\")
    body = "\n".join(rows)
    return f"""% {d['country']} variance decomposition in the simulated estimation sample
\\begin{{table}}[tbp]
\\centering
\\caption{{Variance decomposition in the simulated (zero-DD) estimation sample --- {d['country']}}}
\\label{{{label}}}
\\begin{{tabular}}{{rrrr}}
\\toprule
$T$ (yr) & High-$\\lambda$ share & DD share ($\\sigma_e^2/\\sigma_y^2$) & HT share ($\\sigma_b^2/\\sigma_y^2$)\\\\
\\midrule
{body}
\\bottomrule
\\end{{tabular}}
\\end{{table}}"""


def main():
    spain = _load("spain")
    germany = _load("germany")
    # [EMPTY-DIRS COMMENTED OUT] created an empty ./tex folder in the repo root; nothing is written there.
    # os.makedirs("tex", exist_ok=True)
    sections = [
        "% Sample-selection tables",
        "% Auto-generated by sample_selection_tables.py -- do not edit manually.",
        binshares_table(spain),      # PAPER: Table A.14
        binshares_table(germany),    # PAPER: Table A.15
        params_table(spain),         # PAPER: Table 8
        params_table(germany),       # PAPER: Table 9
        composition_table(spain),    # PAPER: Table A.16
        composition_table(germany),  # PAPER: Table A.17
        # >>>>>>>>>>>>>>>>>>>>>>> [TABLE-REORG COMMENTED OUT] >>>>>>>>>>>>>>>>>>>>>>>
        # NOT IN PAPER: these three tables do not appear in the draft, so they
        # are no longer built or saved. Un-comment to restore.
        # dd_table(spain, germany),
        # vdsim_table(spain, "tab:vdsim_spain"),
        # vdsim_table(germany, "tab:vdsim_germany"),
        # <<<<<<<<<<<<<<<<<<<<< [TABLE-REORG COMMENTED OUT END] <<<<<<<<<<<<<<<<<<<<<
    ]
    # >>>>>>>>>>>>>>>>>>>>>>>>> [TABLE-REORG COMMENTED OUT] >>>>>>>>>>>>>>>>>>>>>>>>>
    # The old combined file output/tables/sample_selection_tables.tex is no
    # longer written. The paper tables now go to output/tables/main_tables.tex
    # and output/tables/appendix_tables.tex (built by assemble_tables.py).
    # To restore, un-comment the lines below.
    # with open(OUT, "w", encoding="utf-8") as f:
    #     f.write("\n\n".join(sections) + "\n")
    # n_tables = sum(1 for s in sections if s.startswith("%") is False or "\\begin{table}" in s)
    # print(f"Saved sample-selection tables to {OUT}")
    # <<<<<<<<<<<<<<<<<<<<<<< [TABLE-REORG COMMENTED OUT END] <<<<<<<<<<<<<<<<<<<<<<<

    # >>>>>>>>>>>>>>>>>>>>>>>>>>>> [TABLE-REORG ADDED] >>>>>>>>>>>>>>>>>>>>>>>>>>>>
    # Each paper table is saved as its own fragment in output/tables/fragments/.
    # code/python/assemble_tables.py then joins the fragments in paper order.
    # To undo: delete every [TABLE-REORG ADDED] block and un-comment every
    # [TABLE-REORG COMMENTED OUT] block in this file.
    frag_dir = "./output/tables/fragments/"
    os.makedirs(frag_dir, exist_ok=True)

    def _reorg_save(table_no, title, tex_str):
        if table_no.startswith("A."):
            fname = "table_A{:02d}.tex".format(int(table_no[2:]))
        else:
            fname = "table_{:02d}.tex".format(int(table_no))
        with open(frag_dir + fname, "w", encoding="utf-8") as _f:
            _f.write("% Table {}: {}\n".format(table_no, title))
            _f.write(tex_str.rstrip("\n") + "\n")

    # PAPER: Table 8 -- Parameter estimates -- Spain
    _reorg_save("8", "Parameter estimates -- Spain", params_table(spain))
    # PAPER: Table 9 -- Parameter estimates -- Germany
    _reorg_save("9", "Parameter estimates -- Germany", params_table(germany))
    # PAPER: Table 10 -- Parameter estimates -- Spain and Germany
    _reorg_save("10", "Parameter estimates -- Spain and Germany",
                params_table_both(spain, germany))
    # PAPER: Table A.14 -- Empirical bin shares by observation window -- Spain
    _reorg_save("A.14", "Empirical bin shares by observation window -- Spain",
                binshares_table(spain))
    # PAPER: Table A.15 -- Empirical bin shares by observation window -- Germany
    _reorg_save("A.15", "Empirical bin shares by observation window -- Germany",
                binshares_table(germany))
    # PAPER: Table A.16 -- Type composition by sample group and observation window -- Spain
    _reorg_save("A.16", "Type composition by sample group and observation window -- Spain",
                composition_table(spain))
    # PAPER: Table A.17 -- Type composition by sample group and observation window -- Germany
    _reorg_save("A.17", "Type composition by sample group and observation window -- Germany",
                composition_table(germany))

    print("[TABLE-REORG] Saved sample-selection table fragments to " + frag_dir)
    # <<<<<<<<<<<<<<<<<<<<<<<<<<< [TABLE-REORG ADDED END] <<<<<<<<<<<<<<<<<<<<<<<<<<


if __name__ == "__main__":
    main()
