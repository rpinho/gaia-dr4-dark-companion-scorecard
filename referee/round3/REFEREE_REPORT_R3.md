**ACCEPT_WITH_EDITS**

Required text edits (none is fatal and none changes a number):

1. **Give the size of A6's effect on C4.**
   - REPORT.md:220 says A6 "raised the category-level C4 agreement". AMENDMENTS.md:196 says only that A6 "does not change their C4 verdict agreement".
   - Round-2 edit 2 asked for the effect to be stated next to the "independent control" sentence. Under the current scoring (HR 6266 counted as a disagreement), A6 raises category agreement from **6/14 to 7/14**. Verdict agreement stays at 13/14.
   - Put "6/14 → 7/14" in both places. Evidence: I disabled the A6 branch in a scratch copy of `05_verdict.py` and re-ran it on `per_source_A5.csv`. That gives `C4 13/14 (same broad category: 6/14)`, with 35 SURVIVES unchanged.
2. **Mark the period extrapolation in the two A6 rows below 1700 d, as the Δχ² extrapolation already is.**
   - The A6 reason text says "in the injection test real orbits at P >= 1700 d … usually fail this bootstrap too". It is applied unchanged to claim 16 (4041396206419566464, P = 1576 d) and claim 34 (HR 6266, P = 1599 d). Both lie below the injected period range.
   - Limitations (REPORT.md:220) discloses this, but those two rows do not. The Δχ² case got a per-row note ("above the injected range, so this is an extrapolation"), so these rows need the matching note: "P below the injected range (1700 d), so this is an extrapolation".
   - "Usually fail" is true over all injections (57/64 fail), but not in every cell: at P = 1700 d and Δχ² = 3000, 6/8 *pass*. Claim 78 (P = 1716 d, Δχ² = 1613) sits between the 0/8 and 6/8 cells. Either quote the aggregate ("57 of 64 injected orbits fail it") or drop "usually".

---

# Referee report, round 3: "Community Gaia DR4 dark-companion claims: a scorecard"

## Summary

Both round-2 fatal points are resolved, all eight round-2 required edits are made, and every headline number re-derives from `out/`. No new fatal point turned up:
- no headline claim is wrong;
- no headline number fails to reproduce;
- the survivor counts are not a code artefact;
- the pre-registration is not misstated.

The two edits above are small disclosure fixes to wording.

## F1 (sensitivity range): resolved

- **The code fix.** `scripts/06_report.py:52-59` now counts a borderline source towards the upper end only if:
  - its R3 reason is a bootstrap-only failure, under either the old reason or the A6 reason (`"period not pinned down by DR4 (bootstrap"`);
  - its darkness is supported;
  - it is otherwise clean.
- **The borderline list is complete.** Under the stated rule, |b − 0.90| < 2 s.e., the sources in `out/per_source_A5.csv` are:
  - 407317999522242944 (claim 65): z = −1.95;
  - 1850894135919411840 (claim 77): z = +1.37;
  - 180549365585406848 (HD 241325): z = +1.47.

  The next nearest are 1544909842430404480 (z = +2.84) and HR 6266 (z = −3.24), both outside the rule.
- **I checked the range independently.** In a scratch copy I edited `per_source_A5.csv` and re-ran `05_verdict.py`:

  | Change | SURVIVES (claims) | Sources | Type secure |
  |---|---|---|---|
  | claim 65 set to bootstrap 0.90 / PASS | 36 | 35 | 19 |
  | claim 77 set to bootstrap 0.89 / FAIL | 34 | 33 | 17 |

  So "34–36 claims (17–19 with the type secure)" at REPORT.md:10 is correct. Limitations (REPORT.md:223) gives the same range and method. HD 241325 is correctly described as unable to change the count (P = 943 d, so A6 does not apply).
- **Non-blocking code note.** `would_survive()` does not check the A5 RV-consistency flag or the class I rule; it treats `t3b_dark` as enough for any class. Neither matters for the three current borderline sources, which are class III or have no RV flag. Tighten it if the code is reused.

## F2 (C4 frozen text): resolved

- **Every "Frozen text" cell matches the frozen file verbatim.** I compared all 14 cells at REPORT.md:60-73 with `CRITERIA_FROZEN.md:182-193`, row by row for each source ID. The swapped-label rows say so explicitly ("frozen row labelled HD 67065 / HD 39660").
- **The fuller wording is separated.** It sits in its own column, headed "not frozen", and each entry names its Skydex follow-up.
  - I could not verify that wording offline. Within the folder it appears only in the authors' code and outputs (`05_verdict.py` C4WHY), and the network is off limits.
  - It does not affect any score. The category labels come from the frozen findings, assigned by star name per erratum A3. Assigning them by source ID instead swaps which of 192035070208792832 and 908925688127793792 agrees, and the total stays 7/14.
- **The ID/name swap is explained** at REPORT.md:54.
- **HR 6266 now counts as a category disagreement.** The code does this through the `orbit_ok` flag. The metric is called "same broad category" everywhere: the headline, the controls table and the C4 table. Recount from the table: 7 "yes" of 14.

## Round-2 required edits 1–8

| # | Edit | Status |
|---|---|---|
| 1 | HR 6266 scored as a disagreement (7/14) | Done (REPORT.md:56, 71) |
| 2 | A6 timing and effect on C4 | Timing done and verified (see below). The five C4 objects and the 1500 vs 1700 d threshold are stated. The size of the effect is still missing: required edit 1 above |
| 3 | Δχ² extrapolation in rows; injection scope; false-alarm rate not measured | Done (rows for claims 21, 22, 34, 39, 65; REPORT.md:225-226). The period counterpart is required edit 2 above |
| 4 | T6 archive wording | Done (REPORT.md:235; `data/t6_flag_check.csv` has 4 rows) |
| 5 | A4 timing | Done (REPORT.md:218) |
| 6 | A5(i) window widening for claims 77/78 | Done (REPORT.md:227). The 8% is right: (1947/1720)^(−2/3) = 0.92 |
| 7 | HD 241325 cannot change the count | Done (REPORT.md:223) |
| 8 | C3 wording | Done (REPORT.md:241). `controls_A5.csv` gives 2M0508-21 NOT SUPPORTED (class I), and α Cir DOES NOT PASS on "not unique (best 54.0 d)", not triaged |

**A6 timing checked against the files.**
- `out/R3.log` and `out/per_source_A5.csv` are both stamped 21:18:03Z.
- `out/injection.csv` is stamped 21:25:11Z.
- Commit 6375257 is at 22:13:12Z.

These match AMENDMENTS.md:192-194.

**The recommended code fixes.**
- A6 now applies only when there is no luminous result: `a6 and not lum` in `05_verdict.py`. A luminous long-period source therefore falls through to DOES NOT PASS (luminous).
- The coarse-grid bootstrap is disclosed at REPORT.md:228.

## Reproduction of the headline numbers

- **Byte-identical rebuild.** In a scratch copy I re-ran `05_verdict.py` on `per_source.csv` and `per_source_A5.csv`, then `06_report.py`. These all came out byte-identical:
  - `scorecard.csv` and `scorecard_A5.csv`;
  - `controls.csv` and `controls_A5.csv`;
  - `controls_c4_tjayasinghe.csv` and `controls_c4_tjayasinghe_A5.csv`;
  - REPORT.md.
- **Code unchanged since round 2.**
  - Since 6375257, only `05_verdict.py`, `06_report.py`, the derived CSVs and the text files changed. `battery.py`, `04_run.py`, `per_source*.csv` and `injection.csv` did not.
  - So the round-2 spot re-runs of `04_run.py` still hold. Those covered BH1, claims 56, 64 and 65, and 5270815309109405696.
  - The clean-room scripts are identical to the repository scripts.
- **The round-2 fixes changed no verdict.** Against the 6375257 `scorecard_A5.csv`: 0 verdict changes, 0 type changes. Reason text changed only on the 9 A6 rows (claims 16, 21, 22, 34, 38, 39, 40, 65, 78), all class III or untriaged, none luminous.
- **Every headline number matches.**

  | Item | Value | Matches |
  |---|---|---|
  | Claims / sources / in scope / with a DR4 orbit | 84 / 83 / 80 / 79 | yes |
  | R1 survivors: claims / sources / type secure | 44 / 43 / 22 | yes |
  | R1 C4 | 11/14; category 5/14 | yes |
  | R3 survivors: claims / sources / type secure | 35 / 34 / 18 | yes |
  | R3 C4 | 13/14; category 7/14 | yes |
  | C1 / C2 / C3, both runs | 3/3; 19/21 (4 NS-secure); 2/2 | yes |
  | T2(a) refits, both runs | 100, every one at p = 1/201 | yes |

- **The injection table matches `out/injection.csv` cell by cell.**
  - R1: 8, 8, 7, 8, 7, 7, 6, 5 = 56/64.
  - R3: 0, 6, 0, 1, 0, 0, 0, 0 = 7/64.
  - Uniqueness passes 64/64 under both rules.
- **The freeze hashes verify.** `shasum -a 256` of `CRITERIA_FROZEN.md` and `claims/claims_frozen.csv` matches FREEZE.txt.

## Assessment

- **R1, the pre-registered result,** is reported honestly. It is presented as failing its own C4 control, and its survivor list is explicitly not validated.
- **R3** is presented as post-hoc, with every amendment's timing and motive on the record. Its count (35) is stable:
  - across seeds (round 2's seed scan);
  - against the coarse-grid bootstrap privilege (round 2's refined-profile bootstrap);
  - within the stated 34–36 noise range (this round).
- **The remaining weak points are disclosed in Limitations.** These are T2(a) having no power, no false-alarm control at long periods, the thin C3, and one-edge type checks. The tone toward the finders stays fair.

Once edits 1–2 are made, the report can be published as stated.
