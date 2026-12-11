"""Fetch every input the battery needs, for claims + controls. Cached; safe to re-run.
Outputs (data/): targets.csv, gams.parquet, gaia_source.parquet, neighbours.parquet, nss_sb1.parquet,
ap.parquet, epoch_cache/astro_<id>.csv, epoch_cache/rv_<id>.csv
"""
import io, os, time, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd, requests, pyvo

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = f"{W}/data"; C = f"{D}/epoch_cache"; os.makedirs(C, exist_ok=True)
TAP = "https://gea.esac.esa.int/tap-server/tap/sync"
DL = "https://gea.esac.esa.int/data-server/data"

claims = pd.read_csv(f"{W}/claims/claims_frozen.csv", dtype={"source_id": str})
ctrl = [("C1", "Gaia BH1", "4373465352415301632"), ("C1", "Gaia BH2", "5870569352746779008"),
        ("C1", "Gaia BH3", "4318465066420528000"), ("C3", "2M0508-21", "2962794236080240128"),
        ("C3", "alpha Cir", "5849837854861497856")]
ctrl += [("C2", "El-Badry+24 NS", x.strip()) for x in open(f"{D}/elbadry2024_table0_ids.txt") if x.strip()]
t = [dict(source_id=r.source_id, role="claim", label=r.finding_id) for r in claims.itertuples() if r.scope == "battery"]
t += [dict(source_id=s, role=g, label=l) for g, l, s in ctrl]
targets = pd.DataFrame(t)
targets.to_csv(f"{D}/targets.csv", index=False)
ids = sorted(set(targets.source_id))
print(len(ids), "unique sources")
idl = ",".join(ids)

def esa(q, name):
    p = f"{D}/{name}.parquet"
    if os.path.exists(p):
        return pd.read_parquet(p)
    for a in range(4):
        try:
            r = requests.post(TAP, data={"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": q}, timeout=180)
            if r.status_code == 200:
                df = pd.read_csv(io.BytesIO(r.content), dtype=str)
                df.to_parquet(p, index=False); print(name, len(df)); return df
            print(name, r.status_code, r.text[:300])
        except Exception as e:
            print(name, "err", e)
        time.sleep(5 * (a + 1))
    raise SystemExit(f"failed {name}")

# GAMS (Shahaf+ triage)
p = f"{D}/gams.parquet"
if not os.path.exists(p):
    s = pyvo.dal.TAPService("https://tap.gams-triage.org/tap")
    g = s.run_sync(f"SELECT * FROM gams_dr4.catalog_default WHERE source_id IN ({idl})").to_table().to_pandas()
    for c in g.columns:
        if g[c].dtype == object: g[c] = g[c].astype(str)
    g.to_parquet(p, index=False); print("gams", len(g))

esa(f"""SELECT source_id, ra, dec, l, b, parallax, parallax_error, tentative_parallax_bias, pmra, pmdec, ruwe,
 astrometric_excess_noise, blended, ipd_frac_multi_peak, ipd_frac_odd_win, ipd_gof_harmonic_amplitude,
 phot_g_mean_mag, phot_bp_mean_mag, phot_rp_mean_mag, bp_rp, radial_velocity, radial_velocity_error,
 rv_nb_transits, phot_variable_flag
 FROM gaiadr4.gaia_source WHERE source_id IN ({idl})""", "gaia_source")
gsrc = pd.read_parquet(f"{D}/gaia_source.parquet")
def cone(row):
    q = (f"SELECT source_id AS nb, phot_g_mean_mag AS g_nb, DISTANCE(POINT({row.ra},{row.dec}),POINT(ra,dec))*3600 AS sep "
         f"FROM gaiadr4.gaia_source WHERE 1=CONTAINS(POINT(ra,dec),CIRCLE({row.ra},{row.dec},2.0/3600.)) AND source_id<>{row.source_id}")
    for a in range(5):
        try:
            r = requests.post(TAP, data={"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": q}, timeout=90)
            if r.status_code == 200:
                x = pd.read_csv(io.BytesIO(r.content), dtype=str); x["target"] = row.source_id; x["g_t"] = row.phot_g_mean_mag; return x
        except Exception as e:
            pass
        time.sleep(4 * (a + 1))
    print("cone failed", row.source_id); return pd.DataFrame()
if not os.path.exists(f"{D}/neighbours.parquet"):
    with ThreadPoolExecutor(6) as ex:
        nbs = list(ex.map(cone, gsrc.itertuples()))
    pd.concat(nbs, ignore_index=True).to_parquet(f"{D}/neighbours.parquet", index=False); print("neighbours done")
esa(f"SELECT * FROM gaiadr4.nss_two_body_orbit WHERE source_id IN ({idl})", "nss_orbits")
esa(f"""SELECT source_id, mass_flame, mass_flame_lower, mass_flame_upper, teff_gspphot, ag_gspphot, evolstage_flame
 FROM gaiadr4.ap_xp WHERE source_id IN ({idl})""", "ap")

def dl(sid, rt, pre):
    path = f"{C}/{pre}_{sid}.csv"
    if os.path.exists(path):
        return
    for a in range(4):
        try:
            r = requests.get(DL, params={"RETRIEVAL_TYPE": rt, "ID": f"Gaia DR4 {sid}", "FORMAT": "csv"}, timeout=180)
            if r.status_code == 200:
                open(path, "wb").write(r.content); return
            if r.status_code in (404,) or b"No data" in r.content[:2000]:
                open(path, "w").close(); return
            if r.status_code == 500 and b"not found" in r.content.lower():
                open(path, "w").close(); return
        except Exception as e:
            print(sid, rt, e)
        time.sleep(4 * (a + 1))
    print("FAILED", sid, rt)

# epoch downloads: scripts/02b_epochs.py
n_a = sum(os.path.getsize(f"{C}/astro_{s}.csv") > 100 for s in ids if os.path.exists(f"{C}/astro_{s}.csv"))
n_r = sum(os.path.getsize(f"{C}/rv_{s}.csv") > 100 for s in ids if os.path.exists(f"{C}/rv_{s}.csv"))
print("epoch astrometry:", n_a, " rvs epochs:", n_r, " of", len(ids))
