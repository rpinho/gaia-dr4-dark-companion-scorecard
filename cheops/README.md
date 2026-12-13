# CHEOPS follow-up of the scorecard survivors (2026-12-12)

ESA's CHEOPS team suggested that CHEOPS can test Gaia DR4 dark-companion candidates in three ways
([cosmos.esa.int/web/cheops/cheops-gaia-synergies](https://www.cosmos.esa.int/web/cheops/cheops-gaia-synergies#bh)):
- ellipsoidal or reflection modulation;
- eclipses by a stellar companion;
- self-lensing at conjunction, for near edge-on orbits.

This note asks which of the 35 sources that survive the scorecard (v1.0.1, [10.5281/zenodo.25108959](https://doi.org/10.5281/zenodo.25108959))
are good targets for the Guest Observer call (next deadline 31 Dec 2026).

## Result

**None of the 35 is a good CHEOPS target for these tests.** The ranked table is
[`cheops_targets_ranked.md`](cheops_targets_ranked.md), with the CSV alongside.

- **Visibility and brightness.** 10 of the 35 are inside CHEOPS's brightness and visibility limits: 6 ≤ G ≤ 13 and
  |ecliptic latitude| < 65°. The other 25 are fainter than G = 13, and four of those are also outside the latitude limit.
- **Ellipsoidal modulation.** The amplitude is at most 1.5 ppm, even at periastron. The orbits are 140 to 4,500 days
  long and 0.7 to 7 AU wide, so the stars are nowhere near filling their Roche lobes. ESA's ellipsoidal tests are
  meant for compact-companion candidates with periods of hours to days, not for these astrometric orbits.
- **Reflection modulation.** A compact companion reflects nothing measurable. Even a hypothetical main-sequence
  companion of the same mass would give 0.4–34 ppm. The exception is Gaia-BHOI-059, at about
  200 ppm, but a luminous 8.8 Msun star is already excluded there by the RV light test.
- **Self-lensing would be large if it happened.** At conjunction the pulse would be 300 to 300,000 ppm, lasting 2 to
  190 hours: the Einstein radius at a few AU is a sizeable fraction of the stellar radius.
  - **Check against known systems.** KOI-3278 (Kruse & Agol 2014): the formula gives about 1,150 ppm and 6.6 h,
    against an observed pulse of about 0.1% and about 5 h.
  - The two Gaia DR4 + TESS self-lensing white-dwarf binaries in Kawahara, Tokuno, Masuda & Tanikawa
    ([arXiv:2612.16695](https://arxiv.org/abs/2612.16695)):

    | System | Formula (lensing minus WD occultation, b = 0) | Observed peak |
    |---|---|---|
    | SLB5 (TIC 272090787) | 977 ppm | 1030 ± 74 ppm |
    | SLB6 (TIC 382044802) | 277 ppm | 302 ± 18 ppm |

    The inputs are their Table 1 values. Both agree within 5–8%, and the gap is about what limb darkening adds.
  - Their systems have periods of 22 and 80 d. They are at most 0.6° from edge-on, which is what makes the pulses
    visible.
  - Neither system is among the 84 Skydex claims or our survivors (source IDs 5213080743808714112 and
    4763604543604790272).
  - The occultation term, (R_WD/R1)², is at most a few hundred ppm for a white dwarf and negligible for NS and BH
    companions. The table above ignores it.
- **But none of the 10 visible targets is edge-on.** Self-lensing needs the inclination within about 0.1–0.5° of 90°.
  For all 10, the DR4 inclination is 19 to 139 formal sigma from 90°, so the probability of a pulse is below 1e-10
  even with three times the formal inclination errors.
- **The faint targets are no better.** The orbits that could be edge-on (probability 0.1–1.7% with tripled errors, at
  most 0.8% with formal ones) are all at G = 15.2–18.5. Their 2027 conjunction times are uncertain by ±25–150 days,
  against pulses only 3–14 hours long.
- **TESS.** Nine of the 10 visible targets have TESS light curves (SPOC, TESS-SPOC or QLP); 6687541573416724608 has none.
  - Six of the nine had a sector covering a predicted past conjunction. Every excess there is as large as those in
    random windows of the same width (false-alarm probability 0.28–1.00), so **no existing TESS signal**.
  - Gaia-BHOI-059 shows a 0.93 d periodicity, consistent with the SPB pulsation Mathur reports.
  - Light curves are in `tess_check.csv`; the conjunction search is in `tess_box_search.csv`.

## What would help instead

- **For these 35:** the useful follow-up is spectroscopy (full-orbit RVs) and Gaia DR5, not CHEOPS photometry.
- **For a CHEOPS proposal on dark companions:** use ESA's own compact-companion list, the short-period ellipsoidal
  variables on the synergies page. For those, ellipsoidal amplitude, reflection and eclipses are measurable.

## Method

The code is `scripts/11_cheops.py`, `12_tess.py` and `13_cheops_table.py`.

- **Orbits.** DR4 Campbell elements (P, e, i, ω, T_peri, with T_peri relative to J2017.5) and their formal errors,
  drawn as independent Gaussians. The correlations are ignored, which is why the ×3 column is there.
- **Masses.** M1 and M2 come from the scorecard.
- **Host radius.** From L and Teff, using M_G and the Andrae+18 BC_G, for Teff of 3,300–8,000 K. Otherwise from log g
  and M1.
- **Ellipsoidal amplitude:** (M2/M1)(R1/r_peri)³ sin²i.
- **Self-lensing peak:** √(1 + 4/ρ²) − 1, with ρ = R1/R_E and R_E = √(4 G M2 r_c)/c at the conjunction separation r_c.
  The duration is 2R1/v_⊥.
- **Edge-on probability:** P(b < R1 + R_E) for i ~ N(i_DR4, σ_i).
- **Which conjunction lenses.**
  - A is the conjunction with the companion in front, if ω follows the RV convention (primary farthest at ω + f = 90°).
  - B is the other conjunction.
  - Astrometry-only orbits cannot tell A from B, so both are listed.
- **Visibility.** Sun–target separation > 117° on the conjunction date, |β| < 65° and 6 ≤ G ≤ 13. The visibility
  shown ignores Earth occultation and the SAA; check feasibility with ESA's CHEOPS Scheduling Feasibility Checker.

## Prior art

Kawahara et al. ([arXiv:2612.16695](https://arxiv.org/abs/2612.16695), submitted 2026-12-10) found the brightest known
self-lensing binaries by combining Gaia DR4 orbits with TESS light curves. The method here is the same idea applied to
the scorecard survivors. In that search, the near edge-on orbits are what make the pulses visible, and our survivors
don't have them. KOI-3278 is from Kruse & Agol (2014, Science 344, 275).

The note is not peer-reviewed. Claude agents wrote the code and ran the analysis under Ricardo Pinho's direction.
