# Gaia DR4 dark-companion claims on Skydex: a scorecard (2026)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25107656.svg)](https://doi.org/10.5281/zenodo.25107656)

**v1.0.1 (2026-12-11, DOI 10.5281/zenodo.25108959; concept DOI above resolves to the latest):** one row corrected. Gaia-BHOI-059 moves from UNDECIDED to SURVIVES (BH by mass). Its
finder, Varun Mathur, pointed to his HERMES line-by-line RV amplitude (Zenodo 10.5281/zenodo.25082950), which
supplies the light test that DR4 alone could not (amendment A7). R3 goes from 35 to 36 survivors.


A scorecard for every white dwarf, neutron star and black hole companion claim that people posted on
[Skydex](https://skydex.org) in the first week after Gaia DR4 (snapshot of 2026-12-11). Each claim went through one
test battery, and every finder is credited with a link to the finding.

## Result

- **84 claims in** (83 Gaia sources). 80 are binary dark-companion claims; the other 4 are microlensing events and
  out of scope. 79 have a DR4 orbit to test.
- **Amended battery (R3): 36 claims survive** (35 sources), **19 with the claimed type secure by mass**. Bootstrap
  noise at the 0.90 bar gives a range of 35–37 (18–20).
- **Pre-registered battery (R1): 44 survive** (43 sources, 22 with the type secure). R1 failed its own control,
  agreement with Tharindu Jayasinghe's published Skydex audits: 11 of 14, against a bar of 13. Its list is not a
  validated result.
- R3 agrees with those audits on 13 of 14 verdicts, and on 7 of 14 by broad reason. Its amendments were written after
  seeing that control. Every amendment has its commit time and reason in `AMENDMENTS.md`.
- "Survives" means a claim passed every test here. It is not a confirmation. None of these tests replaces spectroscopy.

The full table, with the finder, link, verdict and reason for every claim, is in [`REPORT.md`](./REPORT.md).

## Credit

- **The finders on Skydex**, named in every row of the scorecard. A claim that does not survive here was still a
  reasonable thing to post in the first week.
- **Varun Mathur ([@twobitapps](https://github.com/twobitapps))** for the HERMES line-by-line RV analysis of
  Gaia-BHOI-059 (Zenodo 10.5281/zenodo.25082950), which corrected that row in v1.0.1.
- **Tharindu Jayasinghe ([@tjayasinghe](https://github.com/tjayasinghe))** for the first detailed per-object audits.
  They are the reference standard here.
- **Shahaf et al. (arXiv:2612.15890)** for the GAMS triage of the DR4 astrometric orbits, which the battery builds on.
- **El-Badry (2026, arXiv:2612.05617)** for Gaia BH27, **Gaia DPAC** for Gaia-BHOI-059 and for DR4 itself,
  **El-Badry et al. (2023, 2024)** for Gaia BH1, BH2 and the neutron-star control sample, and **Gaia Collaboration
  (Panuzzo et al. 2024)** for Gaia BH3.

## The tests

| Test | What it checks |
|---|---|
| T1 | GAMS triage class: can a normal star, or a pair of stars, explain the orbit? |
| T2 | Refit of the DR4 epoch astrometry with correlated noise: is the period unique, and is it stable under a visit bootstrap? |
| T3 | Light from the companion: GAMS colour excess, and the RV amplitude against the amplitude a dark companion predicts |
| T4 | Hipparcos–Gaia proper-motion anomaly (rebuilt from the ESA archive; can only flag) |
| T5 | Companion mass against the white-dwarf, neutron-star and black-hole limits |
| T6 | Duplicity and blending flags, a bright neighbour, a period near one year |

**Controls**

| Control | Result |
|---|---|
| Gaia BH1, BH2, BH3 | All 3 survive as black holes |
| El-Badry+24 neutron-star candidates | 19 of 21 survive |
| Two luminous impostors | Both rejected |
| Tharindu Jayasinghe's audits | See Result above |
| Long-period injection test | Shows how often real orbits at 1700–3500 d fail T2 |

## Limitations

Each point is in REPORT.md, with numbers.

- The T2 noise test has no power by construction.
- Long periods (P ≳ 1700 d) are often not pinned down by DR4. Under R3 those claims are undecided, not refuted.
- No control has a luminous 1–3 Msun companion.
- The type checks only test the lower mass edge.
- The Hipparcos–Gaia check was rebuilt because CDS was down on 12-11.
- This was checked by three rounds of blind AI referee review. It is not peer-reviewed.

## CHEOPS follow-up (2026-12-12)

Which survivors are good CHEOPS targets for the Guest Observer call (ellipsoidal, reflection, self-lensing)? None, as it
turns out. The 10 visible targets are far from edge-on and their ellipsoidal signals are ≤ 1.5 ppm. TESS shows no signal at
past conjunctions. Details, a ranked table and 2027 conjunction dates are in [`cheops/`](cheops/README.md).

## Contents

- `REPORT.md`: the scorecard, controls, injection test and limitations.
- `CRITERIA_FROZEN.md` and `FREEZE.txt`: the battery as frozen before any run (SHA-256 hashes).
- `AMENDMENTS.md`: every change after the freeze, with its time and reason.
- `claims/`:
  - `claims_frozen.csv`: the claim list;
  - harvested from Skydex at commit 60551295 (`scripts/01_harvest_skydex.py` rebuilds the full harvest).
- `out/`: results, including archived earlier runs.
  - `scorecard.csv` is R1 and `scorecard_A5.csv` is R3.
  - `per_source*.csv`, `controls*.csv` and `injection.csv`.
- `data/`: the ESA Gaia archive and GAMS query results, plus the DR4 epoch astrometry and RVS files used.
- `scripts/`: harvest, fetch, battery, verdicts, injection test and report.
- `referee/`: the three referee reports, the prompts and the responses.

## Reproduce

```bash
python scripts/04_run.py --workers 8 --out per_source.csv           # R1 (about 10 min)
A4=1 A5=1 python scripts/04_run.py --workers 8 --out per_source_A5.csv  # R3 (about 15 min)
python scripts/05_verdict.py per_source.csv
python scripts/05_verdict.py per_source_A5.csv
python scripts/08_injection.py 8
python scripts/06_report.py
```

The fetch scripts (`01`–`03c`) rebuild `data/` from the public archives. They need numpy, scipy, pandas, pyarrow,
requests and pyyaml.

## How this was made

I directed the work. AI agents (Claude) wrote the code and ran the analysis, and a separate blind AI referee
re-derived the numbers in three rounds. All data are public. Corrections are welcome as issues, or as follow-ups on
the Skydex pages.

License: CC-BY-4.0.
