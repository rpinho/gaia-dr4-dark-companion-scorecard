# Response to the round-1 referee report (round1/REFEREE_REPORT.md)

1. **Headline reframed.** R1 is now stated as the pre-registered battery that failed C4 (11/14), and its survivor
   list is called not validated. The amended battery is post-hoc and tuned on C4. Two independent checks were added
   or stated: C1–C3, which are unchanged, and a new long-period injection–recovery test (`scripts/08_injection.py`,
   `out/injection.csv`).
2. **Uniqueness on a coarse grid.** This is now A5(i):
   - Δχ² is maximised over (e, T_p) at every period, with Nelder–Mead from an 8×12 start grid.
   - The grid is extended to max(4000, 1.5P, 2×span) d.
   - The near-window is now the same as the bootstrap window.
   - Δχ² comes from the whitened residuals, so it is already in noise units, and the threshold stays at 10.
   - Claims 56 and 64 now pass, as the referee predicted.
3. **Seed dependence.** This is now A5(ii): 1000 resamples, with the binomial s.e. reported. The R3 count is quoted
   with its borderline sources (34–35).
4. **Orbit picker vs A1.** Fixed. The frozen battery was re-run as R1-final, and the run before the fix is kept.
   A3 is completed with every R0→R1 difference.
5. **Timestamps.** Replaced with the git commit times. AMENDMENTS.md now states what was frozen (the text) and what
   was not (the code).
6. **Injection test → A6 (new).** The injection test shows the A4(ii) global-best bootstrap fails most real orbits at
   P = 1700–3500 d (7/64 pass, against 56/64 under the frozen rules). Under A6, a bootstrap-only failure at P > 1500 d
   now reads UNDECIDED ("period not pinned down by DR4"), not DOES NOT PASS. A6 is motivated by the injection test,
   not by C4. No survivor changes.
7. **Non-blocking points 6–13.** Each is now in the Limitations section:
   - T2(a) has no power by construction, and the refit counts are corrected.
   - T6 is vacuous; checked against the archive in `data/t6_flag_check.csv`.
   - The T3b error budget, and the unused SB1 K1 values.
   - The type thresholds test one edge, with the survivors whose p95 crosses the upper edge listed.
   - The T5 fallback is not implemented.
   - The controls are weak where the decisions are made.
   - The T4 mean offset, and the unused verdict rule.

   Also fixed:
   - The ρ < 1 at 3σ case is now an R3 flag.
   - Class-I reasons are now explicit.
   - The C4 table quotes tjayasinghe's findings, with reason-level agreement (8/14 in R3).
   - BH27 (El-Badry 2026) and BHOI-059 (Gaia DPAC) are credited.
   - The neighbour cone for 5794629451816819840 was retried, with 0 neighbours found.
