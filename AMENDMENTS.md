# Amendments to CRITERIA_FROZEN.md

Each entry gives the time, what changed, why, and whether any battery result had been seen at that point.

## A0: committed 2026-12-11T19:35:24Z (e99bf62), before any battery run (no result seen)

- **C2 control list.** The frozen text names `elbadry2024_ns_ids.txt` from the 12-10 lane, but that file holds
  60 IDs pooled from several tables.
- The El-Badry et al. (2024) neutron-star sample is the 21 sources in that lane's `elbadry2024_table0_ids.txt`.
  These are the same 21 that Shahaf et al. (2026) use to validate the triage.
- **C2 therefore uses those 21.** This is a clarification of intent made before any run; no threshold changed.

## A1: committed 2026-12-11T19:38:03Z (d59bc7c), before any battery run (inputs only were checked: which targets have a GAMS row)

- **Problem.** 12 of 105 targets have no GAMS row. Several of them (HR 6266, 23 Lyn, π Scl, the three
  mass-ratio-reversal stars) carry DR4 orbits only in `gaiadr4.nss_two_body_orbit_supp`, which GAMS v1 does not
  ingest. Others are SB1-only, or may sit only in `gaiadr4.bh_two_body_orbit`. The frozen wording "No GAMS row =
  no DR4 astrometric orbit" is therefore factually wrong for them.
- **Change.** For a target with no GAMS row, the orbit is taken from:
  - `nss_two_body_orbit` (non-SB solution types first), then
  - `nss_two_body_orbit_supp`, then
  - `bh_two_body_orbit`.
- Such a target is **not triaged** (no P_TR). For it:
  - Γ for T5 is computed from that orbit as (a0/ϖ_corr)(P/yr)^(-2/3), with σ_Γ from first-order errors in a0, ϖ and P.
  - ϖ_corr = parallax − tentative_parallax_bias from gaia_source.
  - T2 runs at that orbit's elements.
  - Darkness can then only come from the T3b route (step 5 of the verdict).
- A supplementary orbit is labelled as such in the scorecard.
- **SB1-only** (no astrometric solution in any of the three tables) stays as frozen.
- **No threshold changed.**

## A2: committed 2026-12-11T19:40:55Z (30bf32a), before any battery run

- **Why.** T4 data source: CDS/VizieR (HGCA, J/ApJS/254/42) and its CfA/NAOJ mirrors are unreachable on 12-11.
  This matches the orchestrator's note that CDS is flaky.
- **Replacement: the Hipparcos–Gaia PMa is rebuilt from the ESA Gaia archive.**
  - Δμ_obs = μ_DR3 − μ_HG, with μ_HG = (position_DR3(2016.0) − position_Hip(1991.25)) / 24.75 yr.
  - Hipparcos is `public.hipparcos_newreduction` (van Leeuwen 2007), matched through `gaiadr3.hipparcos2_best_neighbour`.
  - DR3 is `gaiadr3.gaia_source`. It holds the single-star 5-parameter solution, which is what HGCA used.
- **Errors.** σ² = σ_μDR3² + σ_μHG², plus a 0.20 mas/yr systematic floor per component in quadrature. The floor
  covers the Hipparcos–Gaia frame rotation and the error inflation that HGCA calibrates, which is not reproduced here.
- **Unchanged.** The prediction and the χ² < 11.8 rule are as frozen.
- **Effect.** This rebuild is cruder than HGCA. **T4 can only flag (move a claim to UNDECIDED); it never refutes on
  its own**, which is also as frozen.

## A3 (erratum): committed 2026-12-11T20:29:20Z (ef7b6c2), after run R0 (finished 20:22:51Z), before R1

Run R0 was the first full run of the frozen battery. Two errors were found in it.

1. **Code bug.** The DR4 NSS tables name the solution type `solution_type`, not `nss_solution_type`. In R0 the
   orbit picker therefore did not separate SB1 rows from astrometric rows. Three targets ran T2/T5 on SB1 elements:
   - 2995961897685517312 (El-Badry+24 NS control, M2 = 500 Msun at the solver bound);
   - the SB1 claims 3401898906303342848 and 4156593143486667904.
   This is fixed in `scripts/04_run.py`. R0 is kept unchanged in `out/R0_buggy/` for the record and is not used for
   any verdict.
2. **Labelling.** In `claims_frozen.csv` and in control C4, two of tjayasinghe's star names were swapped:
   - 192035070208792832 is **HD 39660 (HIP 28054)**;
   - 908925688127793792 is **HD 67065**.
   The source IDs and the expected outcomes ("not SURVIVES" for both) are unchanged, so no test changes. The names
   are corrected in the report only. The frozen files stay byte-identical, so their hashes in FREEZE.txt still verify.

R1 is the frozen battery with only the bug fix, run on all targets.

## A4 (post-hoc): committed 2026-12-11T20:29:20Z (ef7b6c2), after R0, before R1/R2. Motivated by control C4

- **Why this is post-hoc.** In R0, control C4 (tjayasinghe's audits) agreed on 11/14, below the frozen bar of ≥ 90%.
  Two of the misses point at weaknesses in T2 and T6, not at the data:
  - **4041396206419566464:** the catalogue period is 1576 d, but the global Δχ² peak is at 2021 d, and the two peaks
    are equal (697 vs 696). The frozen uniqueness rule only fails when the outside peak is higher by > 10, so a tie
    passes. The frozen bootstrap hill-climbs from the catalogue period, so it cannot see the second peak.
  - **192035070208792832 (HD 39660):** P = 351.6 d is within 4% of one year. At that period the orbit is degenerate
    with the parallax ellipse, and the frozen battery has no flag for it.
- **What A4 changes:**
  - **(i) Uniqueness.** T2(b) fails if any period outside ±10% of P_cat has Δχ² ≥ D_near − 10.
  - **(ii) Bootstrap.** T2(c) takes, in each resample, the global best over the fine grid in [0.5, 2] P_cat, instead of a
    hill-climb from P_cat. The stability window and the 0.90 bar are unchanged.
  - **(iii) New T6 flag.** |P/365.25 d − 1| < 0.10 (orbit–parallax degeneracy). As with any T6 flag, it sends the
    verdict to UNDECIDED.
- **What A4 does not change.**
  - **The visit sign-flip noise test, T2(a).** In R0 it gives p = 1/201 for all 104 objects, impostors included, so it
    has no power here. A visit time-shuffle null was prototyped and also gave the minimum p on every test object,
    including the two cases tjayasinghe found not robust. Neither is adopted. The report states that T2(a) has no
    discriminating power in this sample.
  - **The third C4 miss, 3040827881977465344 (2MASS J0744).** Our ρ = 1.24 ± 0.13 is not > 3σ from 1, and GAMS puts it
    in class III. tjayasinghe called its darkness undecided, while the frozen rule calls it dark. No change is made to
    fit this case, and it stays a disagreement.
- **How results are published.** Both R1 (frozen) and R2 (frozen + A4) verdicts are published side by side. Headline
  counts quote both.

## A4.1: written after R2a finished (20:42:27Z), committed 2026-12-11T20:44:59Z (a4f6d91), before the report

- **What R2a showed.** A4(i), as first written, counts any outside-window grid point as a competing peak, even when
  it is just the continuation of the catalogue peak. For HR 6266 (5964984862850305920), Δχ² at 1432 d equals the
  peak at 1599 d, with a dip of only 1 between them. That is one broad peak, not a second solution, and
  tjayasinghe's independent refit confirms the 1600-d orbit. The rule as written was a defect.
- **Change.** A competing peak must:
  - be a local maximum of the Δχ² periodogram outside ±10%;
  - have Δχ² ≥ D_near − 10;
  - be separated from the catalogue peak by a dip of more than 10 in Δχ².
  A4(ii) and A4(iii) are unchanged.
- **Record.** R2a is kept in `out/R2a_A4_before_A4.1/`. The A4 verdicts in the report are from R2 (A4 + A4.1). This
  change was made after seeing R2a, and is disclosed as such.

## Note on times and on what was frozen (added after referee round 1)

- **Times.** The headers above originally gave approximate times written by hand, and those were wrong: each was
  later than its commit. They are now replaced by the commit times (UTC) from git, plus file times for runs.
  The order claims hold on the git record:
  - the freeze is commit 0b7a73f, 19:35:08Z;
  - A0–A2 are committed by 19:40:55Z;
  - R0 finished at 20:22:51Z;
  - A3 and A4 are committed at 20:29:20Z;
  - R2a finished at 20:42:27Z;
  - A4.1 is committed at 20:44:59Z.
- **What was frozen.** The freeze covers the *text* of the criteria and the claim list (hashes in FREEZE.txt). It does
  not cover the code:
  - `battery.py` and `02_fetch.py` were first committed at 19:38:03Z, after the freeze and before any run;
  - `04_run.py`, `05_verdict.py` and the fetch scripts were first committed at 20:29:20Z, after R0, so the exact code
    that produced R0 cannot be recovered;
  - the archive query results in `data/` are not under version control.
  The scripts as committed reproduce every published table.

## A3 completed (added after referee round 1): every difference between R0 and R1

- **Targets run on SB1 elements in R0.** There were four, not three:
  - 2995961897685517312;
  - 356597326269550208, 5373830443304690176 and 5711064197286404992, the three mass-ratio-reversal stars, whose R0
    M2 hit the 500 Msun solver bound;
  - 4124872198717934720.
  3401898906303342848 and 4156593143486667904 are SB1-only in every table, so they were affected in reason only.
- **T4 was empty in R0.** The Hipparcos position cross-match (`03b_hip_xmatch.py`) had not finished when R0 ran. In R1
  it gives T4 for eight sources.
- **α Cir's orbit selection changed** with the `solution_type` fix.
- **No claim verdict changed between R0 and R1.**

## A1 implementation fix and A5 (post-hoc): after referee round 1, before R1-final/R3

### A1 fix (bug, applies to every run)

- **The bug.** `pick_orbit` returned "SB1-only" as soon as the main NSS table held an SB1 row, without first looking in
  `nss_two_body_orbit_supp`. A1 says SB1-only means no astrometric solution in any of the three tables.
- **Who it affected.** The supplementary table holds astrometric orbits for 356597326269550208, 5373830443304690176
  and 5711064197286404992.
- **Fix and re-runs.** The bug is fixed. The frozen battery is re-run as **R1-final**. The R1 run before the fix is kept
  in `out/R1_before_A1fix/`.

### The 2" neighbour cone for 5794629451816819840

- The query failed in R0–R2 and was counted as "no neighbour".
- It was retried successfully (`03c_retry_cone.py`) and found 0 neighbours, so no verdict changes.
- The code now flags any target whose neighbour check could not be run, instead of passing it.

### A5: post-hoc changes to the amended battery, from the referee's report

- **(i) Refined uniqueness profile.** The A4(i)/A4.1 uniqueness rule is now evaluated on a profile that maximises
  Δχ² over (e, T_p) at each trial period. That maximisation uses an 8 × 12 start grid plus Nelder–Mead, instead of 19
  fixed combinations.
  - The grid extends to max(4000 d, 1.5 P, 2 × time span).
  - The "near" window equals the bootstrap's stability window: ±10%, or ±20% when P > 1500 d.
  - The dip and peak thresholds stay at 10 in Δχ². The Δχ² is computed with the whitened (noise-model) residuals, so
    it is already in units of the fitted noise.
- **(ii) Bootstrap.** Each source gets 1000 visit-block resamples, up from 100, with the binomial standard error
  reported (about 0.01 at 0.90). The bar stays at 0.90.
- **(iii) RV/astrometry consistency flag.** A new flag fires when the RV amplitude is below the dark-companion
  prediction at more than 3σ (ρ < 1). That means the astrometric and RV orbits disagree, and the verdict goes to
  UNDECIDED.
- **The amended run R3.** R3 = frozen + A4(ii), A4(iii) + A4.1 peak logic + A5. It supersedes R2, which is kept in
  `out/R2_superseded/`.
- **Long-period control.** A long-period injection–recovery test of T2 (`08_injection.py`) is added as an
  independent check of the amended rules at P = 1700–3500 d. It plays the role of a control, but it was not part of
  the frozen criteria.
- **Not changed.** T2(a), the noise test, stays as frozen. The report now states that the test has no power by
  construction: the null resamples residuals that still contain the orbit.

## A6 (post-hoc): after the long-period injection test, before referee round 2

- **What the injection test showed.** `08_injection.py` puts synthetic e = 0.3 orbits at P = 1700–3500 d into the real
  epoch astrometry of 8 hosts. Under the amended rules only 7 of 64 pass T2, against 56 of 64 under the frozen rules.
  Every amended failure comes from the A4(ii) global-best bootstrap; uniqueness passes in all 64. At these periods,
  comparable to or longer than the DR4 time span, a visit-block resample moves the global period peak even for a real
  orbit.
- **Change (R3 verdict layer only, no re-run).** When P > 1500 d and T2 fails *only* on the bootstrap, the verdict is
  UNDECIDED, with the reason "period not pinned down by DR4", instead of DOES NOT PASS.
- **Unchanged.** Uniqueness failures and short-period bootstrap failures keep DOES NOT PASS. No SURVIVES verdict
  changes.
- **Why this one is different.** This amendment is motivated by an independent control, not by the C4 objects.
- **Still untested.** The injection test does not cover periods below 1700 d, so short-period bootstrap failures are
  not validated by it.

### A6: timing and effect on C4 (added after referee round 2)

- **When it was written.** A6 was written after the R3 per-source run finished (`out/per_source_A5.csv`, 21:18:03Z) and
  after the injection run (21:25:11Z), so the R3 values of the C4 objects had been seen. It was committed together with
  A5 in 6375257 (22:13:12Z).
- **Effect on C4.** A6 changes the reason of five C4 objects: 4041396206419566464, 5964984862850305920,
  356597326269550208, 5373830443304690176 and 5711064197286404992. It does not change their C4 verdict agreement (13/14). It raises category-level agreement from 6/14 to 7/14.
- **Its threshold.** The 1500-d cut is the frozen bootstrap-window break. The injection test starts at 1700 d. The only
  A6 cases between 1500 and 1700 d are two C4 objects.
- **Code fix after round 2.** A6 is now applied after the luminous tests, so a luminous long-period companion still reads
  DOES NOT PASS. Before the fix, none of the 9 A6 sources was luminous, so no verdict changes.
- **C4 table fix after round 2.** The table now quotes the frozen text verbatim, with tjayasinghe's follow-up wording in a
  separate column. HR 6266 counts as a category disagreement, because the audit confirms the orbit. That gives 7/14
  for R3.

## A7 (post-release correction): v1.0.1, 2026-12-11, after release

- **Trigger.** The claim's author, Varun Mathur, pointed out that Gaia-BHOI-059 (2232326539342829056, claim 18) has a
  published RV amplitude from public spectra: Mathur 2026, Zenodo 10.5281/zenodo.25082950. Five He I lines in the 12
  public HERMES spectra, measured at the DR4 orbital shape, give K = 28.5 ± 1.5 km/s (± 2.1 by jackknife).
- **Why v1.0 missed it.** In v1.0 this row was UNDECIDED only because DR4 has no SB1 orbit or RVS epochs for the star,
  so T3b had no input.
- **Change (amended battery R3 only).**
  - When DR4 gives no RV amplitude, T3b may use a published line-by-line RV amplitude, measured from public spectra at
    the DR4 orbital shape.
  - Its source is recorded in `data/external_rv.csv` and in the row's `t3b_how`.
  - The more conservative jackknife error is used.
  - Every T3b threshold is unchanged, and the frozen battery (R1) is unchanged.
- **Scope.** This is the only target with such an entry. No other source is re-run.
