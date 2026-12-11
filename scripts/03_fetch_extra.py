"""Amendment A1/A2 inputs: supplementary + BH-table orbits, DR3 astrometry, Hipparcos new reduction."""
import io, os, time
import pandas as pd, requests

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = f"{W}/data"
TAP = "https://gea.esac.esa.int/tap-server/tap/sync"
ids = sorted(set(pd.read_csv(f"{D}/targets.csv", dtype=str).source_id))
idl = ",".join(ids)

def esa(q, name):
    p = f"{D}/{name}.parquet"
    if os.path.exists(p):
        return pd.read_parquet(p)
    for a in range(6):
        try:
            r = requests.post(TAP, data={"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": q}, timeout=240)
            if r.status_code == 200:
                df = pd.read_csv(io.BytesIO(r.content), dtype=str)
                df.to_parquet(p, index=False); print(name, len(df)); return df
            print(name, r.status_code, r.text[-300:].replace("\n", " "))
        except Exception as e:
            print(name, "err", e)
        time.sleep(10 * (a + 1))
    raise SystemExit(f"failed {name}")

esa(f"SELECT * FROM gaiadr4.nss_two_body_orbit_supp WHERE source_id IN ({idl})", "nss_orbits_supp")
esa(f"SELECT * FROM gaiadr4.bh_two_body_orbit WHERE source_id IN ({idl})", "bh_orbits")
esa(f"""SELECT source_id, ra, dec, ra_error, dec_error, pmra, pmdec, pmra_error, pmdec_error, pmra_pmdec_corr, ruwe
 FROM gaiadr3.gaia_source WHERE source_id IN ({idl})""", "dr3_source")
hb = esa(f"SELECT source_id, original_ext_source_id AS hip FROM gaiadr3.hipparcos2_best_neighbour WHERE source_id IN ({idl})", "hip_xmatch")
if len(hb):
    hl = ",".join(sorted(set(hb.hip)))
    esa(f"SELECT hip, ra, dec, e_ra_rad, e_de_rad, pm_ra, pm_de, e_pm_ra, e_pm_de, plx FROM public.hipparcos_newreduction WHERE hip IN ({hl})", "hip_nr")
