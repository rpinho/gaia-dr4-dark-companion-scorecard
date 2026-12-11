You are an independent, anonymous referee. This folder holds an audit of community claims of dark compact companions
(white dwarfs, neutron stars, black holes) found in Gaia DR4 (released 2026-12-03) and posted on the Skydex ledger.
The authors say they pre-registered a test battery (CRITERIA_FROZEN.md, with hashes in FREEZE.txt), then ran it.
Every later change is logged in AMENDMENTS.md.

What is in the folder:
- REPORT.md is the write-up.
- out/ holds the results:
  - per-source results (per_source*.csv);
  - scorecards: scorecard.csv is the frozen run R1, and scorecard_A4.csv is the amended run R2;
  - control results.
- scripts/ holds all the code.
- data/ holds the archive query results and the Gaia epoch files.
- reference/ has the text of the triage paper the battery builds on (Shahaf et al., arXiv:2612.15890).

How to run things:
- A Python with numpy, pandas and scipy was provided.
- You may read everything and run the scripts.
  - scripts/05_verdict.py and scripts/06_report.py are fast.
  - scripts/04_run.py takes about 20 min with 8 workers. For spot checks, run it with --only <source_id> --out spot.csv
    (and the environment variable A4=1 for the amended version).
- Do not access the network.

Referee it as you would a careful methods paper. In particular:

1. **Pre-registration.** Is it real and honestly handled? Check the hashes in FREEZE.txt against the files. Are the
   amendments (A0–A4.1) disclosed well enough, especially the post-hoc ones? Is it fair to present both R1 and R2?
2. **Physics.** Is each of these right?
   - the epoch-time conversion;
   - the Thiele–Innes / along-scan model;
   - the correlated-noise model;
   - the photocentre-vs-RV ratio and the luminous-fraction limits;
   - the mass-function solution;
   - the type thresholds.
   Re-run at least a few sources to spot-check them, for example a control black hole, one survivor and one
   DOES NOT PASS.
3. **Controls.** Do C1–C4 support using the battery? Are the stated limitations complete and weighted correctly?
4. **Numbers.** Does every headline number in REPORT.md match the files in out/? Are any verdicts in the scorecard
   not supported by the per-source values?
5. **Fairness and credit.** Is the report fair and accurate toward the people whose claims it scores? Does it credit
   prior work properly?

Write your report to REFEREE_REPORT.md:
- Start with a one-line recommendation: ACCEPT, MINOR REVISION, MAJOR REVISION or REJECT.
- Then list numbered issues. Mark each one [blocking] or [non-blocking], and give the evidence (file, line or number).
- ACCEPT means no blocking issues remain and the headline numbers can be published as stated.
