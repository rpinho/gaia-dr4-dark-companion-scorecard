"""Deposit the release zip on Zenodo and publish it (token read from ~/.config/zenodo/token, never printed)."""
import json, os, sys, requests
from pathlib import Path
ZIP = Path(sys.argv[1]); OUTJ = Path(sys.argv[2])
S = requests.Session(); S.headers["Authorization"] = "Bearer " + (Path.home() / ".config/zenodo/token").read_text().strip()
B = "https://zenodo.org/api"
desc = """<p>A scorecard for the 84 Gaia DR4 dark-companion claims (white dwarf, neutron star, black hole) posted on the
Skydex ledger (skydex.org) in the first week after Gaia DR4 (snapshot 2026-12-11). Each claim went through one test battery built on
the GAMS triage of Shahaf et al. (arXiv:2612.15890): triage class, a correlated-noise refit of the DR4 epoch astrometry,
companion light (colour excess and RV amplitude vs dark prediction), Hipparcos-Gaia proper-motion anomaly, companion mass
vs WD/NS/BH limits, and duplicity flags. Every finder is credited by name with links.</p>
<p>Result: amended battery (R3), 35 of 84 claims survive (34 sources), 18 with the claimed type secure (bootstrap-noise range
34-36 and 17-19). The pre-registered battery (R1) gives 44 survivors but failed its own control (agreement with Tharindu
Jayasinghe's published Skydex audits, 11 of 14 vs a bar of 13); R3 agrees on 13 of 14, with post-hoc amendments disclosed with
commit times in AMENDMENTS.md. Controls: Gaia BH1-3 survive as black holes; 19 of 21 El-Badry+24 neutron-star candidates
survive; two luminous impostors are rejected; a long-period injection test is included. "Survives" is not a confirmation.</p>
<p>Credit: the Skydex finders; Tharindu Jayasinghe (reference audits); Shahaf, Hallakoun, Binnenfeld, Muller-Horn, Rix, Mazeh,
Yamaguchi and El-Badry (GAMS triage); El-Badry (Gaia BH27); Gaia DPAC (DR4, Gaia-BHOI-059).</p>
<p>How this was made: Ricardo Pinho directed the work; AI agents (Claude) wrote the code and ran the analysis; a separate blind AI
referee re-derived the numbers in three rounds (final: accept with edits, applied). Not peer-reviewed.
Code and data: https://github.com/rpinho/gaia-dr4-dark-companion-scorecard</p>"""
meta = dict(title="Gaia DR4 dark-companion claims on Skydex: a scorecard (2026)", upload_type="publication",
            publication_type="report", description=desc, access_right="open", license="cc-by-4.0",
            creators=[dict(name="Pinho, Ricardo", orcid="0009-0006-2744-2599")],
            keywords=["Gaia DR4", "dark companions", "black holes", "neutron stars", "white dwarfs", "astrometric binaries",
                      "Skydex", "audit", "reproducibility"],
            related_identifiers=[dict(identifier="https://github.com/rpinho/gaia-dr4-dark-companion-scorecard",
                                      relation="isSupplementedBy", resource_type="software"),
                                 dict(identifier="arXiv:2612.15890", relation="references", scheme="arxiv"),
                                 dict(identifier="arXiv:2612.05617", relation="references", scheme="arxiv")],
            version="1.0", language="eng")
r = S.post(f"{B}/deposit/depositions", json={}); r.raise_for_status(); d = r.json()
with open(ZIP, "rb") as fh:
    u = S.put(f"{d['links']['bucket']}/{ZIP.name}", data=fh); u.raise_for_status()
m = S.put(f"{B}/deposit/depositions/{d['id']}", json={"metadata": meta})
if not m.ok: print(m.status_code, m.text[:800]); sys.exit(1)
p = S.post(f"{B}/deposit/depositions/{d['id']}/actions/publish")
if not p.ok: print(p.status_code, p.text[:800]); sys.exit(1)
pj = p.json(); res = dict(id=pj["id"], doi=pj.get("doi"), conceptdoi=pj.get("conceptdoi"), url=pj["links"].get("record_html") or pj["links"].get("html"))
OUTJ.write_text(json.dumps(res, indent=2)); print(json.dumps(res))
