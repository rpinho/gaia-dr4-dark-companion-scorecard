# CRITERIA_FROZEN: pre-registered test battery for community Gaia DR4 dark-companion claims

Frozen: 2026-12-11, before the battery was run on any claim. The SHA-256 of this file and of
`claims/claims_frozen.csv` is recorded in `FREEZE.txt`. Before the freeze, code was developed only on the
non-claim controls Gaia BH1 and the GAMS/DataLink access checks.
Any later change is an **amendment** in `AMENDMENTS.md`, with the reason and the before/after verdicts. It is
never silent.

## 1. Which claims are in

- **Frame:** every finding merged into the Skydex index (github.com/macrogrants/skydex, `findings/`, clone of
  2026-12-11 ~19:30 UTC) that claims a star has an unseen white-dwarf, neutron-star, black-hole or "dark compact"
  companion.
  - X posts count only through their Skydex entry. A read-only X search on 12-11 found no DR4 dark-companion
    claim that is missing from Skydex. @i2ohan is the X account of the Skydex finder risingmoonscholar.
- **Unit:** one claim = one (finding, Gaia DR4 source_id) pair. Batch findings are split into their named sources.
  A source claimed twice appears once per finder, and the source is counted once in the headline.
- **Out of the battery (listed, not scored):**
  - Microlensing lens claims (ogle-2017-blg-0074 ×3, gaia-dr4-4037665327298357120). The battery tests orbits.
  - Findings that are not dark-companion claims:
    - the 30 accelerating white dwarfs (the WD is the visible star);
    - the WD 1917+386 acceleration (no companion type claimed);
    - the Gaia-BDASOI brown dwarfs.
  - Anonymous RV refutations (2M0508−21, α Cir), which are used as negative controls (§4).
- Closed, unmerged PRs are not claims.

## 2. Data (all public)

- **GAMS triage catalogue** of Shahaf et al. (arXiv:2612.15890): TAP `https://tap.gams-triage.org/tap`, table
  `gams_dr4.catalog_default`, release "DR4 triage (dev)", queried on 2026-12-11.
  - Used: P_MS, P_TR, Gamma, sigma_Gamma, M1 (nss_masses IsocLum), the orbital elements and the colour excess.
- **ESA Gaia archive:**
  - DataLink `EPOCH_ASTROMETRY` and `EPOCH_PARAMETERS_RVS_SINGLE` (DR4);
  - TAP `gaiadr4.gaia_source`, `gaiadr4.nss_two_body_orbit` (SB1-only claims), `gaiadr4.astrophysical_parameters` (FLAME fallback).
- **Hipparcos–Gaia:** Brandt (2021) HGCA (EDR3), VizieR J/ApJS/254/42. Used only for Hipparcos stars.
- **Mamajek** main-sequence table (the copy in the 12-10 lane), for single-star and pair light.

## 3. The battery (T1–T6) and the verdict

### T1 Orbit and triage class (Shahaf et al. 2023/2026, as served by GAMS)

- Classes use the threshold p0 = 0.01:
  - **class III:** P_TR < 0.01;
  - **class II:** P_MS < 0.01 ≤ P_TR;
  - **class I:** otherwise.
- **No GAMS row:** the source has no DR4 astrometric orbit.
- **Not triaged:** the source has a GAMS row but no P_TR.
- Also recorded: solution type, significance, and the NSS 4.1 orbit cuts (`q_nss41_orbit_cuts`).

### T2 DR4 epoch-astrometry refit with correlated noise

**Data**
- AL CCD centroids with `used_by_agis_al`, averaged per field-of-view transit (inverse-variance).
- Visits are transit groups with gaps < 1.5 d.

**Noise model**
- Block-diagonal covariance C = diag(σ_i² + s²) + τ² J_visit.
- s (per-transit jitter) and τ (per-visit correlated term) are fitted by maximum likelihood to the residuals of
  the 12-parameter Keplerian fit at the catalogue P, e and T_peri.

**Model**
- 5 astrometric parameters plus Thiele–Innes (A, B, F, G), solved by generalized least squares on a grid in
  (P, e, phase).
- P grid: log-spaced, 10–4000 d, 800 points.
- e ∈ {0, 0.3, 0.6, 0.85}, with 6 periastron phases (e > 0).

**Three tests**
- **(a) Noise test (look-elsewhere included).** The statistic is D = max Δχ²(GLS, 12p vs 5p), taken within ±10%
  of the catalogue period.
  - Each of 200 noise trials multiplies every visit's block of 5p residuals by an independent random ±1. This
    keeps the within-visit correlation and the variance but destroys a coherent orbit.
  - The trial statistic is the maximum of Δχ² over the whole period grid.
  - p = (1 + #trials ≥ D) / 201. **Pass if p < 0.01.**
- **(b) Uniqueness.** Fails if the global best period lies outside ±10% of the catalogue P **and** its Δχ² exceeds
  that near the catalogue P by more than 10.
- **(c) Visit-block bootstrap.** 100 resamples of visits with replacement. P is re-optimised locally, starting
  from the catalogue P, inside [0.5, 2]·P.
  - stable fraction = share with |P − P_cat|/P_cat < 0.10, or < 0.20 when P_cat > 1500 d.
  - **Pass if ≥ 0.90.**

**Result**
- **T2 passes** if (a), (b) and (c) all pass.
- **N/A** if there are fewer than 20 usable transits, if there is no epoch astrometry, or for SB1-only claims.
- Recorded for information: the number of orbital cycles in the 66-month baseline, and a0 from the refit.

### T3 Luminous-companion tests (an XP/SED-based colour excess, plus the photocentre vs RV)

**T3a Colour excess (GAMS, from Gaia BP−RP and the XP-based GSP-Phot parameters)**
- Red excess (luminous) if ce_corr_2gyr ≥ 2σ, with σ = max(ce_2gyr_error, ce_zp_sigma_2gyr). This is Shahaf et al.'s rule.
- N/A for M_G < 4 or where GAMS has no value.

**T3b Photocentre vs RV**
- ρ = a1/a0 = K_obs/K_dark.
  - AstroSpectroSB1: a1 comes from K1, P, e and the astrometric i.
  - Orbital solutions with ≥ 10 valid RVS epoch velocities (`rv_validity_flag` true) covering ≥ 30% of the phase:
    fit γ + K × (shape fixed by P, e, ω, T_peri), with errors scaled by √χ²_red when that exceeds 1.
- **Luminous** if (ρ − 1) > 3σ_ρ.
- **Light limit** β_max (2σ), from β = (1 − 1/ρ)·q/(1+q) with q = M2/M1.

**T3c Near-IR colour (G − Ks)₀**
- Compared with a single star of the same dereddened BP − RP.
- Informational only, never decisive.

### T4 Hipparcos–Gaia proper-motion anomaly

- Only for stars in the HGCA.
- **Prediction:** the photocentre motion from the DR4 Campbell elements gives two proper motions:
  - the mean over the EDR3 window (2014.6–2017.4), from the slope of a linear fit to the orbit offsets;
  - the long-baseline value, (offset(2016.0) − offset(1991.25)) / 24.75 yr.
  - Δμ_pred is their difference.
- **Consistent** if χ² of (Δμ_obs − Δμ_pred), using the HGCA errors, is < 11.8 (2 dof, 3σ). Otherwise PMa-inconsistent.
- N/A for non-HGCA stars.

### T5 Companion mass against the limits

- **Draws (20,000):**
  - Γ ~ N(Γ, σ_Γ) from GAMS;
  - M1 ~ a split normal from GAMS m1 (16/84%) — else DR4 FLAME mass ± 10% — else the finder's M1 (flagged).
- Solve Γ³·(M1 + M2)² = M2³ for M2 assuming a dark companion. SB1-only claims use the spectroscopic mass function
  at i = 90°, which gives a minimum.
- Report the 5th, 50th and 95th percentiles of M2.
- **Limits:**
  - WD maximum 1.38 Msun;
  - NS maximum taken as 2.3 Msun;
  - BH secure when M2 is above 3.0 Msun (above the NS maximum and the ~2.8 Msun double-WD ceiling).
- **Type secure** when the claimed type's lower edge is below p05:

  | Claimed type | Type secure when |
  |---|---|
  | WD | p50 ≤ 1.38 |
  | UMWD | p05 ≥ 0.9 and p50 ≤ 1.38 |
  | WD/NS | p05 ≥ 1.2 |
  | NS | p05 ≥ 1.38 |
  | NS/BH (mass gap) | p05 ≥ 2.3 |
  | BH | p05 ≥ 3.0 |
  | DC | (darkness only) |

- **Type consistent** when p50 meets the same edge.

### T6 RUWE and duplicity flags

- **Flagged** if any of these holds:
  - ipd_frac_multi_peak > 2;
  - ipd_gof_harmonic_amplitude > 0.1;
  - `blended` is true;
  - a Gaia DR4 neighbour within 2.0" with ΔG < 3.
- RUWE is recorded (null for most DR4 orbit sources) but does not decide.

### Verdict (applied in this order)

1. Out of scope → **NOT TESTED**.
2. No DR4 orbit and not SB1-only → **NOT TESTED (no DR4 orbit)**.
3. T2 fails → **DOES NOT PASS: orbit not robust**.
4. T3a red excess, or T3b luminous → **DOES NOT PASS: luminous companion**.
5. Darkness:
   - **Supported** if class III; or, when GAMS gives class II, no P_TR, or the source is SB1-only: if T3b gives
     β_max below the G-band light fraction of both a single MS star of mass M2 and an equal-mass MS pair of total
     mass M2 (Mamajek M_G vs mass, against the primary's extinction-corrected M_G).
   - Class I with no such T3b result → **NOT SUPPORTED: orbit allows a luminous companion**.
   - Otherwise → **UNDECIDED: darkness not established**.
6. Darkness supported, but T6 flagged or T4 PMa-inconsistent → **UNDECIDED: flagged**.
7. Otherwise → **SURVIVES**, with "type secure", "type consistent" or "type not supported" from T5.

**Headline:** "N claims in, X survive as dark companions, Y with the claimed type secure."

**Wording rule:** a scorecard, not a dunk.
- "Does not pass" means "this battery cannot confirm it", not "the finder was wrong".
- Every row credits the finder by name and link.

## 4. Controls (the battery must pass these, or it is reported as failed)

- **C1:** Gaia BH1, BH2 and BH3 (4373465352415301632, 5870569352746779008, 4318465066420528000) → SURVIVES, BH type secure.
- **C2:** El-Badry et al. (2024) NS candidates, as listed in the 12-10 lane's `elbadry2024_ns_ids.txt`.
  - ≥ 80% of those with a DR4 orbit → SURVIVES.
  - The share with NS type secure is reported, not required.
- **C3 impostors:** 2M0508−21 (2962794236080240128; a luminous M-dwarf pair) and α Cir (5849837854861497856;
  HARPS null) → must NOT be SURVIVES.
- **C4: tjayasinghe's published Skydex audits**, which the battery must reproduce, at ≥ 90% agreement (at most 1 miss):

  | Claim | tjayasinghe's finding | Required here |
  |---|---|---|
  | gaia-dr4-mass-gap-bh-pair (5270815309109405696, 65932871892708480) | orbit not robust | not SURVIVES; orbit test fails (expected) |
  | 3401898906303342848 | luminous Be companion | not SURVIVES |
  | 4156593143486667904 | luminous companion | not SURVIVES |
  | mass-ratio-reversal-3: 5373830443304690176 (TYC 3285-170-1) | luminous | not SURVIVES |
  | mass-ratio-reversal-3: 356597326269550208, 5711064197286404992 | undecided | not SURVIVES |
  | HD 67065 (192035070208792832) | twin-level light | not SURVIVES |
  | HD 39660 (908925688127793792) | undecided | not SURVIVES |
  | gaia-bh-4041396 | orbit not unique | not SURVIVES |
  | 2MASS J0744 (3040827881977465344) | darkness undecided | not SURVIVES |
  | HR 6266 (5964984862850305920) | B dwarf not excluded | not SURVIVES |
  | HD 241325 (180549365585406848) | F pair not excluded | not SURVIVES |
  | HD 165353 (6706374111666408960) | dark reproduced, M2 at the WD limit | SURVIVES with NS type **not** secure |

- If a control fails after the run, the miss is reported as is. Any fix is an amendment that is re-run on all
  claims, with both sets of verdicts published.

## 5. Credit

- Every claim row names its finder and links the Skydex entry and its PR.
- tjayasinghe's audits are the reference standard (C4) and are credited in the headline text.
- Shahaf, Hallakoun, Binnenfeld, Müller-Horn, Rix, Mazeh, Yamaguchi & El-Badry (2026) supply the triage (T1, T3a).
- Gaia BH27 is El-Badry (2026, arXiv:2612.05617).
- Gaia-BHOI-059 is Gaia DPAC's.
