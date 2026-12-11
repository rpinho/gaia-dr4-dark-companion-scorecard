"""Position cross-match of bright targets (G<12) to the Hipparcos new reduction (ESA archive), DR3 positions
propagated back to 1991.25. Replaces hip_xmatch/hip_nr when the best-neighbour table returns few rows (A2)."""
import io, os, time, numpy as np, pandas as pd, requests
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = f"{W}/data"
TAP = "https://gea.esac.esa.int/tap-server/tap/sync"
d3 = pd.read_parquet(f"{D}/dr3_source.parquet"); gs = pd.read_parquet(f"{D}/gaia_source.parquet")
x = d3.merge(gs[["source_id", "phot_g_mean_mag"]], on="source_id")
x = x[x.phot_g_mean_mag.astype(float) < 12]
rows, hips = [], []
for r in x.itertuples():
    ra, de, pa, pd_ = map(float, (r.ra, r.dec, r.pmra, r.pmdec))
    dt = -24.75
    ra0 = ra + pa * dt / 3.6e6 / np.cos(np.radians(de)); de0 = de + pd_ * dt / 3.6e6
    q = (f"SELECT hip, ra, dec, e_ra_rad, e_de_rad, pm_ra, pm_de, e_pm_ra, e_pm_de, plx, "
         f"DISTANCE(POINT({ra0},{de0}),POINT(ra,dec))*3600 AS sep FROM public.hipparcos_newreduction "
         f"WHERE 1=CONTAINS(POINT(ra,dec),CIRCLE({ra0},{de0},3.0/3600.))")
    for a in range(8):
        try:
            rr = requests.post(TAP, data={"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": q}, timeout=120)
            if rr.status_code == 200:
                t = pd.read_csv(io.BytesIO(rr.content), dtype=str)
                if len(t):
                    t = t.assign(_s=t.sep.astype(float)).sort_values("_s").iloc[:1]
                    hips.append(t.drop(columns="_s")); rows.append(dict(source_id=r.source_id, hip=t.hip.iloc[0], sep=t.sep.iloc[0]))
                break
        except Exception as e:
            pass
        time.sleep(8 * (a + 1))
    else:
        print("failed", r.source_id)
pd.DataFrame(rows).to_parquet(f"{D}/hip_xmatch.parquet", index=False)
pd.concat(hips, ignore_index=True).drop_duplicates("hip").to_parquet(f"{D}/hip_nr.parquet", index=False)
print(len(x), "bright targets;", len(rows), "Hipparcos matches")
print(pd.DataFrame(rows).to_string())
