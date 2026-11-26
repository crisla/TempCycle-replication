*
* TempCycle - Incidence of temporary employment by year, Spain
* "So alike, yet so different: A non-parametric variance decomposition of
*  unstable employment cycles" - Guell, Lafuente, Peters, Sanchez, Turon
*
* Produces ./descriptive_stats/incidence_atypical_by_year.log, the Spain half
* of Figure 1 (code/python/plot_atypical.py). The Germany half comes from the
* matching section of code/germany/05_descriptives.do.
*
* Trimmed from Descriptive_stats_long.do (now in extra/) (the full original descriptives file,
* kept for reference and not part of this package) so that master.do can
* produce this one log without the ~250 unused ones.
*
* Needs baseline_SE_21.dta, written by baseline_SE.do.
*
* =============================================================================
* Incidence of temporary employment by year
* Adapted from Germany's 05_descriptives-5.do (lines 289-386)
*
* Method: turn spells into a stock measure, compute the monthly share of
* temporary employment among all employed (P+T), then average those monthly
* shares within each calendar year.
*
* Germany definition of "atypical": fixed-term or marginal part-time jobs
*   (employment_status==109|209 or fixed_term==1).
* Spain equivalent used here: temporary contracts (state=="T").
* =============================================================================

* >>>>>>>>>>>>>>>>>>>>>>>>>>> [RAW-PATHS COMMENTED OUT] >>>>>>>>>>>>>>>>>>>>>>>>>>>
*use "baseline_SE_21.dta", clear
* <<<<<<<<<<<<<<<<<<<<<<<<< [RAW-PATHS COMMENTED OUT END] <<<<<<<<<<<<<<<<<<<<<<<<<
* >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>> [RAW-PATHS ADDED] >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
* ${sample_dir} = data/raw/spain, set in master.do.
use "${sample_dir}/baseline_SE_21.dta", clear
* <<<<<<<<<<<<<<<<<<<<<<<<<<<<< [RAW-PATHS ADDED END] <<<<<<<<<<<<<<<<<<<<<<<<<<<<<

* Define atypical (temporary) employment: state=="T" in the MCVL
gen atypical = (state == "T")

* Keep only employed spells (permanent P or temporary T)
* (equivalent to Germany's keep if state==2|state==3)
keep if state == "P" | state == "T"

* Drop spells with negative or zero duration
drop if days<0

* To match Germany, keep only spells on or after 2011
keep if year_out>=2011

gen cdtin = max(dtin, td(01jan2011))
format cdtin %td

gen cdtout = min(dtout, td(31dec2021))
format cdtout %td


* Monthly index for start/end of each spell
gen int m_in  = mofd(cdtin)
gen int m_out = mofd(cdtout)

* Number of months each spell is active
gen int nmonths = m_out - m_in + 1

* >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>> [EXPAND-MEMORY ADDED] >>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>
* Keep only the variables used from here on, so that `expand` copies 6
* columns instead of every column of baseline_SE_21.dta. Same result, much
* less memory (the full version needed ~43 GB). To undo: delete this block.
keep id atypical cdtin cdtout m_in nmonths
* <<<<<<<<<<<<<<<<<<<<<<<<<<<<< [EXPAND-MEMORY ADDED END] <<<<<<<<<<<<<<<<<<<<<<<<<<<<<

* Expand each spell into one row per active month
expand nmonths

* Assign calendar month to each expanded row
bysort id cdtin cdtout: gen int m = m_in + _n - 1
format m %tm

* Collapse to person-month level
* (max: if a person holds any temporary job in month m, they are atypical)
collapse (max) atypical, by(id m)

* Calendar year
gen int year = yofd(dofm(m))

* Yearly averages: share of atypical among all employed person-months + N
* (means are shares because atypical is 0/1 and denominator is all employed
* person-months in that year)
collapse (mean) atypical (count) N = atypical, by(year)

* ---------------------------------------------------------------
* Table: share of temporary employment in all employment by year
* ---------------------------------------------------------------

log using "./descriptive_stats/incidence_atypical_by_year.log", replace
list year atypical N
log close
