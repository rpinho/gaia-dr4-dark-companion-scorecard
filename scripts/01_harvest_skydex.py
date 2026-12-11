"""Harvest every Skydex finding + follow-up into a flat table; flag dark-companion candidates.
Output: claims/skydex_findings_all.csv, claims/skydex_followups_all.csv, claims/dc_candidates_raw.csv
"""
import re, glob, os, json, subprocess
import yaml, pandas as pd

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = f"{W}/data/skydex_main"

def fm(path):
    t = open(path).read()
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", t, re.S)
    if not m:
        return {}, t
    try:
        d = yaml.safe_load(m.group(1)) or {}
    except Exception as e:
        d = {"_yaml_error": str(e)}
    return d, m.group(2)

def first_commit(path):
    out = subprocess.run(["git", "-C", R, "log", "--diff-filter=A", "--format=%aI|%an|%s", "--", path],
                         capture_output=True, text=True).stdout.strip().splitlines()
    return out[-1] if out else ""

ID_RE = re.compile(r"(?<!\d)(\d{15,19})(?!\d)")
DC_RE = re.compile(r"black hole|neutron star|dark compan|dark remnant|dark compact|compact companion|compact remnant|"
                   r"compact-object|mass[- ]gap|dormant|white[- ]dwarf compan|dark white dwarf|dark wd|ultra-?massive wd|"
                   r"dark-companion|dark ~|unseen compan", re.I)

rows = []
for p in sorted(glob.glob(f"{R}/findings/*.md")):
    if p.endswith("_template.md"):
        continue
    d, body = fm(p)
    rel = os.path.relpath(p, R)
    text = " ".join(str(d.get(k, "")) for k in ("name", "short_description", "subtitle", "claim", "kind"))
    ids = sorted(set(ID_RE.findall(" ".join(map(str, d.get("identifiers") or []))
                                   if isinstance(d.get("identifiers"), list) else str(d.get("identifiers")))))
    body_ids = sorted(set(ID_RE.findall(body)))
    rows.append(dict(id=d.get("id"), file=rel, name=d.get("name"), kind=d.get("kind"), status=d.get("status"),
                     claim_type=d.get("claim_type"), discoverer=d.get("discoverer"),
                     discovered_date=str(d.get("discovered_date")), withdrawn=d.get("withdrawn", False),
                     batch_count=d.get("batch_count"), short_description=d.get("short_description"),
                     claim=d.get("claim"), ra=(d.get("coords") or {}).get("ra_deg"),
                     dec=(d.get("coords") or {}).get("dec_deg"), ident_ids=";".join(ids),
                     body_ids=";".join(body_ids[:200]), n_body_ids=len(body_ids),
                     dc_hit=bool(DC_RE.search(text)), added=first_commit(rel)))
df = pd.DataFrame(rows)
os.makedirs(f"{W}/claims", exist_ok=True)
df.to_csv(f"{W}/claims/skydex_findings_all.csv", index=False)

fu = []
for p in sorted(glob.glob(f"{R}/findings/followups/*/*.md")):
    d, body = fm(p)
    rel = os.path.relpath(p, R)
    fu.append(dict(parent_dir=os.path.basename(os.path.dirname(p)), file=rel,
                   **{k: (str(v)[:600] if not isinstance(v, (int, float, bool)) else v) for k, v in d.items()},
                   added=first_commit(rel)))
pd.DataFrame(fu).to_csv(f"{W}/claims/skydex_followups_all.csv", index=False)

dc = df[df.dc_hit].copy()
dc.to_csv(f"{W}/claims/dc_candidates_raw.csv", index=False)
print(len(df), "findings;", len(fu), "followups;", len(dc), "dark-companion text hits")
for _, r in dc.iterrows():
    print(f"{r.id[:48]:48s} | {str(r.discoverer)[:34]:34s} | {r.discovered_date} | ids={r.ident_ids[:40]} | nb={r.n_body_ids} | {str(r.short_description)[:90]}")
