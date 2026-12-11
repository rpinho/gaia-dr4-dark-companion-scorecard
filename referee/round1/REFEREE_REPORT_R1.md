**Recommendation: MAJOR REVISION**

# Referee report: "Community Gaia DR4 dark-companion claims: a scorecard"

## Summary

The audit is a serious and largely transparent piece of work. Most of the core astrometry and mass physics is right, the code reproduces every published table byte for byte, and the authors publish their post-hoc changes rather than hiding them. My problems are with what the headline numbers can claim and with the validation offered for them:

- The pre-registered battery (R1) failed its own pre-registered control C4. The frozen text says that outcome must be "reported as failed", and the report does not report it that way.
- The amended battery (R2) was tuned on the C4 objects and then validated on those same objects.
- R2's period-uniqueness rule, as implemented, produces spurious failures.
- R2's bootstrap verdicts change with the random seed.
- One orbit-selection bug contradicts amendment A1, and the A3 erratum that describes the R0→R1 changes is incomplete.
- The amendment timestamps disagree with the git history.

None of this is fatal. But the R2 count of 32 cannot be published as stated, and R1's count of 44 must be framed as the output of a battery that failed its control.

## What I checked and found correct

So that the authors know what does *not* need revisiting:

- **Freeze hashes verify.**
  - `shasum -a 256` of `CRITERIA_FROZEN.md` and `claims/claims_frozen.csv` match `FREEZE.txt`.
  - Both also match the blobs in the freeze commit `0b7a73f` (2026-12-11T19:35:08Z).
- **The outputs reproduce.**
  - Re-running `05_verdict.py` (on both per-source files) and `06_report.py` regenerates all six scorecard/control CSVs and `REPORT.md` byte-identically.
  - I re-ran `04_run.py --only` (frozen, and with `A4=1`) on six sources: control BH1 4373465352415301632; survivors 3040827881977465344, 6706374111666408960 and 5449026524561550464; and 4041396206419566464 and 1507664470155950464, which survive in R1 and fail in R2. All per-source values match `out/per_source*.csv` exactly.
- **Epoch-time conversion is correct.**
  - `obs_time_tcb` is in ns since J2010.0. A sample source averages to about 2016.35, and adding `obs_time_bary_corr` (in ns, a few hundred seconds) is right.
  - GAMS `ref_epoch` is 2017.5 for all 93 rows, so `t_periastron + 7.5×365.25 d` is the right origin (`04_run.py:12,198`).
  - `obs_time_rv` is in days since J2010, and `rv_time_days_j2010` handles it correctly. J2010.0 = JD 2455197.5 is correct.
- **The Thiele–Innes / along-scan model is correct.**
  - The design is `w = Δα* sinψ + Δδ cosψ + ϖ f_AL + …`, with orbit columns `(sψX, sψY, cψX, cψY)` ↔ `(B, G, A, F)` (`battery.py:66-72,210`).
  - `thiele_innes()`, the a0 recovery `u + √(u² − v²)` and the inverse Campbell conversion in `04_run.py:44-47` are all standard.
  - **Independent confirmation of the conventions:** T4's predicted Hipparcos–Gaia PMa matches the observed one for 23 Lyn (P = 8289 d): predicted (−5.15, 5.99) against observed (−5.25, 6.20) mas/yr, χ² = 1.3. For HIP 28054 the match is χ² = 0.13. Those matches would not happen with a wrong time origin or wrong TI signs.
- **The correlated-noise model matches the frozen text:** block-diagonal `diag(σ² + s²) + τ²J`, fitted by maximum likelihood on a grid, then a GLS fit via a Cholesky whitener (`battery.py:78-100`).
- **The mass function is correct.**
  - `solve_m2` solves `M2³/(M1+M2)² = Γ³`, consistent with the GAMS definition of Γ (`gams_columns.txt`, "cube root of the astrometric mass function").
  - The SB1 mass function `1.0361e-7 (1−e²)^{3/2} K³ P` is correct.
  - The controls recover sensible masses: BH1/BH2/BH3 p50 = 9.69 / 8.40 / 32.0 Msun.
- **The photocentre-vs-RV relations are correct.** `K_dark = 2π a1 sin i / (P√(1−e²))` and `β = (1 − 1/ρ) q/(1+q)` are both right. The darkness rule uses `min(single, pair)`, as frozen.
- **T1 classes match Shahaf et al.** (reference text, §2.1): MS excluded when P_MS < p0; MS pair excluded when P_TR < p0.
- **Every verdict is supported by its per-source values.**
  - I re-derived every survivor (44 in R1, 32 in R2) from `per_source*.csv` and found zero inconsistencies.
  - All headline counts match the files: 84 / 83 / 80 / 79; 44 / 43 / 22; 32 / 31 / 15; controls 3/3, 19/21 (4 NS-secure), 2/2, 11/14 and 13/14; "8 of 21" T4 matches.
- **The HD 39660 / HD 67065 swap (A3) is right.** The Hipparcos cross-match puts 192035070208792832 at HIP 28054 and 908925688127793792 at HIP 39785, which is consistent with the corrected names.

## Issues

### 1. [blocking] R1 failed its pre-registered control, and R2 is validated on the same objects it was tuned on

- `CRITERIA_FROZEN.md` §4 says: "the battery must pass these, or it is reported as failed". R1 gets 11/14 on C4, against a bar of ≥ 90% (`out/controls_c4_tjayasinghe.csv`).
  - REPORT.md line 8 nevertheless headlines "Frozen battery (R1): 44 claims survive". The failure appears only obliquely, in line 10 ("R1 does not (11 of 14)").
  - The headline must say plainly that the pre-registered battery failed control C4, so its survivor list is not a validated result.
- R2's 13/14 is not evidence of validity, because every post-hoc change was motivated by a C4 object:
  - A4(i) and A4(ii) by 4041396206419566464;
  - A4(iii) by 192035070208792832 (HD 39660);
  - A4.1 by 5964984862850305920 (HR 6266).
- C1 and C2 were untouched by A4, which is to the authors' credit. But all of them except BH3 have P ≤ 1277 d. Meanwhile 9 of the 13 R1→R2 verdict changes are at P > 1500 d (claims 16, 21, 22, 34, 56, 64, 65, 77, 78), a regime where A4 has essentially no out-of-sample control.
- **Requested:**
  - Re-word the headline: R1 = pre-registered, failed C4; R2 = post-hoc, exploratory.
  - Add a hold-out check of A4 at long periods, for example injection–recovery of synthetic long-period orbits in real epoch data, or known long-period astrometric binaries with independent RV orbits.

### 2. [blocking] A4(i)/A4.1 uniqueness is evaluated on an (e, phase) grid too coarse for a "dip > 10 Δχ²" rule

- The periodogram maximises over only 19 (e, phase) combinations per period: e ∈ {0, 0.3, 0.6, 0.85} × 6 phases (`battery.py:102-125`). For eccentric, high-S/N orbits, adjacent grid periods differ by far more than 10 in Δχ²:
  - 3040827881977465344 (e = 0.87): Δχ² swings by about 10⁴ between neighbouring grid points;
  - 1507664470155950464: swings of about 10².
- The "local maxima" and "dips" that A4.1 relies on are therefore largely grid quantization. On top of that, D_near includes the exact catalogue (e, T_p) (`battery.py:156`), while competing periods get only the coarse grid. That asymmetry is a further bias.
- I re-scanned four sources with 40 e-values × 48 phases (script available on request):
  - **Claim 56, 1507664470155950464** (R2: "not unique (best 3030.8 d)", bootstrap 0.96): one smooth ridge from 2200 to 3500 d (Δχ² from +2.8 down to −17.5 relative to the catalogue), with no dip anywhere. This is exactly the "broad single peak" that A4.1 says must not fail.
  - **Claim 64, 1544909842430404480** (R2: "not unique (best 2130.6 d)", bootstrap 0.96): a single peak at 1755–1826 d that declines monotonically through 2136 d (−11.4). Again no separate solution.
  - **Claim 12, 2244790053399892608:** a genuine alias at 226.5 d (−0.4), so A4(i) correctly catches this one. **Claim 33** (alias near 815 d, about −11) is also genuine.
  - **4041396206419566464:** not "two equal peaks (697 vs 696)" as AMENDMENTS A4 says, but a plateau from 1520 to 2700 d, flat to within about 2. R2 flags it at 2262 d, not at 2021 d. Its failure stands on the bootstrap result (0.53).
- **Consequence:** under the rule the authors actually wrote, claims 56 and 64 (both class III, no flags) should be R2 SURVIVES. That makes the R2 count at least 34, not 32.
- **Requested:**
  - Optimise (e, T_p) continuously, or on a much finer grid, at every trial period before applying any peak or dip logic.
  - Scale the dip threshold to the noise, not to an absolute 10.

### 3. [blocking] R2 bootstrap verdicts depend on the random seed

- A4(ii) uses 100 resamples against a bar of 0.90; the binomial standard error is about 0.03. I re-ran with `RNG_SEED` set to 1, 2 and 3 (default 20261211):

  | source | default | seed 1 | seed 2 | seed 3 |
  |---|---|---|---|---|
  | 407317999522242944 (claim 65; R1 SURVIVES) | 0.87 | **0.90 (pass)** | 0.82 | 0.89 |
  | 5964984862850305920 (HR 6266) | 0.87 | **0.90 (pass)** | 0.86 | 0.89 |
  | 1850894135919411840 (claim 77) | 0.84 | 0.87 | 0.90 | 0.95 |

- Under seed 1, claim 65 becomes an R2 survivor. Combined with issue 2, the R2 survivor count lies roughly in 32–35 depending on arbitrary implementation choices.
- **Requested:** use ≥ 1000 resamples, report the bootstrap fraction with its uncertainty, and quote the R2 counts with that sensitivity.

### 4. [blocking] The orbit picker contradicts A1, and the A3 erratum is incomplete

- `04_run.py:70-73` returns "SB1-only" as soon as the main NSS table has an SB1 row, without looking at `nss_two_body_orbit_supp`. A1 names "the three mass-ratio-reversal stars" as carrying supp orbits and defines SB1-only as "no astrometric solution in any of the three tables". The supp table holds:
  - 356597326269550208: OrbitalPoorlyConstrained, P = 2932 d;
  - 5373830443304690176: OrbitalPoorlyConstrained, P = 3224 d;
  - 5711064197286404992: AstroSpectroSB1, P = 1844 d, significance 38, K1 = 11.8 km/s.
- Scorecard rows 38–40 therefore give a wrong reason ("SB1 orbit only…") for this finder's claims.
- With A1 implemented (a 6-line patch to `pick_orbit`):
  - the R1 verdicts stay UNDECIDED, but now because β_max exceeds the star and pair light fractions;
  - the R2 verdicts become DOES NOT PASS, with bootstrap fractions 0.14, 0.74 and 0.86 (the first two also fail uniqueness);
  - the R2 breakdown moves from 18 DOES NOT PASS / 28 UNDECIDED to 21 / 25.
- A3 says the R0 bug affected three targets. `out/R0_buggy/per_source.csv` shows these three mass-ratio stars were also run on SB1 elements (M2 = 500 Msun, the solver bound), along with 4124872198717934720.
- A3 also says "R1 is the frozen battery with only the bug fix". In fact T4 was entirely absent in R0 (all T4 fields empty) and present in R1 for eight sources, and α Cir's orbit selection changed.
- I confirmed that no claim's verdict changed between R0 and R1. Still, the erratum must list every difference between the two runs.

### 5. [blocking] Amendment timestamps are inconsistent with the git record

Each amendment's stated time is *later* than the commit that contains it:

| Amendment | Stated time | Containing commit (UTC) |
|---|---|---|
| A0 | ~19:45Z | `e99bf62` at 19:35:24 |
| A1 | ~19:55Z | `d59bc7c` at 19:38:03 |
| A2 | ~20:05Z | `30bf32a` at 19:40:55 |
| A4 | ~20:35Z | `ef7b6c2` at 20:29:20 |
| A4.1 | ~21:20Z | `a4f6d91` at 20:44:59 |

- The pre-registration's credibility rests on ordering claims such as "before any battery run" and "after R0, before R1/R2", and these cannot be checked against the stated times.
- The implementation was not under version control at the freeze:
  - `battery.py` was first committed 3 minutes after the freeze;
  - `04_run.py`, including the code that produced R0, was first committed after R0 ran, so the R0 code cannot be recovered;
  - most `data/*.parquet` files are untracked.
- Freezing only the text is acceptable practice, but it should be said explicitly.
- **Requested:** correct the times from git, and state what was and was not frozen.

### 6. [non-blocking] T2(a) has no power by construction, not only "in this sample"

- The null sign-flips visit blocks of the 5-parameter residuals, which contain the orbit. The trial variance is therefore set by the signal itself, and the trial maximum is about half of D for any coherent orbit:
  - HD 165353: D = 3.28×10⁶, trial median 1.62×10⁶;
  - BH1: D = 14879, trial median 8168.
- p = 1/201 is guaranteed. A meaningful false-alarm test would simulate from the fitted C(s, τ) under the 5-parameter model.
- REPORT.md line 190 says "Every one of the 104 refits". In R1 and R2 there are 97 refits (non-null `p_noise`); 104 was R0's count.

### 7. [non-blocking] Grid and window details

- The uniqueness window is ±10% (`battery.py:154`), while the bootstrap's stable window is ±20% for P > 1500 d (`battery.py:183`). A peak at +19% can therefore be "not unique" and "stable" at the same time.
- The P grid stops at 4000 d (`battery.py:151`), so the near-window is empty for 3040827881977465344 (4485 d), 23 Lyn (8289 d) and BH3 (4143 d). For these, uniqueness compares the grid with the exact catalogue solution only.
- I checked 3040827881977465344 with a fine scan. It shows one smooth ridge, with Δχ² within 10 of the catalogue value between about 4000 and 4900 d, so its pass is genuine. The grid should still extend to at least 2× the baseline.

### 8. [non-blocking] T6 is nearly vacuous, and missing inputs count as a pass

- In `data/gaia_source.parquet`, `ipd_frac_multi_peak` and `blended` are the string "0" for all 105 sources. Please confirm these are not nulls that were filled in.
- `ipd_gof_harmonic_amplitude` is non-null for only 15 sources, none of them among the 31 R2 survivors.
- No neighbour within 2" has ΔG < 3.
- The failed cone search for 5794629451816819840 is treated as "no flag", so claim 62 is SURVIVES in R1. It should be "not evaluable", which makes R1 43.
- The Limitations section mentions only RUWE. It should say that T6 tested essentially nothing for the survivors.

### 9. [non-blocking] T3b details

- **The test is one-sided.** ρ is physically ≥ 1, so ρ well below 1 signals an inconsistency between the astrometric and RV orbits. Two examples go unflagged:
  - survivor 5472171347404545152: ρ = 0.74 ± 0.20;
  - control 1350295047363872512: ρ = 0.62 ± 0.20.
- **The error budget is incomplete.** σ_ρ omits the errors in inclination, e and P (`04_run.py:160`).
- **Available SB1 orbits go unused.** DR4 SB1 / AstroSpectroSB1 K1 values exist for some GAMS "Orbital" sources but are not used, for example survivor 2682965155260322688 (K1 = 20.1 and 20.3 km/s) and HD 39660 (K1 = 23.0 km/s). They would give a useful cross-check.

### 10. [non-blocking] The type thresholds are one-sided

- "Secure" never checks an upper edge. Two NS claims are called "NS secure" with p95 in the BH range or the mass gap:
  - claim 75: p95 = 3.11;
  - claim 76: p95 = 2.84.
- WD "secure" rests on p50 ≤ 1.38 alone.
- I suggest reporting the probability mass in the WD, NS and gap/BH ranges, or adding p95 conditions.
- The T5 fallback to the finder's M1 is not implemented (`04_run.py:129-130`). As a result, the three `gaia-dr4-wd-dark-companions` targets have no M2.

### 11. [non-blocking] The controls are weak where the decisions are made

- **C3 is nearly vacuous.** Its impostors give M2 = 0.006 and 0.014 Msun (`out/controls.csv`). They are rejected by class I or "not triaged" and never exercise T3a or T3b at the relevant masses.
- **There is no control for the main failure modes.** No control covers a luminous companion at 1.3–3 Msun or a long-period orbit (beyond BH3).
- **C4 is scored on the verdict only.** Any "not SURVIVES" counts as agreement, so some matches are agreements in label only:
  - 3401898906303342848: tjayasinghe found a "luminous Be companion"; the battery says "SB1 orbit only".
  - 5373830443304690176: tjayasinghe found it "luminous"; the battery says "SB1 orbit only", which is the issue-4 bug.
  - HR 6266: tjayasinghe's refit confirms the 1600-d orbit (A4.1 text), yet R2 calls it "orbit not robust", and this is scored as agreement. It is a demonstrated false negative of A4(ii), and it also flips with the seed (issue 3).
- Please report agreement at the level of reasons as well as verdicts.

### 12. [non-blocking, but must be fixed before publication] Fairness and credit

- **Required credits are missing.** `CRITERIA_FROZEN.md` §5 requires crediting El-Badry (2026, arXiv:2612.05617) for Gaia BH27 and Gaia DPAC for Gaia-BHOI-059. Neither appears in the REPORT.md Credit section (lines 15–18), and scorecard rows 17–18 credit only the Skydex posters.
- **The C4 table misstates the reference audits.** Its "tjayasinghe" column reads "not shown" for 13 of 14 rows (`06_report.py:98`). This erases findings that are listed in the frozen §4: "orbit not robust", "luminous Be companion", "B dwarf not excluded", "F pair not excluded", "twin-level light" and others. The audits are the paper's reference standard and should be quoted accurately.
- **Some reasons are wrong or unhelpful.**
  - Rows 38–40 give an incorrect reason (issue 4).
  - Rows 6–7 give only "I" as the reason (`05_verdict.py:35` fallback). It should read, for example, "class I; RV ratio consistent with dark, but class I cannot be promoted under the frozen rule".
- **The long-period wording needs qualifying.** The "Long periods" limitation should say that part of R2's long-period failures are artefacts of the grid (issue 2), because named finders' claims (e.g. claims 56 and 64) are being marked "orbit not robust".
- **The tone is otherwise good.** The "scorecard, not a dunk" wording and the statement that non-passing claims were reasonable to post are appropriate.

### 13. [non-blocking] Minor deviations not listed in AMENDMENTS.md

- T4 uses the mean offset over the Hipparcos window (`battery.py:319-321`) instead of the frozen offset at 1991.25. This is reasonable, but undisclosed.
- `05_verdict.py:39` adds a rule, "T2 N/A → UNDECIDED", that is not in the frozen verdict order. It never triggers.

## What would make this acceptable

1. Reframe the headline:
   - R1 = pre-registered, failed C4 (11/14);
   - R2 = post-hoc, tuned on C4, not independently validated.
2. Fix the orbit picker per A1, extend the period grid, and do proper (e, T_p) optimisation before the A4.1 peak logic.
3. Use ≥ 1000 bootstrap resamples, then re-run R2 and quote the count with its seed and threshold sensitivity.
4. Correct the amendment timestamps from git. Complete A3 with the full list of R0→R1 differences.
5. Fix the credit and C4-table text, and add reason-level C4 agreement.
6. Ideally, add a long-period injection–recovery control.

The R1 numbers (44 / 43 / 22) are computed correctly and can stay in the paper, but only as the output of a battery that failed its pre-registered control. The R2 numbers (32 / 31 / 15) should not be published until issues 2–4 are resolved.
