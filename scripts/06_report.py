"""Build REPORT.md from the R1 (pre-registered battery) and R3 (amended battery) scorecards, controls and the
long-period injection-recovery test."""
import os, sys, re, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import battery as B
W = B.W; OUT = f"{W}/out"
rd = lambda f: pd.read_csv(f"{OUT}/{f}", dtype={"source_id": str})
r1, r3 = rd("scorecard.csv"), rd("scorecard_A5.csv")
p1, p3 = rd("per_source.csv"), rd("per_source_A5.csv")
c1, c3 = rd("controls.csv"), rd("controls_A5.csv")
k1, k3 = rd("controls_c4_tjayasinghe.csv"), rd("controls_c4_tjayasinghe_A5.csv")
inj = pd.read_csv(f"{OUT}/injection.csv", dtype={"host": str}) if os.path.exists(f"{OUT}/injection.csv") else None
cl = pd.read_csv(f"{W}/claims/claims_frozen.csv", dtype={"source_id": str})
NAMES = {"192035070208792832": "HD 39660", "908925688127793792": "HD 67065", "5964984862850305920": "HR 6266",
         "180549365585406848": "HD 241325", "6706374111666408960": "HD 165353", "3040827881977465344": "2MASS J0744-0939"}
EXTRA_CREDIT = {"4557629495620225792": "Gaia BH27 is El-Badry (2026, arXiv:2612.05617); this row is an independent check of it.",
                "2232326539342829056": "Gaia-BHOI-059 is a Gaia DPAC candidate; this row is an independent check of it. Its RV light "
                                       "test uses Varun Mathur's line-by-line HERMES amplitude (K = 28.5 ± 2.1 km/s, Zenodo "
                                       "10.5281/zenodo.25082950; A7): ratio 0.93 ± 0.07, consistent with dark."}

def finder_md(c):
    d = c.discoverer if isinstance(c.discoverer, str) else c.finder
    m = re.search(r"@([A-Za-z0-9-]+)", d); h = m.group(1) if m else c.finder
    name = d.split("(")[0].strip().strip('"') or h
    if "DeepTrain" in d: name = "Abhi Panigrahi (DeepTrain sprint)"
    return f"{name} ([@{h}](https://github.com/{h}))"

def fnum(x, f="{:.2f}"):
    return "" if pd.isna(x) else f.format(float(x))

def counts(sc):
    u = sc.drop_duplicates("source_id")
    return dict(claims=len(sc), sources=sc.source_id.nunique(), tested=int((sc.verdict != "NOT TESTED").sum()),
                surv=int((sc.verdict == "SURVIVES").sum()), surv_src=int((u.verdict == "SURVIVES").sum()),
                secure=int((sc.type_check == "secure").sum()), vc=sc.verdict.value_counts().to_dict())

def ctl(ct, k4):
    a = ct[ct.role == "C1"]; b = ct[ct.role == "C2"]; c = ct[ct.role == "C3"]; bo = b[b.verdict != "NOT TESTED"]
    return [f"{((a.verdict=='SURVIVES')&(a.type=='secure')).sum()}/{len(a)}",
            f"{(bo.verdict=='SURVIVES').sum()}/{len(bo)} (NS mass secure: {(bo.type=='secure').sum()})",
            f"{(c.verdict!='SURVIVES').sum()}/{len(c)}",
            f"{int(k4.agree.sum())}/{len(k4)} (same broad category: {int(k4.reason_agree.sum())}/{len(k4)})"]

R1, R3 = counts(r1), counts(r3)
nscope = int((cl.scope == "battery").sum())
# R3 seed/threshold sensitivity: sources whose bootstrap fraction is within 2 standard errors of the 0.90 bar
ps3 = p3.set_index("source_id")
def border(sid):
    if sid not in ps3.index: return False
    r = ps3.loc[sid]
    return pd.notna(r.get("boot_se")) and abs(float(r.boot_stable) - 0.90) < 2 * max(float(r.boot_se), 0.0095)
bsid = [s for s in r3.source_id.unique() if border(s)]
b_in = [s for s in bsid if (r3[r3.source_id == s].verdict == "SURVIVES").any()]
def would_survive(sid):  # bootstrap is its only failure and every other test passes
    r = ps3.loc[sid]; why = str(r3[r3.source_id == sid].reason.iloc[0])
    only_boot = why.startswith(("orbit not robust: bootstrap", "period not pinned down by DR4 (bootstrap"))
    dark = r.get("t1_class") == "III" or str(r.get("t3b_dark")).lower() == "true"
    clean = r.get("t3a") != "RED EXCESS" and r.get("t3b") != "LUMINOUS" and not (isinstance(r.get("t6_flags"), str) and r["t6_flags"]) \
        and r.get("t4") != "INCONSISTENT" and abs(float(r.P) / 365.25 - 1) >= 0.10
    return only_boot and dark and clean
b_out = [s for s in bsid if not (r3[r3.source_id == s].verdict == "SURVIVES").any() and would_survive(s)]
b_none = [s for s in bsid if s not in b_in and s not in b_out]
sec = lambda ids: int(((r3.source_id.isin(ids)) & (r3.type_check == "secure")).sum())
sec_hi = R3["secure"] + sum(1 for s in b_out for c in r3[r3.source_id == s].itertuples()
                            if B.type_check(c.claimed_type, ps3.loc[s].m2_p05, ps3.loc[s].m2_p50)[0] == "secure")
sec_lo = R3["secure"] - sec(b_in)
lo = R3["surv"] - int(r3.source_id.isin(b_in).sum()); hi = R3["surv"] + int(r3.source_id.isin(b_out).sum())
nref1 = int(p1.p_noise.notna().sum()); nref3 = int(p3.p_noise.notna().sum())

L = []
A = L.append
A("# Community Gaia DR4 dark-companion claims: a scorecard\n")
A("Status: candidate audit, not refereed by a journal. Built 2026-12-11 from public Gaia DR4 data (released 2026-12-03) "
  "and the public Skydex ledger.\n")
A("## Version\n")
A("v1.0.1 (2026-12-11) corrects one row. Gaia-BHOI-059 (claim 18) moves from UNDECIDED to **SURVIVES** (BH secure), "
  "after its finder, Varun Mathur, pointed to his published HERMES line-by-line RV amplitude (Zenodo "
  "10.5281/zenodo.25082950). In v1.0 the light test had no RV input for this star, because DR4 has none. Amendment A7 "
  "lets a published RV amplitude from public spectra stand in. The R3 totals move from 35 to 36 claims surviving, and "
  "from 18 to 19 with the type secure. R1 is unchanged.\n")
A("## Headline\n")
A(f"- **{R1['claims']} claims in** ({R1['sources']} distinct Gaia sources). {nscope} are binary dark-companion claims inside "
  f"the battery's scope; the other {R1['claims'] - nscope} are microlensing events. {R1['tested']} of the {nscope} have a DR4 orbit to test.")
A(f"- **The pre-registered battery (R1) failed its own control C4.** It agreed with tjayasinghe's 14 published audits on "
  f"{int(k1.agree.sum())} of 14, below the pre-registered bar of 13. As frozen, it lets {R1['surv']} claims survive "
  f"({R1['surv_src']} sources; {R1['secure']} with the claimed type secure by mass). That list is **not** a validated result: "
  "it comes from a battery that missed its control.")
A(f"- **The amended battery (R3), post-hoc: {R3['surv']} claims survive** ({R3['surv_src']} sources); {R3['secure']} with the "
  f"claimed type secure. R3 agrees with tjayasinghe on {int(k3.agree.sum())} of 14 verdicts ({int(k3.reason_agree.sum())} of 14 "
  "in the same broad category). The amendments were motivated by the C4 objects themselves, so that agreement is not independent "
  "validation; amendment A6 alone raised the category agreement from 6/14 to 7/14. The independent checks are C1–C3, "
  "which are unchanged, and the long-period injection test below.")
A(f"- R3's survivor count depends on bootstrap noise at the 0.90 bar: counting every source within 2 standard errors "
  f"of the bar as able to flip, the range is {lo}–{hi} claims ({sec_lo}–{sec_hi} with the type secure; see Limitations).")
A("- \"Survives\" means a claim passed every test here. It is not a confirmation: none of these tests replaces "
  "spectroscopy.\n")
A("## Credit\n")
A("- **The finders.** Every claim was found and posted on [Skydex](https://skydex.org) "
  "([github.com/macrogrants/skydex](https://github.com/macrogrants/skydex)) within days of the release. Each row below "
  "names the finder and links the finding and its pull request. A claim that does not survive here was still a "
  "reasonable thing to post. These tests use data products and controls that were hard to put together in the first week.")
A("- **Tharindu Jayasinghe ([@tjayasinghe](https://github.com/tjayasinghe))** posted the first detailed per-object audits "
  "of these claims on Skydex. They are the reference standard here (control C4). Where this battery and those audits "
  "still differ, the audits are the more detailed analysis.")
A("- **Shahaf, Hallakoun, Binnenfeld, Müller-Horn, Rix, Mazeh, Yamaguchi & El-Badry (arXiv:2612.15890)** built the GAMS "
  "triage of the DR4 astrometric orbits, with its classes and colour-excess test ([tap.gams-triage.org](https://tap.gams-triage.org)). "
  "Tests T1, T3a and T5 use it directly.")
A("- **Varun Mathur ([@twobitapps](https://github.com/twobitapps))** for the HERMES line-by-line RV analysis of "
  "Gaia-BHOI-059 (Zenodo 10.5281/zenodo.25082950), which supplies that row's light test (A7).")
A("- **Gaia BH27** is El-Badry (2026, arXiv:2612.05617). **Gaia-BHOI-059** is a Gaia DPAC candidate. The Skydex rows "
  "for them (claims 17 and 18) are independent checks of those objects.")
A("- **Gaia DPAC** for DR4, its epoch astrometry and RVS epochs, and the ESA archive. El-Badry et al. (2024) for the "
  "astrometric neutron-star sample used as control C2. El-Badry et al. (2023) for Gaia BH1 and BH2, and Gaia "
  "Collaboration (Panuzzo et al. 2024) for Gaia BH3.\n")
A("## Method in brief\n")
A("The test battery was written and hashed before any run (`CRITERIA_FROZEN.md`, `FREEZE.txt`, commit 0b7a73f at "
  "2026-12-11T19:35:08Z). The freeze covers the criteria text and the claim list, not the code. Every later change is in "
  "`AMENDMENTS.md` with its commit time and reason. Per source:\n")
A("- **T1 triage.** GAMS class. Class I: a single luminous companion is allowed. Class II: a close pair of stars is "
  "allowed. Class III: neither is, so the companion is dark.")
A("- **T2 orbit refit.** DR4 epoch astrometry, refit with correlated noise (per-visit jitter and covariance fitted by "
  "maximum likelihood). It checks the noise false-alarm probability, period uniqueness and visit-block bootstrap stability.")
A("- **T3 light.** (a) GAMS red colour excess at 2σ. (b) The ratio of the RV amplitude to the amplitude a dark companion "
  "predicts, from DR4 SB1 orbits or RVS epochs: above 1 at 3σ, the companion shines.")
A("- **T4 Hipparcos–Gaia proper-motion anomaly.** The orbit's prediction against the observed anomaly. It can only flag "
  "(A2).")
A("- **T5 mass.** Companion mass from the mass function and the primary mass, against the white-dwarf, neutron-star "
  "and black-hole limits.")
A("- **T6 flags.** IPD multi-peak and harmonic flags, blending, a bright neighbour within 2\". (A4) A period within 10% "
  "of one year. (A5) An RV amplitude significantly below the dark prediction.\n")
A("Verdicts:\n")
A("- **SURVIVES**: the claim passed every test.")
A("- **UNDECIDED**: a dark companion is not excluded, but not shown.")
A("- **NOT SUPPORTED**: GAMS class I and no RV light limit, so an ordinary star fits.")
A("- **DOES NOT PASS**: the orbit is not robust, or the companion is luminous.")
A("- **NOT TESTED**: outside the scope, or no DR4 orbit.\n")
A("R3 = the frozen rules plus amendments A4 (a global-best bootstrap and a one-year flag), A4.1 and A5 (a uniqueness "
  "test on an (e, T_p)-optimised profile that counts only a separate second peak, 1000 bootstrap resamples, and an "
  "RV-consistency flag) and A6. Under A6, a bootstrap-only T2 failure at P > 1500 d reads UNDECIDED (period not pinned "
  "down by DR4), not DOES NOT PASS, because the injection test below shows that real long-period orbits fail that "
  "bootstrap too. R2, an earlier amended run, is superseded and archived.\n")
A("## Controls\n")
A("| Control | Requirement | R1 (pre-registered) | R3 (amended) |\n|---|---|---|---|")
reqs = ["C1: Gaia BH1, BH2, BH3", "C2: El-Badry+24 astrometric NS candidates", "C3: luminous impostors (2M0508-21, α Cir)",
        "C4: tjayasinghe's 14 Skydex audits"]
bars = ["all survive, BH secure", "≥ 80% survive", "none survives", "≥ 90% agree (≥ 13/14)"]
for a_, b_, x, y in zip(reqs, bars, ctl(c1, k1), ctl(c3, k3)):
    A(f"| {a_} | {b_} | {x} | {y} |")
A("\nC4 item by item.\n")
A("- \"Frozen text\" is the CRITERIA_FROZEN.md C4 entry for the row that carries this source ID, verbatim.")
A("- Two frozen rows carry swapped star names (erratum A3). After the correction the findings follow the star names, so "
  "for 192035070208792832 and 908925688127793792 the audit's conclusion differs from the frozen row.")
A("- \"Audit wording\" is fuller wording from tjayasinghe's Skydex follow-ups. It is not part of the frozen text.")
A("- \"Same category\" compares broad categories (orbit, light, undecided, survives), using the audit's conclusion for "
  "that star. HR 6266 counts as a disagreement: the audit confirms the orbit, while R3 says DR4 does not pin down the "
  "period.\n")
A("| Source | Frozen text | Audit wording (not frozen) | R1 | R3 | R3 reason | Same category (R3) |\n|---|---|---|---|---|---|---|")
for a_, b_ in zip(k1.itertuples(), k3.itertuples()):
    nm = NAMES.get(a_.source_id, "")
    aw = b_.tj_audit if isinstance(b_.tj_audit, str) else ""
    A(f"| {a_.source_id}{' (' + nm + ')' if nm else ''} | {b_.tj_frozen} | {aw} | {a_.got}{'' if a_.agree else ' ✗'} | "
      f"{b_.got}{'' if b_.agree else ' ✗'} | {str(b_.reason).replace('|', '/')} | {'yes' if b_.reason_agree else 'no'} |")
A("")
if inj is not None:
    A("### Long-period injection–recovery (independent of C4)\n")
    A("Synthetic orbits (e = 0.3, random orientation) were injected into the real epoch astrometry of 8 short-period "
      "hosts, after removing each host's own orbit. Periods were 1700–3500 d and the strength was Δχ² = 500 or 3000. A "
      "real orbit should pass T2, so failures here are false negatives. The amended bootstrap (A4(ii)) fails most real "
      "long-period orbits. That is why A6 does not count a long-period bootstrap failure against a claim. The frozen "
      "hill-climb bootstrap passes most of them, but it is lenient by construction. Neither version validates a period "
      "longer than about 1700 d from DR4 alone. The test does not cover periods below 1700 d.\n")
    g = inj.groupby(["rule", "P_inj", "dchi2_inj"]).t2.apply(lambda x: f"{(x == 'PASS').sum()}/{len(x)}").unstack(level=[1, 2])
    cols = list(g.columns)
    A("| Rule | " + " | ".join(f"P={int(p)} d, Δχ²={int(d)}" for p, d in cols) + " | All |")
    A("|---|" + "---|" * (len(cols) + 1))
    for rule, row in g.iterrows():
        tot = inj[inj.rule == rule]
        A(f"| {rule} | " + " | ".join(row[c] for c in cols) + f" | {(tot.t2 == 'PASS').sum()}/{len(tot)} |")
    A("")
A("## Scorecard\n")
A("M2 is the companion mass, given as 5th / 50th / 95th percentiles in Msun from T5. \"Type\" is the mass check against "
  "the claimed type, for survivors only: \"secure\" tests the lower mass edge only (see Limitations). Rows are in claim order.\n")
A("| # | Finding | Finder | PR | Gaia DR4 source | Claimed | P (d) | R1 | R3 | Why (R3) | M2 p5/p50/p95 | Type (R3) |")
A("|---|---|---|---|---|---|---|---|---|---|---|---|")
for c in cl.sort_values("claim_no").itertuples():
    a_ = r1[r1.claim_no == c.claim_no].iloc[0]; b_ = r3[r3.claim_no == c.claim_no].iloc[0]
    claimed = f"{c.claimed_type} {c.claimed_m2_text if isinstance(c.claimed_m2_text, str) else ''}".strip()
    m = "" if pd.isna(b_.m2_p50) else f"{fnum(b_.m2_p05)} / {fnum(b_.m2_p50)} / {fnum(b_.m2_p95)}"
    why = str(b_.reason).replace("|", "/") + (". " + EXTRA_CREDIT[c.source_id] if c.source_id in EXTRA_CREDIT else "")
    A(f"| {c.claim_no} | [{c.finding_id}]({c.skydex_url}) | {finder_md(c)} | [#{c.pr}]({c.pr_url}) | {c.source_id} | "
      f"{claimed} | {fnum(b_.P, '{:.0f}')} | {a_.verdict} | **{b_.verdict}** | {why} | {m} | "
      f"{b_.type_check if isinstance(b_.type_check, str) else ''} |")
A("")
A("## Survivors in R3\n")
sv = r3[r3.verdict == "SURVIVES"].drop_duplicates("source_id")
A("| Source | Finding | Claimed | M2 p5 / p50 / p95 (Msun) | Type | Bootstrap (± s.e.) |\n|---|---|---|---|---|---|")
for b_ in sv.itertuples():
    r = ps3.loc[b_.source_id] if b_.source_id in ps3.index else {}
    bs = "" if pd.isna(r.get("boot_stable")) else f"{float(r['boot_stable']):.3f} ± {float(r['boot_se']):.3f}"
    A(f"| {b_.source_id} | [{b_.finding_id}]({b_.skydex_url}) | {b_.claimed_type} | {fnum(b_.m2_p05)} / {fnum(b_.m2_p50)} / "
      f"{fnum(b_.m2_p95)} | {b_.type_check} | {bs} |")
A("")
# type edges
edge = {"WD": 1.38, "UMWD": 1.38, "WD/NS": 2.3, "NS": 2.3}
over = [f"claim {int(b_.claim_no)} ({b_.claimed_type}, p95 = {float(b_.m2_p95):.2f})" for b_ in r3.itertuples()
        if b_.verdict == "SURVIVES" and b_.type_check == "secure" and b_.claimed_type in edge and float(b_.m2_p95) > edge[b_.claimed_type]]
lowrho = [f"{s} (ρ = {float(r.rho):.2f} ± {float(r.rho_err):.2f})" for s, r in ps3.iterrows()
          if pd.notna(r.get("rho")) and pd.notna(r.get("rho_err")) and float(r.rho_err) > 0 and (1 - float(r.rho)) / float(r.rho_err) > 3]
A("## Limitations\n")
A(f"- **T2(a), the noise false-alarm test, has no power by construction.** Its null flips the signs of visit blocks "
  f"of the 5-parameter residuals, and those residuals still contain the orbit. The trial maximum therefore scales with "
  f"the signal, and every refit gets the minimum p-value ({nref1} refits in R1, {nref3} in R3). It is kept as frozen. "
  "Orbit robustness rests on uniqueness and the bootstrap.")
A("- **The amendments are post-hoc.**")
A("  - A4 was written after R0 failed C4; R1 reproduces R0's verdicts. A4.1 followed the first A4 run.")
A("  - A5 was written after the first blind referee report.")
A("  - A6 was written after the R3 per-source values, including the C4 objects', had been seen. It moved five C4 objects "
  "to the \"period not pinned down\" reason, which raised the category-level C4 agreement from 6/14 to 7/14 (verdict "
  "agreement stays 13/14). Its 1500-d threshold is the "
  "frozen bootstrap-window break, but the injection test starts at 1700 d. The only A6 cases between 1500 and 1700 d are "
  "two C4 objects (4041396206419566464 and HR 6266).")
A("  - Every run is kept: R0 (bug), R1 before the A1 fix, R2a, R2 and R3.")
A("  - R1 is the pre-registered result.")
A(f"- **Bootstrap noise.** With 1000 resamples the standard error at the 0.90 bar is about 0.01. {len(bsid)} sources lie "
  f"within 2 standard errors of it: {', '.join(bsid) if bsid else 'none'}. Of these, {', '.join(b_in) or 'none'} would "
  f"lose a survivor and {', '.join(b_out) or 'none'} would gain one, which gives the {lo}–{hi} range above. "
  f"{', '.join(b_none) or 'None'} cannot change the survivor count: a flip only moves it between UNDECIDED and DOES NOT PASS.")
A("- **Long periods.** For P ≳ 1700 d, near or past the DR4 time span, DR4 does not pin down the period well. In R3 "
  "these claims are UNDECIDED (A6), not refuted. A long-period R3 survivor passed the strict bootstrap, which most "
  "injected long-period orbits fail, so those are the better-determined long-period cases. The R1 long-period "
  "survivors rest on the lenient frozen check.")
A("  - The injection test is limited: 8 hosts with P < 400 d, e = 0.3, and Δχ² of 500 or 3000. Several A6 cases have "
  "a much stronger signal: claim 65 at Δχ² ≈ 4.6×10⁴, 5373830443304690176 at 1.25×10⁴, and HR 6266 at 9×10³. For "
  "them, reading the failure as 'not evidence against' is an extrapolation, and their rows say so.")
A("  - The injection test measures only false negatives. Nothing in the battery measures the false-alarm rate for a "
  "spurious long-period orbit, because T2(a) has no power.")
A("  - For P > 1500 d, A5(i) widened the uniqueness window from ±10% to ±20%. The R2 competing peaks of claims 77 "
  "(1947 d, +13%) and 78 (1992 d, +16%) now fall inside it. Claim 77 is an R3 survivor, and at the other period its Γ "
  "would move by about 8%.")
A("  - The A4(ii) bootstrap still scores each trial period on the coarse (e, phase) grid plus the catalogue (e, T_p), not "
  "on the refined profile that A5(i) uses for uniqueness. The round-2 referee re-ran the long-period survivors' bootstrap "
  "on the refined profile and found none that depends on this.")
A("- **The class I rule.** A GAMS class I orbit with an RV-dark ratio stays UNDECIDED under the frozen rules, which call "
  "it dark from the RV light limit only for class II, untriaged and SB1-only targets. Some white-dwarf candidates sit there.")
A("- **T3b, the RV light test, is limited.**")
A("  - σ_ρ includes the errors on K, a0 and parallax, but not those on inclination, e and P.")
A("  - Available DR4 SB1 K1 values for GAMS \"Orbital\" sources were not used as a cross-check.")
A("  - In R1 the test is one-sided. R3 flags ρ < 1 at 3σ, which marks the astrometric and RV orbits as inconsistent: "
  f"{', '.join(lowrho) if lowrho else 'no source'}.")
A("- **T6 tested little.**")
A("  - The DR4 `ipd_frac_multi_peak` and `blended` columns are 0 for all 105 targets in the local query. Four of "
  "them were re-checked against the archive (`data/t6_flag_check.csv`).")
A("  - `ipd_gof_harmonic_amplitude` is null for most targets.")
A("  - No target has a neighbour within 2\" with ΔG < 3.")
A("  - For the survivors, T6 is effectively only the one-year flag (A4) and the RV-consistency flag (A5).")
A("- **The type checks test one edge.** \"Secure\" checks the lower mass edge only (and p50 for WD). Some \"secure\" "
  f"survivors have a 95th percentile past the upper edge of their type: {'; '.join(over) if over else 'none'}. The "
  "frozen T5 fallback to the finder's M1, where neither GAMS nor FLAME gives one, was not implemented. Those targets "
  "have no M2.")
A("- **The controls are weak where the decisions are made.**")
A("  - C3's impostors have M2 ≈ 0.01 Msun. 2M0508-21 is rejected by triage (class I). α Cir is not triaged and fails "
  "T2 uniqueness in R3. Neither exercises T3 at 1–3 Msun.")
A("  - No control has a luminous 1.3–3 Msun companion.")
A("  - C4 agreement is mostly at the level of verdicts. The reason-level agreement is lower; see the C4 table.")
A("- **T4 is rebuilt, not the HGCA.** CDS/VizieR was down on 12-11, so the proper-motion anomaly was rebuilt from "
  "Hipparcos (new reduction) and DR3 in the ESA archive, with a 0.20 mas/yr floor. Only 8 of 21 bright targets were "
  "matched, after 3 archive queries failed. The orbit prediction uses the mean offset over the Hipparcos window, not "
  "the offset at 1991.25. T4 can only flag.")
A("- **Two disclosed deviations.** A verdict rule \"no epoch astrometry → UNDECIDED\" was added to the code. It never "
  "triggers. T3c (G−Ks excess) was not computed; it was informational in the frozen criteria.")
A("- **Errata.** These are in AMENDMENTS.md (A3 and its completion):")
A("  - R0 mixed SB1 and astrometric orbits for four targets;")
A("  - two star names were swapped in the frozen claim list (HD 39660 and HD 67065);")
A("  - the R1 orbit picker ignored supplementary astrometric orbits for three targets;")
A("  - one neighbour query had failed, and was retried with no neighbour found.\n")
A("## Files\n")
A("- `CRITERIA_FROZEN.md`, `FREEZE.txt` and `AMENDMENTS.md`: what was tested, and when it was decided.")
A("- `claims/claims_frozen.csv`: the claim list (Skydex HEAD 60551295 at the freeze).")
A("- Results:")
A("  - `out/scorecard.csv` is R1 and `out/scorecard_A5.csv` is R3;")
A("  - `out/per_source*.csv`, `out/controls*.csv` and `out/injection.csv`;")
A("  - archived runs are in `out/R0_buggy/`, `out/R1_before_A1fix/`, `out/R2a_A4_before_A4.1/` and `out/R2_superseded/`.")
A("- `scripts/`: harvest, fetch, battery, verdicts, injection and this report. All inputs are public archive queries.")
open(f"{W}/REPORT.md", "w").write("\n".join(L) + "\n")
print("REPORT.md written;", R1, R3, "borderline", bsid, lo, hi)
