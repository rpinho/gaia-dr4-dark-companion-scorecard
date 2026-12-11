"""Retry the failed 2" neighbour cone for 5794629451816819840 and check the DR4 T6 flag columns for a few sources."""
import requests, io, time, os, pandas as pd
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = f"{W}/data"
TAP = "https://gea.esac.esa.int/tap-server/tap/sync"
def q(s):
    for a in range(30):
        try:
            r = requests.post(TAP, data={"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": s}, timeout=180)
            if r.status_code == 200:
                return pd.read_csv(io.StringIO(r.text), dtype=str)
        except Exception:
            pass
        time.sleep(20)
    raise SystemExit("archive unavailable")
gs = pd.read_parquet(f"{D}/gaia_source.parquet"); r = gs[gs.source_id.astype(str) == "5794629451816819840"].iloc[0]
nb = q(f"SELECT source_id AS nb, phot_g_mean_mag AS g_nb, DISTANCE(POINT({r.ra},{r.dec}),POINT(ra,dec))*3600 AS sep "
       f"FROM gaiadr4.gaia_source WHERE 1=CONTAINS(POINT(ra,dec),CIRCLE({r.ra},{r.dec},2.0/3600.)) AND source_id<>5794629451816819840")
nb["target"] = "5794629451816819840"; nb["g_t"] = str(r.phot_g_mean_mag)
print("cone ok:", len(nb), "neighbours"); print(nb.to_string())
old = pd.read_parquet(f"{D}/neighbours.parquet")
if len(nb):
    pd.concat([old.astype(str), nb[old.columns].astype(str)], ignore_index=True).to_parquet(f"{D}/neighbours.parquet", index=False)
open(f"{D}/cone_retry_ok.txt", "w").write(f"5794629451816819840 cone ok, {len(nb)} neighbours\n")
fl = q("SELECT source_id, phot_g_mean_mag, ipd_frac_multi_peak, ipd_frac_odd_win, blended, ipd_gof_harmonic_amplitude FROM gaiadr4.gaia_source "
       "WHERE source_id IN (5794629451816819840, 4373465352415301632, 6706374111666408960, 3040827881977465344)")
print(fl.to_string())
fl.to_csv(f"{D}/t6_flag_check.csv", index=False)
