"""Run the frozen battery (CRITERIA_FROZEN.md + AMENDMENTS.md A0-A2) on all targets.
Usage: 04_run.py [--only ID,ID] [--workers N]
Writes out/per_source.csv (+ out/t2/<id>.npz periodograms)."""
import os, sys, json, argparse, warnings
import numpy as np, pandas as pd
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import battery as B

warnings.filterwarnings("ignore")
W = B.W; D = B.D; OUT = f"{W}/out"; os.makedirs(f"{OUT}/t2", exist_ok=True)
J2017_5 = 7.5 * 365.25  # days from J2010.0 to J2017.5

def f(x):
    try:
        v = float(x); return v if np.isfinite(v) else np.nan
    except Exception:
        return np.nan

def load_tables():
    g = pd.read_parquet(f"{D}/gams.parquet"); g["source_id"] = g.source_id.astype(str)
    gs = pd.read_parquet(f"{D}/gaia_source.parquet")
    nb = pd.read_parquet(f"{D}/neighbours.parquet")
    nss = pd.read_parquet(f"{D}/nss_orbits.parquet")
    sup = pd.read_parquet(f"{D}/nss_orbits_supp.parquet") if os.path.exists(f"{D}/nss_orbits_supp.parquet") else pd.DataFrame()
    bh = pd.read_parquet(f"{D}/bh_orbits.parquet") if os.path.exists(f"{D}/bh_orbits.parquet") else pd.DataFrame()
    ap = pd.read_parquet(f"{D}/ap.parquet") if os.path.exists(f"{D}/ap.parquet") else pd.DataFrame(columns=["source_id"])
    d3 = pd.read_parquet(f"{D}/dr3_source.parquet") if os.path.exists(f"{D}/dr3_source.parquet") else pd.DataFrame()
    hx = pd.read_parquet(f"{D}/hip_xmatch.parquet") if os.path.exists(f"{D}/hip_xmatch.parquet") else pd.DataFrame()
    hn = pd.read_parquet(f"{D}/hip_nr.parquet") if os.path.exists(f"{D}/hip_nr.parquet") else pd.DataFrame()
    return dict(g=g, gs=gs, nb=nb, nss=nss, sup=sup, bh=bh, ap=ap, d3=d3, hx=hx, hn=hn)

SB_TYPES = ("SB1", "SB2", "SB1C", "SB2C", "EclipsingSpectro", "Eclipsing")

def campbell_from_row(r):
    """Return dict of P,e,tp_rel,a0,inc,om,Om (+A,B,F,G) from an NSS-like row (dict of strings/floats)."""
    P = f(r.get("period")); e = f(r.get("eccentricity")); tp = f(r.get("t_periastron"))
    if not np.isfinite(e): e = 0.0
    a0 = f(r.get("semi_major_axis")); inc = f(r.get("inclination")); om = f(r.get("arg_periastron")); Om = f(r.get("pos_ascending_node"))
    A_, B_, F_, G_ = (f(r.get(k)) for k in ("a_thiele_innes", "b_thiele_innes", "f_thiele_innes", "g_thiele_innes"))
    if np.isfinite(a0) and np.isfinite(inc) and np.isfinite(om) and np.isfinite(Om):
        A_, B_, F_, G_ = B.thiele_innes(a0, inc, om, Om)
    elif np.isfinite(A_):
        u = 0.5 * (A_**2 + B_**2 + F_**2 + G_**2); v = A_ * G_ - B_ * F_
        a0 = np.sqrt(u + np.sqrt(max(0, u * u - v * v))); inc = np.degrees(np.arccos(np.clip(v / a0**2, -1, 1)))
        om_p_Om = np.arctan2(B_ - F_, A_ + G_); om_m_Om = np.arctan2(-B_ - F_, A_ - G_)
        om = np.degrees((om_p_Om + om_m_Om) / 2); Om = np.degrees((om_p_Om - om_m_Om) / 2)
    return dict(P=P, e=e, tp_rel=tp if np.isfinite(tp) else 0.0, a0=a0, a0_err=f(r.get("semi_major_axis_error")),
                inc=inc, om=om, Om=Om, A=A_, B=B_, F=F_, G=G_, K1=f(r.get("semi_amplitude_primary")),
                K1_err=f(r.get("semi_amplitude_primary_error")), P_err=f(r.get("period_error")),
                sig=f(r.get("significance")), stype=str(r.get("nss_solution_type", r.get("solution_type"))))

def pick_orbit(sid, T):
    g = T["g"]; row = g[g.source_id == sid]
    if len(row):
        r = row.iloc[0].to_dict(); o = campbell_from_row(r); o["src"] = "GAMS (main NSS)"; o["gams"] = r
        return o
    sb_first = None
    for name in ("nss", "sup", "bh"):
        t = T[name]
        if len(t) == 0: continue
        rr = t[t.source_id.astype(str) == sid]
        if len(rr) == 0: continue
        if "solution_type" in rr:
            ast = rr[~rr.solution_type.isin(SB_TYPES)]
            if len(ast):
                ast = ast.assign(_s=ast.significance.astype(float)).sort_values("_s", ascending=False)
                o = campbell_from_row(ast.iloc[0].to_dict())
                o["src"] = {"nss": "main NSS (not in GAMS)", "sup": "SUPPLEMENTARY NSS", "bh": "bh_two_body_orbit"}[name]
                o["gams"] = None; return o
            if name == "nss" and sb_first is None:
                sb = rr[rr.solution_type.isin(SB_TYPES)]
                if len(sb):
                    sb_first = sb.iloc[0].to_dict()  # A1: SB1-only only if no astrometric orbit in supp/bh either
        else:
            o = campbell_from_row(rr.iloc[0].to_dict()); o["src"] = name; o["gams"] = None; return o
    if sb_first is not None:
        o = campbell_from_row(sb_first); o["src"] = "SB1-only"; o["gams"] = None; return o
    return None

AMEND = os.environ.get("A4") == "1"
A5 = os.environ.get("A5") == "1"
CONE_FAILED = set() if os.path.exists(f"{D}/cone_retry_ok.txt") else {"5794629451816819840"}

def run_source(args):
    sid, T = args
    res = {"source_id": sid}
    o = pick_orbit(sid, T)
    gs = T["gs"][T["gs"].source_id == sid]
    gsr = gs.iloc[0].to_dict() if len(gs) else {}
    ap = T["ap"][T["ap"].source_id == sid]; apr = ap.iloc[0].to_dict() if len(ap) else {}
    res["G"] = f(gsr.get("phot_g_mean_mag"))
    # ---- T6 flags
    mp = f(gsr.get("ipd_frac_multi_peak")); hg = f(gsr.get("ipd_gof_harmonic_amplitude")); bl = str(gsr.get("blended")).lower() in ("true", "1")
    nb = T["nb"][T["nb"].target.astype(str) == sid]
    close = nb[(nb.sep.astype(float) < 2.0) & (nb.g_nb.astype(float) - nb.g_t.astype(float) < 3)] if len(nb) else nb
    fl = []
    if np.isfinite(mp) and mp > 2: fl.append(f"multipeak {mp:.0f}%")
    if np.isfinite(hg) and hg > 0.1: fl.append(f"harmonic {hg:.2f}")
    if bl: fl.append("blended")
    if len(close): fl.append(f"neighbour {float(close.sep.astype(float).min()):.2f}\" dG<3")
    if sid in CONE_FAILED: fl.append("neighbour check not evaluable (archive query failed)")
    res["t6_flags"] = "; ".join(fl)
    res["_fl_list"] = "|".join(fl); res["ruwe_dr4"] = f(gsr.get("ruwe"))
    if o is None:
        res.update(orbit_src="none", verdict_stage="no orbit"); return res
    res.update(orbit_src=o["src"], stype=o["stype"], P=o["P"], e=o["e"], sig=o["sig"], a0=o["a0"])
    gm = o["gams"]
    plx_corr = f(gm["parallax_corrected"]) if gm else f(gsr.get("parallax")) - (f(gsr.get("tentative_parallax_bias")) if np.isfinite(f(gsr.get("tentative_parallax_bias"))) else 0)
    plx_err = f(gm["parallax_error"]) if gm else f(gsr.get("parallax_error"))
    if gm is None and o["src"] != "SB1-only":
        # NSS rows carry their own parallax
        for name in ("nss", "sup", "bh"):
            t = T[name]
            if len(t) and "parallax" in t:
                rr = t[(t.source_id.astype(str) == sid)]
                if len(rr) and np.isfinite(f(rr.iloc[0].get("parallax"))):
                    tpb = f(gsr.get("tentative_parallax_bias")); tpb = tpb if np.isfinite(tpb) else 0
                    plx_corr = f(rr.iloc[0]["parallax"]) - tpb; plx_err = f(rr.iloc[0].get("parallax_error")); break
    res["plx_corr"] = plx_corr
    # ---- T1
    if gm:
        pms, ptr = f(gm["p_ms"]), f(gm["p_tr"])
        res.update(p_ms=pms, p_tr=ptr, gams_status=gm["status"], amrf=f(gm["amrf"]), nss41=gm.get("q_nss41_orbit_cuts"))
        res["t1_class"] = ("III" if ptr < 0.01 else "II" if pms < 0.01 else "I") if np.isfinite(ptr) else "not triaged"
    else:
        res["t1_class"] = "not triaged" if o["src"] != "SB1-only" else "SB1-only"
    # ---- T5 mass
    rng = np.random.default_rng(B.RNG_SEED + int(sid) % 100000)
    n = 20000
    if gm and np.isfinite(f(gm["m1"])):
        M1 = B.split_normal(rng, f(gm["m1"]), f(gm["m1_lower"]), f(gm["m1_upper"]), n); res["m1_src"] = "nss_masses (GAMS)"; res["M1"] = f(gm["m1"])
    elif np.isfinite(f(apr.get("mass_flame"))):
        m = f(apr["mass_flame"]); M1 = m * (1 + 0.1 * rng.standard_normal(n)); res["m1_src"] = "FLAME ±10%"; res["M1"] = m
    else:
        M1 = None; res["m1_src"] = "none"
    if M1 is not None:
        M1 = np.clip(M1, 0.05, None)
        if o["src"] == "SB1-only":
            K = o["K1"]; Ke = o["K1_err"] if np.isfinite(o["K1_err"]) else 0.05 * K
            Kd = K + Ke * rng.standard_normal(n)
            F = 1.0361e-7 * (1 - o["e"] ** 2) ** 1.5 * Kd ** 3 * o["P"]
            res["m2_kind"] = "minimum (i=90)"
        else:
            if gm and np.isfinite(f(gm["gamma"])):
                Gm, sG = f(gm["gamma"]), f(gm["sigma_gamma"])
            else:
                Gm = (o["a0"] / plx_corr) * (o["P"] / B.YR) ** (-2 / 3)
                rel = np.sqrt((o["a0_err"] / o["a0"]) ** 2 + (plx_err / plx_corr) ** 2 + (2 / 3 * (o["P_err"] / o["P"])) ** 2) if np.isfinite(o["a0_err"]) else 0.1
                sG = Gm * (rel if np.isfinite(rel) else 0.1)
            Gd = np.clip(Gm + sG * rng.standard_normal(n), 1e-4, None)
            F = Gd ** 3; res["m2_kind"] = "dark companion"; res["Gamma"] = Gm
        M2 = B.solve_m2(F, M1)
        res.update(m2_p05=np.percentile(M2, 5), m2_p50=np.percentile(M2, 50), m2_p95=np.percentile(M2, 95))
    # ---- T3a colour excess
    if gm and np.isfinite(f(gm["ce_corr_2gyr"])) and f(gm["ce_mg"]) >= 4:
        sig = max(f(gm["ce_2gyr_error"]), f(gm["ce_zp_sigma_2gyr"]) if np.isfinite(f(gm["ce_zp_sigma_2gyr"])) else 0)
        res["ce"] = f(gm["ce_corr_2gyr"]); res["ce_sig"] = sig
        res["t3a"] = "RED EXCESS" if res["ce"] >= 2 * sig else "no red excess"
    else:
        res["t3a"] = "N/A"
    # ---- T3b photocentre vs RV
    rho = rho_e = np.nan; how = ""
    if o["src"] != "SB1-only" and np.isfinite(o["a0"]) and np.isfinite(plx_corr) and plx_corr > 0 and np.isfinite(o["inc"]):
        Kd = B.k_dark(o["a0"], plx_corr, o["P"], o["e"], o["inc"])
        relKd = np.sqrt(((o["a0_err"] / o["a0"]) if np.isfinite(o["a0_err"]) else 0.05) ** 2 + (plx_err / plx_corr) ** 2)
        if np.isfinite(o["K1"]) and o["K1"] > 0:
            rho = o["K1"] / Kd; rho_e = rho * np.sqrt((o["K1_err"] / o["K1"]) ** 2 + relKd ** 2); how = "AstroSpectroSB1 K1"
        else:
            rv = B.load_rvs(sid)
            if rv is not None and len(rv) >= 10:
                t = B.rv_time_days_j2010(rv.obs_time_rv.values)
                v = rv.radial_velocity.values.astype(float); ev = rv.radial_velocity_error.values.astype(float)
                ph = ((t - (o["tp_rel"] + J2017_5)) / o["P"]) % 1
                cover = len(np.unique(np.floor(ph * 10))) / 10
                res["rv_n"] = len(rv); res["rv_phase_cover"] = cover
                if cover >= 0.3:
                    shp = B.rv_model_shape(t, o["P"], o["e"], o["tp_rel"] + J2017_5, np.radians(o["om"]))
                    X = np.column_stack([np.ones_like(t), shp]); w = 1 / ev
                    bb, *_ = np.linalg.lstsq(X * w[:, None], v * w, rcond=None)
                    r = (v - X @ bb) * w; chi2r = np.sum(r ** 2) / max(1, len(v) - 2)
                    cov = np.linalg.inv((X * w[:, None]).T @ (X * w[:, None])) * max(1, chi2r)
                    K = abs(bb[1]); Ke = np.sqrt(cov[1, 1])
                    rho = K / Kd; rho_e = rho * np.sqrt((Ke / max(K, 1e-6)) ** 2 + relKd ** 2); how = f"RVS epochs n={len(v)}, chi2r={chi2r:.1f}, K sign {'+' if bb[1] > 0 else '-'}"
        if A5 and not np.isfinite(rho) and os.path.exists(f"{D}/external_rv.csv"):
            # A7: a published line-by-line RV amplitude at the DR4 orbital shape, from public spectra, stands in for DR4 RVs
            ext = pd.read_csv(f"{D}/external_rv.csv", dtype={"source_id": str})
            ext = ext[ext.source_id == sid]
            if len(ext):
                K, Ke = float(ext.K.iloc[0]), float(ext.K_err.iloc[0])
                rho = K / Kd; rho_e = rho * np.sqrt((Ke / K) ** 2 + relKd ** 2); how = "external (A7): " + str(ext.source.iloc[0])
        res.update(K_dark=Kd)
    res.update(rho=rho, rho_err=rho_e, t3b_how=how)
    if np.isfinite(rho):
        res["t3b"] = "LUMINOUS" if (rho - 1) > 3 * rho_e else "consistent with dark"
        if "m2_p50" in res:
            q = res["m2_p50"] / res["M1"]
            bmax = max(0.0, (1 - 1 / (rho + 2 * rho_e)) * q / (1 + q)); res["beta_max"] = bmax
            AG = f(gm["ag_gspphot"]) if gm else f(apr.get("ag_gspphot"))
            MG1 = res["G"] + 5 * np.log10(plx_corr) - 10 - (AG if np.isfinite(AG) and AG > 0 else 0)
            bs, bp = B.lum_fractions(MG1, res["m2_p50"]); res.update(MG1=MG1, beta_single=float(bs), beta_pair=float(bp))
            res["t3b_dark"] = bool(bmax < min(bs, bp))
    else:
        res["t3b"] = "N/A"
    # ---- T2 epoch refit
    if o["src"] != "SB1-only":
        d = B.load_transits(sid)
        if d is None:
            res["t2"] = "N/A"; res["t2_reason"] = "no epoch astrometry"
        else:
            cat = dict(P=o["P"], e=o["e"], tp=o["tp_rel"] + J2017_5, t_ref=J2017_5)
            t2 = B.t2_refit(d, cat, amend=AMEND, a5=A5)
            pgm = t2.pop("_periodogram", None); rf = t2.pop("_refined", None)
            tdir = f"{OUT}/" + ("t2_R3" if A5 else "t2_R2" if AMEND else "t2_R1"); os.makedirs(tdir, exist_ok=True)
            if pgm is not None:
                extra = dict(rgrid=rf[0], robs=rf[1]) if rf is not None else {}
                np.savez_compressed(f"{tdir}/{sid}.npz", grid=pgm[0], obs=pgm[1], trials=pgm[2], **extra)
            res.update(t2)
    else:
        res["t2"] = "N/A"; res["t2_reason"] = "SB1-only"
    # ---- T4 PMa
    res["t4"] = "N/A"
    hx = T["hx"]
    if len(hx) and o["src"] != "SB1-only" and np.isfinite(o["A"]):
        h = hx[hx.source_id.astype(str) == sid]
        d3 = T["d3"][T["d3"].source_id.astype(str) == sid] if len(T["d3"]) else []
        if len(h) and len(d3):
            hn = T["hn"][T["hn"].hip.astype(str) == str(h.iloc[0].hip)]
            if len(hn):
                hr = hn.iloc[0]; dr = d3.iloc[0]
                dec = np.radians(f(dr.dec))
                dra = (f(dr.ra) - f(hr.ra)) * np.cos(dec) * 3.6e6; ddec = (f(dr.dec) - f(hr.dec)) * 3.6e6
                mhga, mhgd = dra / 24.75, ddec / 24.75
                ehg_a = np.hypot(f(hr.e_ra_rad), f(dr.ra_error)) / 24.75; ehg_d = np.hypot(f(hr.e_de_rad), f(dr.dec_error)) / 24.75
                oa, od = f(dr.pmra) - mhga, f(dr.pmdec) - mhgd
                pa, pd_ = B.pma_pred(o["P"], o["e"], 2017.5 + o["tp_rel"] / B.YR, o["A"], o["B"], o["F"], o["G"])
                sa = np.sqrt(f(dr.pmra_error) ** 2 + ehg_a ** 2 + 0.2 ** 2); sd = np.sqrt(f(dr.pmdec_error) ** 2 + ehg_d ** 2 + 0.2 ** 2)
                chi2 = ((oa - pa) / sa) ** 2 + ((od - pd_) / sd) ** 2
                chi0 = (oa / sa) ** 2 + (od / sd) ** 2
                res.update(pma_obs=f"{oa:.2f},{od:.2f}", pma_pred=f"{pa:.2f},{pd_:.2f}", pma_chi2=chi2, pma_chi2_null=chi0,
                           t4="consistent" if chi2 < 11.8 else "INCONSISTENT", hip=str(h.iloc[0].hip))
    return res

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--only", default=""); ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--out", default="per_source.csv")
    a = ap.parse_args()
    T = load_tables()
    tg = pd.read_csv(f"{D}/targets.csv", dtype=str)
    ids = sorted(set(tg.source_id)) if not a.only else a.only.split(",")
    with Pool(a.workers) as p:
        rows = p.map(run_source, [(s, T) for s in ids], chunksize=1)
    df = pd.DataFrame(rows)
    df.to_csv(f"{OUT}/{a.out}", index=False)
    print(df[[c for c in ["source_id", "orbit_src", "t1_class", "t2", "t2_reason", "p_noise", "boot_stable", "t3a", "t3b", "rho", "m2_p05", "m2_p50", "t4", "t6_flags"] if c in df]].to_string())

if __name__ == "__main__":
    main()
