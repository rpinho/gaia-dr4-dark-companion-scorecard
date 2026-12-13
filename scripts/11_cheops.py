"""CHEOPS follow-up predictions for the R3 survivors (v1.0.1).

For each surviving source: host radius, ellipsoidal / reflection / Doppler-beaming amplitudes, self-lensing peak
amplitude and duration at conjunction, the probability that the orbit is edge-on enough for self-lensing (from the
DR4 inclination and its error), conjunction dates in 2027 with timing errors, and CHEOPS visibility on those dates
(Sun separation > 117 deg, |ecliptic latitude| < 65 deg, 6 <= G <= 13).
Elements: DR4 Campbell elements with their formal errors, drawn as independent Gaussians (correlations ignored).
"""
import numpy as np, pandas as pd
from scipy.stats import norm
from astropy.time import Time
from astropy.coordinates import SkyCoord, get_sun, GeocentricTrueEcliptic
import astropy.units as u

D = "data"; OUT = "out"
RNG = np.random.default_rng(20261212)
G_SI = 6.674e-11; MSUN = 1.989e30; RSUN = 6.957e8; AU = 1.496e11; C = 2.998e8; DAY = 86400.0
J2017_5_JD = 2457936.875
N = 20000
SUN_LIM = 117.0; BETA_LIM = 65.0; GMIN, GMAX = 6.0, 13.0

sc = pd.read_csv(f"{OUT}/scorecard_A5.csv", dtype={"source_id": str})
ps = pd.read_csv(f"{OUT}/per_source_A5.csv", dtype={"source_id": str})
surv = sc[sc.verdict == "SURVIVES"]
first = surv.groupby("source_id").agg(claims=("claim_no", lambda x: ",".join(map(str, x))),
                                      finding=("finding_id", "first"), finder=("finder", "first"),
                                      claimed_type=("claimed_type", "first"), type_check=("type_check", "first")).reset_index()
g = pd.read_parquet(f"{D}/gams.parquet"); g["source_id"] = g.source_id.astype(str)
n = pd.read_parquet(f"{D}/nss_orbits.parquet"); n["source_id"] = n.source_id.astype(str)
sp = pd.read_parquet(f"{D}/nss_orbits_supp.parquet"); sp["source_id"] = sp.source_id.astype(str)
gs = pd.read_parquet(f"{D}/gaia_source.parquet"); gs["source_id"] = gs.source_id.astype(str)
ap = pd.read_parquet(f"{D}/ap.parquet"); ap["source_id"] = ap.source_id.astype(str)
SB = ("SB1", "SB2", "SB1C", "SB2C", "EclipsingSpectro", "Eclipsing")

def orbit_row(sid):
    r = g[g.source_id == sid]
    if len(r): return r.iloc[0], "GAMS", str(r.iloc[0].nss_solution_type)
    for t in (n, sp):
        r = t[(t.source_id == sid) & ~t.solution_type.isin(SB)]
        if len(r):
            r = r.assign(_s=r.significance.astype(float)).sort_values("_s", ascending=False)
            return r.iloc[0], "NSS", str(r.iloc[0].solution_type)
    return None, None, None

def fz(x, d=np.nan):
    try:
        x = float(x); return x if np.isfinite(x) else d
    except Exception: return d

def bc_g(teff):
    t = teff - 5772.0
    if 4000 <= teff <= 8000: a = (6.000e-2, 6.731e-5, -6.647e-8, 2.859e-11, -7.197e-15)
    elif 3300 <= teff < 4000: a = (1.749, 1.977e-3, 3.737e-7, -8.966e-11, -4.183e-14)
    else: return np.nan
    return sum(c * t**k for k, c in enumerate(a))

def t_of_f(f, e, P, Tp):
    E = 2 * np.arctan2(np.sqrt(1 - e) * np.sin(f / 2), np.sqrt(1 + e) * np.cos(f / 2))
    M = E - e * np.sin(E)
    return Tp + (M % (2 * np.pi)) / (2 * np.pi) * P

rows = []
t27a, t27b = Time("2027-01-01").jd, Time("2028-01-01").jd
for _, s in first.iterrows():
    sid = s.source_id
    o, osrc, stype = orbit_row(sid)
    p = ps[ps.source_id == sid].iloc[0]
    q = gs[gs.source_id == sid].iloc[0]
    a_ = ap[ap.source_id == sid]
    Gm = fz(q.phot_g_mean_mag); ra, dec = fz(q.ra), fz(q.dec)
    P, eP = fz(o.period), fz(o.period_error, 0)
    e, ee = fz(o.eccentricity, 0), fz(o.eccentricity_error, 0)
    inc, ei = fz(o.inclination), fz(o.inclination_error)
    om, eom = fz(o.arg_periastron), fz(o.arg_periastron_error, 0)
    Tp, eTp = fz(o.t_periastron) + J2017_5_JD, fz(o.t_periastron_error, 0)
    M1, M2 = fz(p.M1), fz(p.m2_p50)
    M2lo, M2hi = fz(p.m2_p05), fz(p.m2_p95)
    # host radius: Stefan-Boltzmann from M_G + BC_G(Teff) where Teff in 3300-8000 K, else from log g and M1
    teff = fz(g[g.source_id == sid].teff_gspphot.iloc[0]) if (g.source_id == sid).any() else fz(a_.teff_gspphot.iloc[0]) if len(a_) else np.nan
    logg = fz(g[g.source_id == sid].logg_gspphot.iloc[0]) if (g.source_id == sid).any() else np.nan
    plx = fz(p.plx_corr) if np.isfinite(fz(p.plx_corr)) else fz(q.parallax)
    AG = fz(a_.ag_gspphot.iloc[0], 0) if len(a_) else 0
    MG = Gm + 5 * np.log10(plx) - 10 - max(AG, 0)
    bc = bc_g(teff) if np.isfinite(teff) else np.nan
    if np.isfinite(bc):
        L = 10 ** (-0.4 * (MG + bc - 4.74)); R1 = np.sqrt(L) * (5772.0 / teff) ** 2; rsrc = "L,Teff"
    elif np.isfinite(logg):
        R1 = np.sqrt(M1 / 10 ** (logg - 4.438)); rsrc = "logg,M1"
    else:
        R1 = M1 ** 0.8; rsrc = "MS M-R"
    # Monte Carlo over elements and masses
    Ps = P + eP * RNG.standard_normal(N)
    es = np.clip(e + ee * RNG.standard_normal(N), 0, 0.98)
    oms = np.radians(om + eom * RNG.standard_normal(N))
    Tps = Tp + eTp * RNG.standard_normal(N)
    M2s = np.clip(M2 + (M2hi - M2lo) / 3.29 * RNG.standard_normal(N), 0.1, None)
    M1s = np.clip(M1 * (1 + 0.1 * RNG.standard_normal(N)), 0.1, None)
    R1s = R1 * (1 + 0.1 * RNG.standard_normal(N))
    a_au = ((M1s + M2s) * (Ps / 365.25) ** 2) ** (1 / 3)
    out = dict(source_id=sid, claims=s.claims, finding=s.finding, finder=s.finder, claimed_type=s.claimed_type,
               type_check=s.type_check, G=Gm, ra=ra, dec=dec, solution_type=stype, P=P, e=e, inc=inc, inc_err=ei,
               omega=om, M1=M1, M2=M2, R1=R1, R1_src=rsrc, teff=teff, a_AU=float(np.median(a_au)))
    # ellipsoidal (periastron, alpha=1) and reflection of a hypothetical stellar companion of mass M2 (p=0.5)
    sini2 = np.sin(np.radians(inc)) ** 2
    rp = a_au * (1 - es) * AU / RSUN
    out["A_ell_ppm_peri"] = float(np.median(M2s / M1s * (R1s / rp) ** 3 * sini2) * 1e6)
    out["A_refl_star_ppm"] = float(np.median(0.5 * (M2s ** 0.8 / (a_au * AU / RSUN)) ** 2) * 1e6)  # hypothetical MS companion, albedo 0.5
    K1 = 2 * np.pi * a_au * AU * M2s / (M1s + M2s) * np.sin(np.radians(inc)) / (Ps * DAY * np.sqrt(1 - es ** 2))
    out["A_beam_ppm"] = float(np.median(4 * K1 / C) * 1e6)
    # two conjunctions: A = companion in front of the star (self-lensing) under the RV convention
    # (primary farthest when omega+f = 90 deg); B = the other one. Astrometry-only orbits cannot tell A from B.
    for lab, fc in (("A", np.pi / 2 - oms), ("B", 3 * np.pi / 2 - oms)):
        rc = a_au * AU * (1 - es ** 2) / (1 + es * np.cos(fc))           # m
        RE = np.sqrt(4 * G_SI * M2s * MSUN * rc / C ** 2)                  # m
        rho = R1s * RSUN / RE
        amp = np.sqrt(1 + 4 / rho ** 2) - 1
        vth = 2 * np.pi * a_au * AU / (Ps * DAY) * (1 + es * np.cos(fc)) / np.sqrt(1 - es ** 2)
        dur = 2 * R1s * RSUN / vth / 3600
        # probability the impact parameter at conjunction is < R1 + RE, given i ~ N(inc, ei)
        delta = np.degrees(np.arcsin(np.clip((R1s * RSUN + RE) / rc, 0, 1)))
        pr = norm.cdf((90 + delta - inc) / ei) - norm.cdf((90 - delta - inc) / ei) if np.isfinite(ei) and ei > 0 else np.nan
        pr3 = norm.cdf((90 + delta - inc) / (3 * ei)) - norm.cdf((90 - delta - inc) / (3 * ei)) if np.isfinite(ei) and ei > 0 else np.nan
        out[f"P_edgeon_x3err_{lab}"] = float(np.mean(pr3))
        out[f"sigma_from_90_{lab}"] = float(abs(90 - inc) / ei) if ei > 0 else np.nan
        tc = t_of_f(fc % (2 * np.pi), es, Ps, Tps)
        # roll the nominal conjunction forward to 2027 for each draw (same cycle count as the nominal)
        tc0 = float(np.median(tc))
        k0 = np.ceil((t27a - tc0) / P)
        dates = []
        for k in range(int(k0), int(k0) + 400):
            tn = tc0 + k * P
            if tn > t27b: break
            td = tc + k * Ps; sig = float(np.std(td)); tm = float(np.median(td))
            tt = Time(tm, format="jd")
            sun = get_sun(tt); star = SkyCoord(ra * u.deg, dec * u.deg)
            sep = float(star.separation(SkyCoord(sun.ra, sun.dec)).deg)
            dates.append(f"{tt.iso[:10]} ±{sig:.1f} d (Sun {sep:.0f}°{'' if sep > SUN_LIM else ', not visible'})")
        out[f"conj{lab}_2027"] = "; ".join(dates) if dates else "none in 2027"
        out[f"SL_amp_ppm_{lab}"] = float(np.median(amp) * 1e6)
        out[f"SL_dur_h_{lab}"] = float(np.median(dur))
        out[f"P_edgeon_{lab}"] = float(pr.mean()) if np.ndim(pr) else pr
    beta = float(SkyCoord(ra * u.deg, dec * u.deg).transform_to(GeocentricTrueEcliptic()).lat.deg)
    out["ecl_lat"] = beta
    out["cheops_ok"] = bool(GMIN <= Gm <= GMAX and abs(beta) < BETA_LIM)
    rows.append(out)

T = pd.DataFrame(rows)
T["P_edgeon_max"] = T[["P_edgeon_A", "P_edgeon_B"]].max(axis=1)
T["P_edgeon_x3err_max"] = T[["P_edgeon_x3err_A", "P_edgeon_x3err_B"]].max(axis=1)
T["rv_resolved"] = T.solution_type.str.contains("Spectro|SB1", regex=True)
T.to_csv(f"{OUT}/cheops_predictions.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 60)
print(T[["source_id", "G", "ecl_lat", "cheops_ok", "inc", "inc_err", "sigma_from_90_A", "A_ell_ppm_peri", "A_refl_star_ppm",
         "SL_amp_ppm_A", "SL_dur_h_A", "P_edgeon_max", "P_edgeon_x3err_max", "conjA_2027"]].sort_values(["cheops_ok", "P_edgeon_x3err_max"], ascending=False).to_string())
