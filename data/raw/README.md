# Restricted microdata — how to obtain it and where to put it

**No microdata is distributed with this package.** Both countries' analyses rest
on confidential administrative records that the data providers do not permit us
to redistribute. This file explains what to request, from whom, and exactly
where to place the files so that the code in `code/` runs unmodified.

What *is* distributed is everything downstream of the microdata: the aggregated
Stata output in `data/intermediate/`. That is enough to rebuild every table in
the paper (`python run_all.py`) without any data access at all. You only need
the microdata if you want to re-run the Stata stage from the beginning.

---

## Spain — Muestra Continua de Vidas Laborales (MCVL)

**Provider.** Ministerio de Inclusión, Seguridad Social y Migraciones.

**What to request.** The MCVL *con datos fiscales*, **2021 edition** (`MCVL2021`).
The paper uses the single-edition retrospective history. You need three component files from that edition:

| Component | Filename in the MCVL delivery |
|---|---|
| Personal records | `MCVL2021PERSONAL_CDF.txt` |
| Benefits / pensions | `MCVL2021PRESTAC_CDF.txt` |
| Affiliation records | `MCVL2021AFILIAD1_CDF.txt` … `MCVL2021AFILIAD4_CDF.txt` |


**How to request it.** Applications go through the Seguridad Social's *Portal del
Dato*, its data platform for academic institutions and researchers
([announcement](https://www.inclusion.gob.es/w/la-seguridad-social-lanza-el-portal-del-dato-dirigido-a-instituciones-e-investigadores)).
Public and private institutions carrying out non-commercial scientific research
on social protection are eligible.

**Where to put the files.**

```
data/raw/spain/rawfiles/2021/MCVL2021PERSONAL_CDF.txt
data/raw/spain/rawfiles/2021/MCVL2021PRESTAC_CDF.txt
data/raw/spain/rawfiles/2021/MCVL2021AFILIAD1_CDF.txt   (… through 4)
```

---

## Germany — Sample of Integrated Labour Market Biographies (SIAB)

**Provider.** Forschungsdatenzentrum (FDZ) of the Bundesagentur für Arbeit at
the Institut für Arbeitsmarkt- und Berufsforschung (IAB).

**What to request.** **SIAB 7521, version 1** (1975–2021).
DOI: [10.5164/IAB.SIAB7521.de.en.v1](https://doi.org/10.5164/IAB.SIAB7521.de.en.v1)

**How to request it.** Submit a data application to the FDZ at
`iab.fdz@iab.de`; access requires project-specific approval and is limited to
non-commercial empirical research by researchers at scientific institutions.
Approval can take around four weeks. Access is on-site in Nuremberg or at an
FDZ remote-access point, with remote execution through the JoSuA job-submission
system. Note that the SIAB is never delivered to the researcher's own machine.

---

## Disclosure status of what ships here

| Directory | Contents | Status |
|---|---|---|
| `data/intermediate/germany/` | 19 Stata `.log` files | Disclosure-cleared by the FDZ; approved for publication |
| `data/intermediate/spain/results/` | Decomposition output logs | Aggregated estimates only (variance components, N, moments) |
| `data/intermediate/spain/descriptive_stats/` | Descriptive output logs | Aggregated counts and summary statistics only |
| `data/aggregate/` | Eurostat, INE, IMF, ILO series | Public |


