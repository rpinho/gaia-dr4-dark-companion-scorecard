"""Epoch astrometry + RVS epoch velocities via DataLink only (independent of TAP)."""
import os, time, requests, pandas as pd
from concurrent.futures import ThreadPoolExecutor
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); C = f"{W}/data/epoch_cache"
DL = "https://gea.esac.esa.int/data-server/data"
ids = sorted(set(pd.read_csv(f"{W}/data/targets.csv", dtype=str).source_id))
def dl(a):
    sid, rt, pre = a; path = f"{C}/{pre}_{sid}.csv"
    if os.path.exists(path): return
    for k in range(6):
        try:
            r = requests.get(DL, params={"RETRIEVAL_TYPE": rt, "ID": f"Gaia DR4 {sid}", "FORMAT": "csv"}, timeout=300)
            if r.status_code == 200:
                tmp = path + ".part"; open(tmp, "wb").write(r.content); os.replace(tmp, path); return
            if r.status_code in (404, 500):
                open(path, "w").close(); print("empty", sid, rt, r.status_code, flush=True); return
            print("http", r.status_code, sid, rt, flush=True)
        except Exception as e:
            print("err", sid, rt, e, flush=True)
        time.sleep(10 * (k + 1))
    print("FAILED", sid, rt, flush=True)
jobs = [(s, "EPOCH_ASTROMETRY", "astro") for s in ids] + [(s, "EPOCH_PARAMETERS_RVS_SINGLE", "rv") for s in ids]
with ThreadPoolExecutor(4) as ex: list(ex.map(dl, jobs))
print("epochs done", flush=True)
