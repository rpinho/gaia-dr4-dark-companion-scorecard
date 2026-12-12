"""Draft one Skydex follow-up (kind: audit) per tested object, from the R1/R2 scorecards. Drafts only: never opened
from here. RELEASE_URL is filled in by the orchestrator at release."""
import os, sys, yaml, pandas as pd, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import battery as B
W = B.W; OUT = f"{W}/out"; DR = f"{W}/pr_drafts"
RELEASE_URL = os.environ.get("RELEASE_URL", "RELEASE_URL")
DATE = os.environ.get("DRAFT_DATE", "2026-12-11")
r1 = pd.read_csv(f"{OUT}/scorecard.csv", dtype={"source_id": str})
r2 = pd.read_csv(f"{OUT}/scorecard_A5.csv", dtype={"source_id": str})
ps = pd.read_csv(f"{OUT}/per_source_A5.csv", dtype={"source_id": str}).set_index("source_id")
C4DIS = {"3040827881977465344": "- tjayasinghe's audit of this object called its darkness undecided. This battery "
           "calls it dark (GAMS class III; RV amplitude ratio 1.24 +/- 0.13, under the 3-sigma luminous bar) and does "
           "not settle that disagreement. That audit is the more detailed one."}
EXTRA = {"2232326539342829056": "- v1.0.1: this row's RV light test uses Varun Mathur's line-by-line HERMES amplitude "
           "(K = 28.5 +/- 2.1 km/s from five He I lines in the 12 public HERMES spectra; Zenodo 10.5281/zenodo.25082950). "
           "DR4 has no RV for this star, so v1.0 had this row UNDECIDED. With that amplitude the ratio to the dark-companion "
           "prediction is 0.93 +/- 0.07, and the verdict is SURVIVES, BH by mass. Thanks to Varun for pointing it out."}
NAMES = {"192035070208792832": "HD 39660", "908925688127793792": "HD 67065"}

def f(x, fmt="{:.2f}"):
    return "n/a" if x is None or (isinstance(x, float) and np.isnan(x)) else fmt.format(float(x))

n = 0
for (fid, sid), g in r2.groupby(["finding_id", "source_id"], sort=False):
    b = g.iloc[0]
    if b.verdict == "NOT TESTED":
        continue
    a = r1[(r1.finding_id == fid) & (r1.source_id == sid)].iloc[0]
    p = ps.loc[sid]
    multi = (r2.finding_id == fid).sum() > 1
    tag = NAMES.get(sid, f"Gaia DR4 {sid}")
    slug = f"dr4-dark-companion-scorecard-{sid}" if multi else "dr4-dark-companion-scorecard"
    v2 = b.verdict.lower()
    summary = (f"{tag}: {v2} in a scorecard of all Skydex DR4 dark-companion claims (GAMS triage, epoch-astrometry "
               f"refit, RV light test, mass limits). {(lambda t: t[0].upper() + t[1:])(str(b.reason).split('; ')[0].split(' (RV light')[0].rstrip('.'))}.")
    if len(summary) > 280:
        summary = summary[:276].rsplit(" ", 1)[0] + "..."
    orbit = (f"P = {f(b.P, '{:.1f}')} d, e = {f(b.e)}, source {b.orbit_src}. Correlated-noise refit of the DR4 epoch "
             f"astrometry: {f(p.get('n_transits'), '{:.0f}')} transits in {f(p.get('n_visits'), '{:.0f}')} visits; period unique: "
             f"{p.get('unique_ok')}; visit bootstrap stable in {f(p.get('boot_stable'))} of resamples (bar 0.90)")
    if b.orbit_src == "SB1-only":
        orbit = f"SB1 orbit only (P = {f(b.P, '{:.1f}')} d): no astrometric orbit in DR4, so no refit"
    ext_src = " (K from Mathur 2026 HERMES, Zenodo 10.5281/zenodo.25082950)" if "external" in str(p.get("t3b_how")) else ""
    light = (f"GAMS colour excess: {b.t3a if isinstance(b.t3a, str) else 'n/a'}"
             f"{'' if pd.isna(b.ce) else f' (CE = {float(b.ce):.3f})'}; RV amplitude / dark prediction: "
             f"{'n/a' if pd.isna(b.rho) else f'{float(b.rho):.2f} +/- {float(b.rho_err):.2f}'}{ext_src}")
    mass = ("n/a" if pd.isna(b.m2_p50) else
            f"{f(b.m2_p05)} / {f(b.m2_p50)} / {f(b.m2_p95)} Msun (5th/50th/95th percentile), M1 = {f(b.M1)} Msun "
            f"({b.m1_src}). Claimed: {b.claimed_type} {b.claimed_m2 if isinstance(b.claimed_m2, str) else ''}".strip())
    meta = dict(parent=fid, id=slug,
                title=f"DR4 dark-companion scorecard: {b.verdict.capitalize()} ({tag})",
                kind="audit", author="Ricardo Pinho (@rpinho)", date=DATE, summary=summary,
                repo=RELEASE_URL,
                evidence=[
                    dict(label="Data checked", value="Gaia DR4 nss_two_body_orbit (+supp, bh), gaia_source, ap_xp, "
                         "DataLink EPOCH_ASTROMETRY and EPOCH_PARAMETERS_RVS_SINGLE (ESA archive); GAMS triage "
                         "catalogue (Shahaf et al., arXiv:2612.15890); Hipparcos new reduction + DR3 for the PMa"),
                    dict(label="GAMS triage class", value=f"{b.t1_class}" + ("" if pd.isna(b.p_tr) else f" (P_TR = {float(b.p_tr):.3g})")),
                    dict(label="Orbit", value=orbit),
                    dict(label="Light of the companion", value=light),
                    dict(label="Companion mass", value=mass),
                    dict(label="Verdict", value=f"{b.verdict} with the amended battery (R3); {a.verdict} with the "
                         f"pre-registered battery (R1). Reason: {b.reason}"),
                ])
    body = ["## Findings",
            f"- This is one row of a scorecard of all {r2.shape[0]} Skydex DR4 dark-companion claims, run with one "
            "battery frozen before the run (R1) and an amended version (R3) whose post-hoc changes are all disclosed. "
            "Full table, code and amendments: " + RELEASE_URL + " (DOI 10.5281/zenodo.25107656, all versions).",
            f"- Verdict: **{b.verdict}**. {str(b.reason)[0].upper() + str(b.reason)[1:]}.",
            "- SURVIVES means the claim passed every test in the battery. It is not a confirmation. UNDECIDED means a "
            "dark companion is not excluded but not shown either.",
            "- The battery builds on the GAMS triage by Shahaf et al. and was checked against tjayasinghe's audits "
            "on Skydex. The frozen version missed that check (11 of 14 verdicts); the amended one matches 13 of 14, "
            "with changes motivated by those same audits."]
    if sid in C4DIS:
        body.append(C4DIS[sid])
    if sid in EXTRA:
        body.append(EXTRA[sid])
    os.makedirs(f"{DR}/{fid}", exist_ok=True)
    with open(f"{DR}/{fid}/{slug}.md", "w") as fh:
        fh.write("---\n" + yaml.safe_dump(meta, sort_keys=False, allow_unicode=True, width=10000) + "---\n\n" + "\n".join(body) + "\n")
    n += 1
print(n, "drafts in", DR)
