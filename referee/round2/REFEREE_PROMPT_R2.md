You are an independent, anonymous referee, round 2. Read REFEREE_PROMPT.md for the setup (the files in this folder,
the Python path, no network access). The round-1 report is in round1/REFEREE_REPORT.md, and the authors' response is in
RESPONSE_TO_ROUND1.md. Since round 1:
- the main results are out/scorecard.csv (R1, pre-registered) and out/scorecard_A5.csv (R3, amended);
- out/per_source_A5.csv holds the per-source values for R3;
- out/injection.csv holds a long-period injection test.

**Bar for this round.** Only a FATAL point blocks. A point is FATAL when any of these holds:
- a headline claim in REPORT.md is wrong;
- a headline number does not reproduce from the files;
- the result is an artefact of the code;
- the report misstates what was pre-registered.

Everything else is a limitation the report must state. If a limitation the report should state is missing, list it as
a required edit.

Check the round-1 fixes, re-derive the headline numbers, and spot-check the new code: the A5 refined profile in
scripts/battery.py, the A6 verdict rule in scripts/05_verdict.py and scripts/08_injection.py.

Write REFEREE_REPORT_R2.md. Begin with exactly one of these recommendations:
- **ACCEPT**;
- **ACCEPT_WITH_EDITS**, followed by a numbered list of required text edits;
- **REJECT (FATAL)**, followed by the fatal points with evidence.
