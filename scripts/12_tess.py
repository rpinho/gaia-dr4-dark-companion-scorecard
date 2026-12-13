"""TESS check for CHEOPS candidates: light curves from MAST (SPOC 2-min, TESS-SPOC and QLP FFI).
For each target: sectors, 2-h binned robust scatter, the strongest Lomb-Scargle peak (0.05-13 d),
and whether any sector covered a past predicted conjunction (A or B) +/- 3 sigma; if so, the binned flux there."""
import numpy as np, pandas as pd, warnings, os
from astropy.io import fits
from astropy.timeseries import LombScargle
from astroquery.mast import Observations
from astropy.coordinates import SkyCoord
import astropy.units as u
warnings.filterwarnings("ignore")
OUT = "out"; CACHE = "data/tess_cache"; os.makedirs(CACHE, exist_ok=True)
T = pd.read_csv(f"{OUT}/cheops_predictions.csv", dtype={"source_id": str})
sel = pd.concat([T[T.cheops_ok], T[~T.cheops_ok].sort_values("P_edgeon_x3err_max", ascending=False).head(5)])
J2017_5_JD = 2457936.875; BTJD0 = 2457000.0
gams = pd.read_parquet("data/gams.parquet"); gams["source_id"] = gams.source_id.astype(str)
nss = pd.read_parquet("data/nss_orbits.parquet"); nss["source_id"] = nss.source_id.astype(str)

def past_conj(sid, P, e, om, which):
    r = gams[gams.source_id == sid]
    r = r.iloc[0] if len(r) else nss[nss.source_id == sid].sort_values("significance").iloc[-1]
    Tp = float(r.t_periastron) + J2017_5_JD; eTp = float(r.t_periastron_error); eP = float(r.period_error)
    f = (np.pi / 2 - np.radians(om)) if which == "A" else (3 * np.pi / 2 - np.radians(om))
    E = 2 * np.arctan2(np.sqrt(1 - e) * np.sin(f / 2), np.sqrt(1 + e) * np.cos(f / 2)); M = (E - e * np.sin(E)) % (2 * np.pi)
    t0 = Tp + M / (2 * np.pi) * P
    out = []
    for k in range(-40, 40):
        t = t0 + k * P
        if 2458320 < t < 2461400: out.append((t, np.hypot(eTp, abs(k) * eP + abs((t - J2017_5_JD) / P) * 0)))
    return out

rows = []
if os.environ.get("BOX") == "1": sel = sel.iloc[0:0]
for _, s in sel.iterrows():
    c = SkyCoord(s.ra * u.deg, s.dec * u.deg)
    rec = dict(source_id=s.source_id, G=s.G, cheops_ok=s.cheops_ok)
    try:
        obs = Observations.query_region(c, radius=8 * u.arcsec)
        obs = obs[[(str(o["obs_collection"]) in ("TESS", "HLSP")) and str(o["provenance_name"]) in ("SPOC", "TESS-SPOC", "QLP") for o in obs]]
        prods = Observations.get_product_list(obs) if len(obs) else []
        if len(prods):
            prods = prods[[str(p["productFilename"]).endswith(("lc.fits", "llc.fits")) and "fast" not in str(p["productFilename"]) for p in prods]]
        files = []
        if len(prods):
            dl = Observations.download_products(prods, download_dir=CACHE, cache=True)
            files = [str(x) for x in dl["Local Path"]]
    except Exception as ex:
        rec["tess_note"] = f"query failed: {str(ex)[:80]}"; rows.append(rec); continue
    ts, fs, secs = [], [], set()
    for fn in files:
        try:
            h = fits.open(fn); d = h[1].data; hd = h[0].header
            col = "PDCSAP_FLUX" if "PDCSAP_FLUX" in d.names else ("KSPSAP_FLUX" if "KSPSAP_FLUX" in d.names else "SAP_FLUX")
            t = np.array(d["TIME"], float); fl = np.array(d[col], float)
            q = np.array(d["QUALITY"]) if "QUALITY" in d.names else np.zeros_like(t)
            m = np.isfinite(t) & np.isfinite(fl) & (q == 0)
            if m.sum() < 100: continue
            fl = fl[m] / np.nanmedian(fl[m]); ts.append(t[m]); fs.append(fl); secs.add(int(hd.get("SECTOR", -1)))
        except Exception:
            continue
    rec["tess_sectors"] = ",".join(map(str, sorted(secs))) if secs else "none"
    rec["n_lc_files"] = len(ts)
    if ts:
        t = np.concatenate(ts); fl = np.concatenate(fs)
        b = np.floor(t / (2 / 24)); dfb = pd.DataFrame(dict(b=b, t=t, f=fl)).groupby("b").agg(t=("t", "mean"), f=("f", "median"), n=("f", "size"))
        dfb = dfb[dfb.n >= 3]
        mad = 1.4826 * np.median(np.abs(dfb.f - np.median(dfb.f)))
        rec["rms_2h_ppm"] = float(mad * 1e6)
        fr, pw = LombScargle(t, fl).autopower(minimum_frequency=1 / 13, maximum_frequency=20, samples_per_peak=5)
        k = int(np.argmax(pw)); rec["ls_peak_d"] = float(1 / fr[k]); rec["ls_power"] = float(pw[k])
        amp = np.sqrt(4 * pw[k] / len(t)) * np.std(fl)
        cov = []
        for lab in ("A", "B"):
            for tc, sig in past_conj(s.source_id, s.P, s.e, s.omega, lab):
                tb = tc - BTJD0; w = max(3 * sig, 0.5)
                inwin = dfb[(dfb.t > tb - w) & (dfb.t < tb + w)]
                if len(inwin) > 6:
                    cov.append(f"{lab} {tc - BTJD0:.0f} BTJD ±{sig:.1f} d: {len(inwin)} 2-h bins, max {1e6 * (inwin.f.max() - np.median(dfb.f)):.0f} ppm")
        rec["past_conj_covered"] = "; ".join(cov) if cov else "no sector covered a predicted conjunction"
    rows.append(rec); print(rec, flush=True)
if os.environ.get("BOX") != "1": pd.DataFrame(rows).to_csv(f"{OUT}/tess_check.csv", index=False)

# --- second pass: is the largest excursion in each covered window a single 2-h bin or a pulse of the predicted length?
def excursions():
    R = pd.read_csv(f"{OUT}/tess_check.csv", dtype={"source_id": str})
    res = []
    for _, r in R.iterrows():
        if not isinstance(r.get("past_conj_covered"), str) or "BTJD" not in r.past_conj_covered: continue
        s = T[T.source_id == r.source_id].iloc[0]
        files = []
        for root, _, fns in os.walk(CACHE):
            files += [os.path.join(root, x) for x in fns if x.endswith(".fits")]
        c = SkyCoord(s.ra * u.deg, s.dec * u.deg); ts = []
        for fn in files:
            h = fits.open(fn); hd = h[0].header
            if "RA_OBJ" not in hd or c.separation(SkyCoord(hd["RA_OBJ"] * u.deg, hd["DEC_OBJ"] * u.deg)).arcsec > 8: continue
            d = h[1].data; col = "PDCSAP_FLUX" if "PDCSAP_FLUX" in d.names else ("KSPSAP_FLUX" if "KSPSAP_FLUX" in d.names else "SAP_FLUX")
            t = np.array(d["TIME"], float); fl = np.array(d[col], float); q = np.array(d["QUALITY"]) if "QUALITY" in d.names else 0 * t
            m = np.isfinite(t) & np.isfinite(fl) & (q == 0)
            if m.sum() > 100: ts.append(pd.DataFrame(dict(t=t[m], f=fl[m] / np.nanmedian(fl[m]))))
        df = pd.concat(ts); df["b"] = np.floor(df.t / (2 / 24))
        fb = df.groupby("b").agg(t=("t", "mean"), f=("f", "median"), n=("f", "size")); fb = fb[fb.n >= 3]
        mad = 1.4826 * np.median(np.abs(fb.f - fb.f.median()))
        dur_h = float(s.SL_dur_h_A); nb_pred = max(1, int(dur_h / 2))
        roll = fb.f.rolling(nb_pred, center=True).mean() - fb.f.median()
        snr = roll / (mad / np.sqrt(nb_pred))
        best = []
        for item in r.past_conj_covered.split("; "):
            lab = item.split()[0]; tb = float(item.split()[1]); w = max(3 * float(item.split("±")[1].split()[0]), 0.5)
            mwin = (fb.t > tb - w) & (fb.t < tb + w)
            if mwin.sum() == 0: continue
            k = snr[mwin].idxmax()
            # red-noise calibration: same-width windows centred at random observed times
            rng = np.random.default_rng(1); ok = snr.notna()
            cents = rng.choice(fb.t[ok].values, 2000)
            mx = np.array([snr[(fb.t > c0 - w) & (fb.t < c0 + w)].max() for c0 in cents])
            fap = float(np.mean(mx >= snr[k]))
            best.append(f"{lab} {tb:.0f}: best {nb_pred*2} h box {1e6*roll[k]:.0f} ppm, white-noise S/N {snr[k]:.1f}, "
                        f"random-window FAP {fap:.2f} (predicted {s.SL_amp_ppm_A:.0f} ppm if edge-on)")
        res.append(dict(source_id=r.source_id, rms_2h_ppm=mad * 1e6, pred_dur_h=dur_h, box_search="; ".join(best)))
        print(res[-1], flush=True)
    pd.DataFrame(res).to_csv(f"{OUT}/tess_box_search.csv", index=False)

if __name__ == "__main__" and os.environ.get("BOX") == "1":
    excursions()
