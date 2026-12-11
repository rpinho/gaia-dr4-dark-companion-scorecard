"""Apply the frozen verdict rules to out/per_source.csv; write scorecard + control report."""
import os, sys, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import battery as B
W = B.W; OUT = f"{W}/out"
inp = sys.argv[1] if len(sys.argv) > 1 else "per_source.csv"
A5 = "A5" in inp
AMEND = ("A4" in inp) or A5
SUF = "_A5" if A5 else "_A4" if AMEND else ""
ps = pd.read_csv(f"{OUT}/{inp}", dtype={"source_id": str})
claims = pd.read_csv(f"{W}/claims/claims_frozen.csv", dtype={"source_id": str})
tg = pd.read_csv(f"{B.D}/targets.csv", dtype=str)

def verdict(r, scope="battery"):
    if scope != "battery":
        return "NOT TESTED", "out of scope (microlensing)"
    if r is None or r.get("orbit_src") in (None, "none") or pd.isna(r.get("orbit_src")):
        return "NOT TESTED", "no DR4 orbit in any NSS table"
    sb1 = r["orbit_src"] == "SB1-only"
    lum = []
    if r.get("t3a") == "RED EXCESS": lum.append(f"red colour excess {r['ce']:.3f} ≥ 2σ ({2*r['ce_sig']:.3f})")
    if r.get("t3b") == "LUMINOUS": lum.append(f"photocentre/RV ratio {r['rho']:.2f}±{r['rho_err']:.2f}")
    a6 = A5 and r.get("t2") == "FAIL" and float(r.get("P") or 0) > 1500 and "not unique" not in str(r.get("t2_reason")) \
        and "noise" not in str(r.get("t2_reason"))
    if a6 and not lum:
        # A6: in the injection test (Delta-chi2 500-3000) the A4(ii) bootstrap fails most real orbits at P >= 1700 d
        ext = []
        if float(r.get("P") or 0) < 1700: ext.append("P below the injected range (1700 d)")
        if float(r.get("D_obs") or 0) > 3000: ext.append("delta-chi2 above the injected range")
        return "UNDECIDED", ("period not pinned down by DR4 (" + str(r.get("t2_reason")) + "); 57 of 64 real orbits injected "
                             "at P = 1700-3500 d with delta-chi2 = 500-3000 fail this bootstrap too, so it is not taken as "
                             f"evidence against the companion (delta-chi2 here {float(r.get('D_obs') or 0):.0f}"
                             + ("; " + " and ".join(ext) + ", so this is an extrapolation)" if ext else ")"))
    if r.get("t2") == "FAIL" and not a6:
        return "DOES NOT PASS", "orbit not robust: " + str(r.get("t2_reason"))
    if lum:
        return "DOES NOT PASS", "luminous companion: " + "; ".join(lum)
    cls = r.get("t1_class")
    t3b_dark = str(r.get("t3b_dark")).lower() == "true"
    if cls == "III" or (cls in ("II", "not triaged", "SB1-only") and t3b_dark):
        dark = True
    elif cls == "I" and not t3b_dark:
        return "NOT SUPPORTED", "class I: orbit allows a single luminous star"
    else:
        why = {"I": "class I: a single luminous star is not excluded by the orbit; the RV ratio is consistent with dark, "
                    "but the frozen rules cannot promote class I on that",
               "II": "class II: a close pair of normal stars is not excluded",
               "not triaged": "not triaged by GAMS and no RV light limit excluding a star or pair",
               "SB1-only": "SB1 orbit only: darkness cannot be shown from the orbit"}.get(cls, str(cls))
        if cls in ("II", "not triaged", "SB1-only") and pd.notna(r.get("beta_max")):
            why += f" (RV light limit β<{r['beta_max']:.3f} vs star {r['beta_single']:.3f} / pair {r['beta_pair']:.3f})"
        return "UNDECIDED", why
    if r.get("t2") == "N/A" and not sb1:
        return "UNDECIDED", "no epoch astrometry for the refit"
    fl = []
    if isinstance(r.get("t6_flags"), str) and r["t6_flags"]: fl.append(r["t6_flags"])
    if AMEND and r.get("P") is not None and abs(float(r["P"]) / 365.25 - 1) < 0.10:
        fl.append(f"period {float(r['P']):.0f} d within 10% of 1 yr (orbit-parallax degeneracy)")
    if A5 and pd.notna(r.get("rho")) and pd.notna(r.get("rho_err")) and float(r["rho_err"]) > 0 \
            and (1 - float(r["rho"])) / float(r["rho_err"]) > 3:
        fl.append(f"RV amplitude below the dark-companion prediction (ratio {float(r['rho']):.2f}±{float(r['rho_err']):.2f}): "
                  "astrometric and RV orbits disagree")
    if r.get("t4") == "INCONSISTENT": fl.append(f"Hipparcos-Gaia PMa inconsistent (χ²={r['pma_chi2']:.1f})")
    if fl:
        return "UNDECIDED", "flagged: " + "; ".join(fl)
    return "SURVIVES", "dark companion supported"

rows = []
P = {str(r["source_id"]): {k: (None if (isinstance(v, float) and np.isnan(v)) else v) for k, v in r.items()} for r in ps.to_dict("records")}
for c in claims.itertuples():
    r = P.get(c.source_id)
    v, why = verdict(r, c.scope)
    typ = con = ""
    if v == "SURVIVES" and r is not None and pd.notna(r.get("m2_p05")):
        typ, con = B.type_check(c.claimed_type, r["m2_p05"], r["m2_p50"])
    row = dict(claim_no=c.claim_no, finder=c.finder, finding_id=c.finding_id, skydex_url=c.skydex_url, pr_url=c.pr_url,
               source_id=c.source_id, claimed_type=c.claimed_type, claimed_m2=c.claimed_m2_text, verdict=v, reason=why,
               type_check=typ)
    if r is not None:
        for k in ("orbit_src", "stype", "P", "e", "sig", "t1_class", "p_tr", "t2", "p_noise", "boot_stable", "n_cycles",
                  "t3a", "ce", "t3b", "rho", "rho_err", "t4", "t6_flags", "M1", "m1_src", "m2_kind", "m2_p05", "m2_p50", "m2_p95"):
            row[k] = r.get(k)
    rows.append(row)
sc = pd.DataFrame(rows)
sc.to_csv(f"{OUT}/scorecard{SUF}.csv", index=False)

# controls
cr = []
for t in tg[tg.role != "claim"].itertuples():
    r = P.get(t.source_id); v, why = verdict(r)
    typ = B.type_check("BH" if t.role == "C1" else "NS", r["m2_p05"], r["m2_p50"])[0] if (r and v == "SURVIVES" and pd.notna(r.get("m2_p05"))) else ""
    cr.append(dict(role=t.role, label=t.label, source_id=t.source_id, verdict=v, reason=why, type=typ,
                   t1=r.get("t1_class") if r else None, t2=r.get("t2") if r else None, p_noise=r.get("p_noise") if r else None,
                   m2_p05=r.get("m2_p05") if r else None, m2_p50=r.get("m2_p50") if r else None))
ct = pd.DataFrame(cr); ct.to_csv(f"{OUT}/controls{SUF}.csv", index=False)

# C4: tjayasinghe agreement
C4 = {"5270815309109405696": "notS", "65932871892708480": "notS", "3401898906303342848": "notS", "4156593143486667904": "notS",
      "5373830443304690176": "notS", "356597326269550208": "notS", "5711064197286404992": "notS", "192035070208792832": "notS",
      "908925688127793792": "notS", "4041396206419566464": "notS", "3040827881977465344": "notS", "5964984862850305920": "notS",
      "180549365585406848": "notS", "6706374111666408960": "S_not_secure"}
# C4 reference findings. 'frozen' = the CRITERIA_FROZEN.md C4 text for the row that carries this source ID, verbatim
# (rows 187/188 carry swapped star names, erratum A3). 'audit' = fuller wording from tjayasinghe's Skydex follow-ups,
# NOT part of the frozen text. 'cat' = broad category of the audit's conclusion for this star; 'orbit_ok' = the audit
# confirmed the orbit, so an orbit-based reason here counts as a disagreement.
C4WHY = {
 "5270815309109405696": dict(frozen="orbit not robust", audit="", cat="orbit"),
 "65932871892708480": dict(frozen="orbit not robust", audit="", cat="orbit"),
 "3401898906303342848": dict(frozen="luminous Be companion", audit="", cat="light"),
 "4156593143486667904": dict(frozen="luminous companion", audit="", cat="light"),
 "5373830443304690176": dict(frozen="luminous", audit="", cat="light"),
 "356597326269550208": dict(frozen="undecided", audit="", cat="undecided"),
 "5711064197286404992": dict(frozen="undecided", audit="", cat="undecided"),
 "192035070208792832": dict(frozen="twin-level light (frozen row labelled HD 67065)",
     audit="HD 39660: near-1-yr period makes its light test unreliable (follow-up light-fractions-do-not-exclude-twins)", cat="undecided"),
 "908925688127793792": dict(frozen="undecided (frozen row labelled HD 39660)",
     audit="HD 67065: companion gives 1.6% of the G light, as a K-dwarf pair would (same follow-up)", cat="light"),
 "4041396206419566464": dict(frozen="orbit not unique", audit="", cat="orbit"),
 "3040827881977465344": dict(frozen="darkness undecided", audit="", cat="undecided"),
 "5964984862850305920": dict(frozen="B dwarf not excluded",
     audit="orbit and ~3 Msun companion confirmed; B8-9 V companion not excluded (follow-up luminosity-fix-reopens-b-dwarf-companion)",
     cat="undecided", orbit_ok=True),
 "180549365585406848": dict(frozen="F pair not excluded", audit="", cat="undecided"),
 "6706374111666408960": dict(frozen="dark reproduced, M2 at the WD limit", audit="", cat="survives")}
def cat_of(v, why):
    if v == "SURVIVES": return "survives"
    if v == "DOES NOT PASS": return "orbit" if why.startswith("orbit") else "light"
    return "undecided"
c4 = []
for sid, exp in C4.items():
    rr = sc[sc.source_id == sid].iloc[0]
    got = rr.verdict
    ok = (got != "SURVIVES") if exp == "notS" else (got == "SURVIVES" and rr.type_check != "secure")
    w = C4WHY[sid]; oc = cat_of(got, str(rr.reason))
    orbit_based = str(rr.reason).startswith(("orbit", "period not pinned"))
    same = (w["cat"] == oc) and not (w.get("orbit_ok") and orbit_based)
    c4.append(dict(source_id=sid, finding=rr.finding_id, expected=exp, got=got, type_check=rr.type_check, reason=rr.reason,
                   agree=ok, tj_frozen=w["frozen"], tj_audit=w["audit"], tj_cat=w["cat"], our_cat=oc, reason_agree=same))
c4 = pd.DataFrame(c4); c4.to_csv(f"{OUT}/controls_c4_tjayasinghe{SUF}.csv", index=False)

c1 = ct[ct.role == "C1"]; c2 = ct[ct.role == "C2"]; c3 = ct[ct.role == "C3"]
c2_orb = c2[c2.verdict != "NOT TESTED"]
summ = {
    "C1 (BH1-3 survive, BH secure)": f"{((c1.verdict=='SURVIVES')&(c1.type=='secure')).sum()}/{len(c1)}",
    "C2 (El-Badry NS, >=80% survive)": f"{(c2_orb.verdict=='SURVIVES').sum()}/{len(c2_orb)} with orbit (NS secure {(c2_orb.type=='secure').sum()})",
    "C3 (impostors not survive)": f"{(c3.verdict!='SURVIVES').sum()}/{len(c3)}",
    "C4 (tjayasinghe agreement)": f"{c4.agree.sum()}/{len(c4)} (same broad category: {c4.reason_agree.sum()}/{len(c4)})",
}
print("CONTROLS:"); [print(" ", k, v) for k, v in summ.items()]
print(ct.to_string()); print(c4.to_string())
bat = sc[sc.verdict != "NOT TESTED"]
u = sc.drop_duplicates("source_id")
print("\nclaims:", len(sc), "unique sources:", sc.source_id.nunique())
print(sc.verdict.value_counts().to_string())
print("survive (unique sources):", u[u.verdict == "SURVIVES"].shape[0])
print("type secure among survivors (claims):", (sc.type_check == "secure").sum())
