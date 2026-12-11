**REJECT (FATAL)**

# Referee report, round 2: "Community Gaia DR4 dark-companion claims: a scorecard"

There are two fatal points. Both are narrow and mechanical to fix, and neither touches the central R1 or R3 survivor
counts, which reproduce exactly. Under this round's bar, though, each is a wrong headline claim or a misstatement of the
pre-registration, so each blocks. The required edits listed after them are not fatal. They should be made in the same
pass, so that round 3 can close.

## Fatal points

### F1. The headline sensitivity range "34–35 claims" is wrong by the report's own rule. It is a code artefact.

- **What the report says.**
  - Headline, REPORT.md:10: "R3's survivor count depends on bootstrap noise at the 0.90 bar for 3 sources: the range is 34–35 claims."
  - Limitations, REPORT.md:217: three sources lie within 2 s.e. of the bar, namely 180549365585406848, 407317999522242944 and 1850894135919411840, and "their R3 verdicts could flip with the seed, which gives the 34–35 range."
- **How the code computes it.** `scripts/06_report.py:52-53` counts a borderline source towards the upper end only if its
  R3 reason starts with `"orbit not robust: bootstrap"`. A6 (`scripts/05_verdict.py:20-24`) rewrites the reason of every
  bootstrap-only failure at P > 1500 d to `"period not pinned down by DR4 …"`. Claim 65 (407317999522242944) is therefore
  listed as borderline but silently dropped from the upper end.
- **Claim 65 is a real borderline survivor.**
  - In `out/per_source_A5.csv` it is class III, with no red excess, no T3b, T4 or T6 flag, unique_ok = True and
    boot_stable = 0.880 ± 0.010. The bootstrap is its only failure.
  - I set its bootstrap to 0.90 (T2 PASS) in a copy of `per_source_A5.csv` and re-ran `05_verdict.py`. R3 then has **36
    SURVIVES**, with claim 65 SURVIVES and type "secure".
- **The correct range.** By the stated 2-s.e. rule it is **34–36 claims** (33–35 sources), and 17–19 claims with the
  type secure, not 34–35.
- **What the seeds show.** I re-ran both live borderline sources under R3 with RNG seeds 1–5 (`04_run.py`, A4=1 A5=1).
  - Claim 65 gives 0.879, 0.880, 0.891, 0.868 and 0.880. Together with the published 0.880, it fails under all 6 seeds.
  - Claim 77 (1850894135919411840) gives 0.904, 0.914, 0.908, 0.915 and 0.910. Together with the published 0.913, it passes under all 6.
  - So 35 is stable in practice. The flaw is the stated range, not the count.
- **Fix: either of these.**
  - (a) Fix `06_report.py:52-53` to recognise the A6 reason, and quote 34–36.
  - (b) Replace the 2-s.e. rule with a stated empirical seed scan and quote what it gives.
  - Either way, the headline and the Limitations bullet must agree with the method stated.
- **Why it is fatal.** This range was the authors' answer to round-1 blocking issue 3. As published, it is a wrong
  headline claim.

### F2. The C4 table attributes reference findings to the frozen criteria that are not in them.

- **The claim.** REPORT.md:52 says: "tjayasinghe's finding is quoted from the frozen criteria, with the star names
  corrected (erratum A3)." Two rows are not quotes of `CRITERIA_FROZEN.md`. The text comes from `C4WHY` in
  `scripts/05_verdict.py:101,104`.
- **The HD 39660 row (192035070208792832; REPORT.md:62).**
  - The report gives: "near-1-yr period makes the light test unreliable."
  - The frozen text has "HD 39660 … undecided" (CRITERIA_FROZEN.md:188). The frozen row that carries this source ID,
    under the swapped name, reads "twin-level light" (line 187).
  - The quoted wording appears nowhere in the frozen file or anywhere else in the folder. It is essentially the
    rationale for the post-hoc A4(iii) one-year flag (AMENDMENTS.md:71).
  - The table then scores R3's one-year flag as "same reason: yes". That makes a post-hoc rule look as if it reproduces
    the pre-registered reference finding.
- **The HR 6266 row (5964984862850305920; REPORT.md:66).**
  - The report gives: "orbit confirmed; B dwarf companion not excluded."
  - The frozen text is "B dwarf not excluded" (line 191). "Orbit confirmed" comes from the authors' A4.1 note
    (AMENDMENTS.md:95), not from the frozen text.
  - Minor: "(K-dwarf pair)" in the HD 67065 row and "F-star pair" in the HD 241325 row are also additions to the frozen text.
- **Effect on the numbers.** None of this changes a number. The broad categories are the same, so the score is 13/14
  verdicts and 8/14 categories. It also stays 8/14 whether the findings follow the star names or the frozen IDs.
- **Why it is fatal.** It misstates what was pre-registered as the reference standard.
- **Fix.**
  - Quote the frozen text verbatim.
  - If the authors hold fuller wording from the audits themselves, add it in a separate column with its source, marked
    as not part of the frozen text.
  - State explicitly that after erratum A3 the findings follow the star names, so the findings attached to IDs
    192035070208792832 and 908925688127793792 differ from the frozen table rows.

## Required edits (not fatal; please make them alongside F1–F2)

1. **HR 6266 is not "the same reason."**
   - tjayasinghe's audit (per AMENDMENTS A4.1) confirms the 1600-d orbit. R3's reason is "period not pinned down by DR4".
     Both are UNDECIDED, but their reasons about the orbit contradict each other.
   - Either call the metric "same broad category" in the headline (REPORT.md:9 says "for the same reason"), or score HR 6266
     as a disagreement, which gives 7/14.
2. **Disclose A6's timing and its effect on C4.**
   - **Timing.** The R3 per-source run finished at 21:18:03Z (`out/R3.log`, `out/per_source_A5.csv`) and the injection run at
     21:25:11Z. A5 and A6 were committed together in 6375257 at 22:13:12Z. A6 was therefore written after the R3 per-source
     values, including those of the C4 objects, had been seen. The A6 entry must say so: AMENDMENTS.md:3 promises every
     entry states whether results had been seen. It must also give the commit time, as REPORT.md:23 promises.
   - **Effect on C4.** A6 changes the reasons of five C4 objects: 4041396206419566464, 5964984862850305920,
     356597326269550208, 5373830443304690176 and 5711064197286404992. It raises reason-level C4 agreement from **6/14 to
     8/14**; I recomputed this from `controls_c4_tjayasinghe_A5.csv`.
   - **The threshold.** A6 uses 1500 d, the frozen bootstrap-window break, while the injection test starts at 1700 d. The
     only two A6 cases between 1500 and 1700 d are both C4 objects: 4041396206419566464 at 1576 d and HR 6266 at 1599 d.
   - "Motivated by the injection test, not by C4" may stay, but these facts must be stated next to it.
3. **Scope of the injection test, and the A6 reason text.**
   - The injections use Δχ² = 500 or 3000, e = 0.3, and 8 hosts with P < 400 d. Pass rates rise with strength: at
     1700 d, 0/8 pass at Δχ² = 500 and 6/8 at Δχ² = 3000.
   - Three A6 claims have a near-period Δχ² far above the injected range:
     - claim 65: 4.6×10⁴;
     - 5373830443304690176: 1.25×10⁴;
     - HR 6266: 9.0×10³.
   - For these, the per-row reason "at P > 1500 d real orbits fail this bootstrap too … so this is not evidence against
     the companion" is an extrapolation. Qualify it in the scorecard and in the Long-periods limitation.
   - Also state that the injection test measures only false negatives. Nothing in the battery measures the false-alarm
     rate for spurious long-period orbits, since T2(a) has no power.
4. **The T6 archive check.**
   - REPORT.md:225 says `ipd_frac_multi_peak` and `blended` are 0 "for all 105 targets", and that this "was checked
     against the archive (`data/t6_flag_check.csv`)".
   - That file holds only 4 sources. Say that the local values are 0 for all 105, and that 4 were re-checked against the archive.
5. **When A4 was written.**
   - REPORT.md:213 says "A4 and A4.1 were written after R1 failed C4". A4 was committed at 20:29:20Z, after R0 and before
     R1 (AMENDMENTS.md:64).
   - Write "after R0 failed C4 (R1 reproduces R0's verdicts)".
6. **The A5(i) window widening, per source.**
   - For P > 1500 d, A5(i) widened the uniqueness near-window from ±10% to ±20%.
   - Claims 77 and 78 had R2 competing peaks at 1947 d (+13%) and 1992 d (+16%). Both now fall inside the window, so
     uniqueness no longer tests them.
   - Claim 77 is an R3 survivor. Say this in its row or in Limitations. Γ ∝ P^(−2/3), so the alternative period would
     move Γ by about 8%.
7. **The borderline list.** 180549365585406848 (HD 241325) is not dark-supported in R3. Its bootstrap can only move it
   between UNDECIDED and DOES NOT PASS (P = 943 d, so A6 does not apply). Say that it does not affect the survivor count.
8. **The C3 limitation.** REPORT.md:231 says the impostors "are rejected by triage". In R3, α Cir is rejected by T2
   uniqueness ("not unique (best 54.0 d)"), and it is not triaged. Reword.

## Recommended code fixes (not blocking)

- **A6 runs before the luminous test.** At `05_verdict.py:20`, the A6 branch comes before T3. A long-period bootstrap
  failure that also had a red excess, or T3b LUMINOUS, would read UNDECIDED instead of DOES NOT PASS (luminous).
  - I checked all 9 A6 sources: none has T3a RED EXCESS or T3b LUMINOUS, so no current verdict is affected.
  - Move the A6 branch below the luminous block.
- **The bootstrap still uses the coarse grid.** At `battery.py:240`, the A4(ii) bootstrap still evaluates each trial
  period on the coarse 19-combination (e, phase) grid plus the catalogue (e₀, t_p₀) at every period. That is the same
  asymmetry that A5(i) removed from uniqueness. I tested whether any survivor depends on it; see the next section. None
  does. Still, switching to `dchi2_refined`, or disclosing the difference, would make the two tests consistent.
- **Endpoint peaks are skipped.** The A5 peak finder (`battery.py:199-201`) skips grid endpoints. A profile that rises
  monotonically to the top of the grid can therefore never fail uniqueness. The top of the grid is now
  max(4000, 1.5P, 2×span), so this is minor.

## What I checked and found correct

- **The freeze.**
  - `shasum -a 256` of `CRITERIA_FROZEN.md` and `claims/claims_frozen.csv` matches FREEZE.txt.
  - The amendment times now match the git commits: 0b7a73f, e99bf62, d59bc7c, 30bf32a, ef7b6c2, a4f6d91 and 6375257.
  - What was frozen (the text) and what was not (the code, `data/`) is now stated.
- **Reproduction.**
  - In a scratch copy I re-ran `05_verdict.py` on `per_source.csv` and `per_source_A5.csv`, then `06_report.py`. All six
    scorecard and control CSVs and REPORT.md came out byte-identical.
  - I re-ran `04_run.py --only` under R3 (A4=1 A5=1, default seed) on five sources: control BH1 4373465352415301632;
    claim 56 (1507664470155950464, rescued by A5); claim 64 (1544909842430404480); 5270815309109405696 (DOES NOT PASS,
    C4); and claim 65 (407317999522242944). All values match `out/per_source_A5.csv` exactly. Claim 77 was run only
    under other seeds (see F1).
- **Headline numbers.** All of these match the files:
  - 84 / 83 / 80 / 79;
  - R1: 44 / 43 / 22, C4 11/14 (5/14 by reason);
  - R3: 35 / 34 / 18, C4 13/14 (8/14 by category);
  - C1 3/3, C2 19/21 (4 NS-secure), C3 2/2;
  - 100 T2 refits, all at p = 1/201;
  - injection 56/64 vs 7/64, with uniqueness passing in all 64 under both rules.
- **Survivor changes.** The nine R1→R3 survivor losses (claims 12, 16, 21, 22, 33, 62, 65, 78, 80) and the R2→R3 changes
  are each explained by the logged amendments.
- **Round-1 fixes.**
  1. The headline is reframed correctly: R1 failed C4 and its list is not validated; R3 is post-hoc.
  2. The A5(i) refined profile (`dchi2_refined`, Nelder–Mead from an 8×12 start grid, extended grid, matched window) is
     implemented as described. Claims 56 and 64 now pass, and the genuine aliases for claims 12 and 33 still fail.
  3. The bootstrap uses 1000 resamples with the s.e. reported. The range is the subject of F1.
  4. The A1 picker is fixed. R1 rows 38–40 now give the correct reasons ("not triaged … β < 0.277 / 0.209 / 0.094"),
     and no R1 verdict changed. A3 is completed.
  5. The times are corrected.
  6. The limitations from round-1 points 6–13 are present. The upper-edge list (claims 13, 75, 76) is complete: no other
     secure survivor has p95 past its type's upper edge.
  7. The BH27 and BHOI-059 credits are added.
  8. The class I reasons are explicit.
  9. The neighbour cone was retried; `cone_retry_ok.txt` records 0 neighbours.
  10. The A5(iii) RV flag fires on 2876698936572615424 alone (ρ = 0.16 ± 0.11).
- **The injection code (`08_injection.py`).** It removes the host orbit by WLS and keeps the real noise, scan angles and
  visits. It scales the injected orbit to the requested Δχ² in the whitened space orthogonal to the 5-parameter model,
  and passes the injected elements as the "catalogue". This is a fair false-negative test. The report's table
  reproduces from `out/injection.csv`.
- **Is the R3 long-period survivor bootstrap a code artefact? No.**
  - **Method.** For 8 R3 survivors with P > 1500 d, I re-ran the A4(ii) global-best bootstrap with Δχ² optimised by A5's
    own `dchi2_refined` at each of the 61 trial periods, 300 resamples each. I ran it with and without the catalogue
    (e₀, t_p₀) as a start; the results were identical.
  - **Results.** Stable fractions:

    | Source | Stable fraction |
    |---|---|
    | 3040827881977465344 | 0.977 |
    | 5449026524561550464 | 0.990 |
    | 5472171347404545152 | 0.990 |
    | 1507664470155950464 | 0.940 |
    | 1544909842430404480 | 0.990 |
    | 4621487687849776768 | 0.997 |
    | 4786110245252437632 | 1.000 |
    | 1850894135919411840 | 0.917 |

  - **Conclusion.** All pass, so the survivor verdicts do not depend on the catalogue-element privilege. Claim 77 stays
    close to the bar under every variant I tried.
  - **A caution on cruder fixes.** A cruder symmetric version (8 e × 24 phases, no Nelder–Mead) gave 0.867 for
    5449026524561550464. That came from quantisation in my grid: at Δχ² ≈ 4.5×10⁵, a 0.1% loss from the grid is about
    450. Any future change to the bootstrap should use the refined profile.
- **Tone and credit** remain fair to the finders. The "not evidence against the companion" wording for A6 is generous
  to them, apart from the extrapolation noted in edit 3.

## Summary for the editor

The pre-registered result (R1: 44 / 43 / 22, failed C4 at 11/14) and the amended result (R3: 35 / 34 / 18) are both
computed correctly, and they reproduce. The R3 survivors' orbit tests hold up under a stricter symmetric bootstrap. Two
things block publication:

- the headline sensitivity range (F1, a one-line code bug: it should read 34–36 by the stated rule);
- the C4 table's claim to quote the frozen criteria for two reference findings (F2).

Once those are fixed and edits 1–8 are made, I expect to recommend acceptance.
