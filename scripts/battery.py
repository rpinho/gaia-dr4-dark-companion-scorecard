"""Test battery for Gaia DR4 dark-companion claims, implementing CRITERIA_FROZEN.md (T1-T6 + verdict)."""
import os
import numpy as np, pandas as pd
from scipy.linalg import cholesky, solve_triangular

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = f"{W}/data"; C = f"{D}/epoch_cache"
NS_PER_DAY = 86400e9
YR = 365.25
RNG_SEED = 20261211

# ---------------------------------------------------------------- epoch astrometry
def _tup(v):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return np.array([])
    s = str(v).strip()
    if s.startswith("(") or s.startswith("["):
        s = s[1:-1]
    out = []
    for p in s.split(","):
        p = p.strip().lower()
        out.append(1.0 if p == "true" else 0.0 if p == "false" else (np.nan if p in ("", "nan", "none", "null") else float(p)))
    return np.asarray(out, float)

def load_transits(sid):
    p = f"{C}/astro_{sid}.csv"
    if not os.path.exists(p) or os.path.getsize(p) < 100:
        return None
    df = pd.read_csv(p)
    T, PSI, PF, Wm, S = [], [], [], [], []
    for _, r in df.iterrows():
        t = _tup(r["obs_time_tcb"]); psi = _tup(r["scan_pos_angle"]); w = _tup(r["centroid_pos_al"])
        e = _tup(r["centroid_pos_error_al"]); u = _tup(r["used_by_agis_al"])
        n = min(map(len, (t, psi, w, e, u)))
        if n == 0:
            continue
        t, psi, w, e, u = t[:n], psi[:n], w[:n], e[:n], u[:n]
        ok = (u > 0.5) & np.isfinite(t) & np.isfinite(psi) & np.isfinite(w) & np.isfinite(e) & (e > 0)
        if not ok.any():
            continue
        wt = 1 / e[ok] ** 2
        bary = r.get("obs_time_bary_corr", 0.0)
        bary = 0.0 if pd.isna(bary) else float(bary)
        T.append((np.average(t[ok], weights=wt) + bary) / NS_PER_DAY)  # days since J2010.0 (TCB)
        pr = np.deg2rad(psi[ok])
        PSI.append(np.arctan2(np.average(np.sin(pr), weights=wt), np.average(np.cos(pr), weights=wt)))
        PF.append(float(r["parallax_factor_al"])); Wm.append(np.average(w[ok], weights=wt)); S.append(1 / np.sqrt(wt.sum()))
    if len(T) == 0:
        return None
    o = np.argsort(T)
    d = {k: np.asarray(v)[o] for k, v in zip("t psi pf w sig".split(), (T, PSI, PF, Wm, S))}
    # visits: transit groups separated by gaps < 1.5 d
    vid = np.concatenate([[0], np.cumsum(np.diff(d["t"]) >= 1.5)])
    d["visit"] = vid
    return d

def kepler_XY(t, P, e, tp):
    M = 2 * np.pi * (t - tp) / P
    E = M + e * np.sin(M)
    for _ in range(30):
        dE = (E - e * np.sin(E) - M) / (1 - e * np.cos(E)); E -= dE
        if np.max(np.abs(dE)) < 1e-11:
            break
    return np.cos(E) - e, np.sqrt(1 - e * e) * np.sin(E)

def design5(d, t_ref):
    s, c = np.sin(d["psi"]), np.cos(d["psi"]); dt = (d["t"] - t_ref) / YR
    return np.column_stack([s, c, d["pf"], s * dt, c * dt])

def design9(d, X5, P, e, tp):
    s, c = np.sin(d["psi"]), np.cos(d["psi"]); X, Y = kepler_XY(d["t"], P, e, tp)
    return np.column_stack([X5, s * X, s * Y, c * X, c * Y])  # B, G, A, F

def gls_resid(Xw, yw):
    b, *_ = np.linalg.lstsq(Xw, yw, rcond=None)
    return yw - Xw @ b, b

def fit_noise(d, r):
    """ML jitter s and per-visit correlated term tau from residuals r (mas)."""
    sig2 = d["sig"] ** 2; vis = d["visit"]; blocks = [np.where(vis == v)[0] for v in np.unique(vis)]
    best = (-np.inf, 0, 0)
    for s in np.concatenate([[0], np.geomspace(0.005, 5, 40)]):
        for tau in np.concatenate([[0], np.geomspace(0.005, 5, 40)]):
            ll = 0.0
            for b in blocks:
                Cb = np.diag(sig2[b] + s * s) + tau * tau
                sgn, ld = np.linalg.slogdet(Cb)
                ll += -0.5 * (ld + r[b] @ np.linalg.solve(Cb, r[b]))
            if ll > best[0]:
                best = (ll, s, tau)
    return best[1], best[2]

def whitener(d, s, tau):
    vis = d["visit"]; n = len(vis); Wt = np.zeros((n, n))
    for v in np.unique(vis):
        b = np.where(vis == v)[0]
        Cb = np.diag(d["sig"][b] ** 2 + s * s) + tau * tau
        L = cholesky(Cb, lower=True)
        Wt[np.ix_(b, b)] = solve_triangular(L, np.eye(len(b)), lower=True)
    return Wt

E_GRID = (0.0, 0.3, 0.6, 0.85)
N_PH = 6

def combos(P, extra=None):
    out = [(0.0, 0.0)]
    for e in E_GRID[1:]:
        for k in range(N_PH):
            out.append((e, k / N_PH * P))
    if extra is not None:
        out.append(extra)
    return out

def dchi2_at(d, X5w, Q5, Wt, Yw, P, t0, extra=None):
    """max over (e, phase) of GLS delta-chi2 (12p vs 5p) for each column of Yw. Returns array (ncols,)."""
    best = None
    base = np.sum((Q5.T @ Yw) ** 2, axis=0)
    s, c = np.sin(d["psi"]), np.cos(d["psi"])
    for e, ph in combos(P, extra):
        X, Y = kepler_XY(d["t"], P, e, t0 + ph)
        Xo = Wt @ np.column_stack([s * X, s * Y, c * X, c * Y])
        Q, _ = np.linalg.qr(np.column_stack([X5w, Xo]))
        v = np.sum((Q.T @ Yw) ** 2, axis=0) - base
        best = v if best is None else np.maximum(best, v)
    return best

E_FINE = (0.0, 0.15, 0.3, 0.45, 0.6, 0.75, 0.85, 0.92)
N_PH_FINE = 12

def dchi2_one(d, X5w, base, Wt, yw, P, e, tp):
    s, c = np.sin(d["psi"]), np.cos(d["psi"])
    X, Y = kepler_XY(d["t"], P, e, tp)
    Q, _ = np.linalg.qr(np.column_stack([X5w, Wt @ np.column_stack([s * X, s * Y, c * X, c * Y])]))
    return float(np.sum((Q.T @ yw) ** 2) - base)

def dchi2_refined(d, X5w, Q5, Wt, yw, P, start=None):
    """A5: delta-chi2 maximised over (e, T_p) at fixed P: 8x12 start grid (+ optional start), then Nelder-Mead."""
    from scipy.optimize import minimize
    base = float(np.sum((Q5.T @ yw) ** 2))
    cands = [(0.0, 0.0)] + [(e, k / N_PH_FINE * P) for e in E_FINE[1:] for k in range(N_PH_FINE)]
    if start is not None:
        cands.append(start)
    vals = [dchi2_one(d, X5w, base, Wt, yw, P, e, tp) for e, tp in cands]
    best = max(vals); order = np.argsort(vals)[::-1][:2]
    for j in order:
        e0, tp0 = cands[j]
        fun = lambda x: -dchi2_one(d, X5w, base, Wt, yw, P, min(max(x[0], 0.0), 0.97), x[1] * P)
        r = minimize(fun, [e0, tp0 / P], method="Nelder-Mead", options=dict(xatol=1e-3, fatol=0.05, maxiter=80))
        best = max(best, -r.fun)
    return best

def t2_refit(d, cat, n_trials=200, n_boot=100, seed=RNG_SEED, amend=False, a5=False):
    """cat: dict P, e, tp (days since J2010 TCB), t_ref (days since J2010). Returns dict of T2 results."""
    rng = np.random.default_rng(seed)
    n = len(d["t"]); out = {"n_transits": n, "n_visits": int(d["visit"].max() + 1)}
    if n < 20:
        out["t2"] = "N/A"; out["t2_reason"] = "fewer than 20 transits"; return out
    X5 = design5(d, cat["t_ref"])
    P0 = cat["P"]
    e0 = cat["e"] if np.isfinite(cat["e"]) else 0.0
    tp0 = cat["tp"] if np.isfinite(cat["tp"]) else 0.0
    X9 = design9(d, X5, P0, e0, tp0)
    b, *_ = np.linalg.lstsq(X9 / d["sig"][:, None], d["w"] / d["sig"], rcond=None)
    r12 = d["w"] - X9 @ b
    s, tau = fit_noise(d, r12)
    out.update(jitter_s=s, visit_tau=tau)
    Wt = whitener(d, s, tau)
    X5w = Wt @ X5; yw = Wt @ d["w"]
    Q5, _ = np.linalg.qr(X5w)
    # residuals of the 5p model (in data space), visit sign flips
    b5, *_ = np.linalg.lstsq(X5w, yw, rcond=None); r5 = d["w"] - X5 @ b5
    vis = d["visit"]; nv = vis.max() + 1
    flips = rng.choice([-1.0, 1.0], size=(nv, n_trials))
    Ytr = (X5 @ b5)[:, None] + r5[:, None] * flips[vis]
    Yall = np.column_stack([yw, Wt @ Ytr])
    grid = np.geomspace(10, 4000, 800)
    t0 = 0.0
    pg = np.array([dchi2_at(d, X5w, Q5, Wt, Yall, P, t0) for P in grid])  # (800, 1+ntr)
    near = np.abs(grid / P0 - 1) < 0.10
    # observed statistic near catalogue P also evaluated exactly at P0 (grid may miss narrow window)
    d_at_P0 = dchi2_at(d, X5w, Q5, Wt, yw[:, None], P0, t0, extra=(e0, tp0))[0]
    D_near = max(pg[near, 0].max() if near.any() else -np.inf, d_at_P0)
    trials_max = pg[:, 1:].max(axis=0)
    p = (1 + np.sum(trials_max >= D_near)) / (n_trials + 1)
    gbest = grid[np.argmax(pg[:, 0])]; gmax = pg[:, 0].max()
    far = ~near
    D_far = pg[far, 0].max() if far.any() else -np.inf
    span = d["t"].max() - d["t"].min()
    tol = 0.20 if P0 > 1500 else 0.10
    if a5:  # A5: refined (e, T_p) profile on an extended grid; same window as the bootstrap; A4.1 peak/dip logic
        top = max(4000.0, 1.5 * P0, 2.0 * span)
        rgrid = np.geomspace(10, top, int(round(800 * np.log(top / 10) / np.log(400))))
        o = np.array([dchi2_refined(d, X5w, Q5, Wt, yw, P) for P in rgrid])
        d0 = dchi2_refined(d, X5w, Q5, Wt, yw, P0, start=(e0, tp0))
        rnear = np.abs(rgrid / P0 - 1) < tol
        D_near_r = max(o[rnear].max() if rnear.any() else -np.inf, d0)
        ic = int(np.argmax(np.where(rnear, o, -np.inf))) if rnear.any() else int(np.argmin(np.abs(rgrid - P0)))
        unique_fail = False; best_comp = -np.inf
        for k in np.where(~rnear)[0]:
            if not (0 < k < len(o) - 1 and o[k] >= o[k - 1] and o[k] >= o[k + 1]):
                continue
            if o[k] < D_near_r - 10:
                continue
            lo, hi = sorted((ic, k)); dip = min(D_near_r, o[k]) - o[lo:hi + 1].min()
            if dip > 10 and o[k] > best_comp:
                unique_fail = True; best_comp = o[k]; gbest = rgrid[k]
        out["D_near_refined"] = D_near_r; out["D_comp_refined"] = best_comp
        out["_refined"] = (rgrid, o)
    elif amend:  # A4(i)+A4.1: a separate local maximum outside +-10% within 10 of the catalogue peak, divided from it
        # by a dip of more than 10 in delta-chi2 (a ridge continuing the catalogue peak is not a competing solution)
        o = pg[:, 0]; ic = int(np.argmax(np.where(near, o, -np.inf))) if near.any() else int(np.argmin(np.abs(grid - P0)))
        unique_fail = False; best_comp = -np.inf
        for k in np.where(far)[0]:
            if not (0 < k < len(o) - 1 and o[k] >= o[k - 1] and o[k] >= o[k + 1]):
                continue
            if o[k] < D_near - 10:
                continue
            lo, hi = sorted((ic, k)); dip = min(D_near, o[k]) - o[lo:hi + 1].min()
            if dip > 10 and o[k] > best_comp:
                unique_fail = True; best_comp = o[k]; gbest = grid[k]
    else:
        unique_fail = (abs(gbest / P0 - 1) >= 0.10) and (gmax > D_near + 10)
    out["D_far"] = D_far
    out.update(D_obs=D_near, p_noise=p, trials_max_p50=float(np.median(trials_max)),
               trials_max_p99=float(np.quantile(trials_max, 0.99)), P_global=gbest, D_global=gmax,
               unique_ok=not unique_fail)
    # visit block bootstrap with local re-optimisation (hill climb on a fine grid in [0.5,2] P0)
    fine = np.geomspace(0.5 * P0, 2 * P0, 61); i0 = 30
    if a5:
        n_boot = 1000
    vids = np.unique(vis); blocks = [np.where(vis == v)[0] for v in vids]
    stable = 0
    for k in range(n_boot):
        pick = rng.integers(0, len(blocks), len(blocks))
        idx = np.concatenate([blocks[j] for j in pick])
        db = {kk: d[kk][idx] for kk in ("t", "psi", "pf", "w", "sig")}
        db["visit"] = np.concatenate([np.full(len(blocks[j]), m) for m, j in enumerate(pick)])
        Wb = whitener(db, s, tau)
        X5b = Wb @ design5(db, cat["t_ref"]); Q5b, _ = np.linalg.qr(X5b); yb = (Wb @ db["w"])[:, None]
        f = lambda i: dchi2_at(db, X5b, Q5b, Wb, yb, fine[i], t0, extra=(e0, tp0))[0]
        if amend or a5:  # A4(ii): global best over the fine grid in [0.5, 2] P0
            vals = [f(j) for j in range(len(fine))]; i = int(np.argmax(vals))
        else:
            i = i0; cur = f(i)
            while True:
                cand = [(f(j), j) for j in (i - 1, i + 1) if 0 <= j < len(fine)]
                v, j = max(cand)
                if v > cur:
                    i, cur = j, v
                else:
                    break
        if abs(fine[i] / P0 - 1) < tol:
            stable += 1
    out["boot_stable"] = stable / n_boot
    out["boot_n"] = n_boot; out["boot_se"] = float(np.sqrt(max(stable / n_boot * (1 - stable / n_boot), 1e-12) / n_boot))
    # refit a0 at catalogue elements (GLS)
    X9w = Wt @ X9; bb, *_ = np.linalg.lstsq(X9w, yw, rcond=None)
    B, G, A, F = bb[5:9]
    u = 0.5 * (A * A + B * B + F * F + G * G); v = A * G - B * F
    out["a0_refit"] = float(np.sqrt(u + np.sqrt(max(0, u * u - v * v))))
    out["n_cycles"] = span / P0
    ok = (p < 0.01) and (not unique_fail) and (out["boot_stable"] >= 0.90)
    out["t2"] = "PASS" if ok else "FAIL"
    reasons = []
    if p >= 0.01: reasons.append(f"noise test p={p:.3f}")
    if unique_fail: reasons.append(f"not unique (best {gbest:.1f} d)")
    if out["boot_stable"] < 0.90: reasons.append(f"bootstrap stable {out['boot_stable']:.2f}")
    out["t2_reason"] = "; ".join(reasons)
    out["_periodogram"] = (grid, pg[:, 0], trials_max)
    return out

# ---------------------------------------------------------------- RVs
def load_rvs(sid):
    p = f"{C}/rv_{sid}.csv"
    if not os.path.exists(p) or os.path.getsize(p) < 100:
        return None
    df = pd.read_csv(p)
    if "rv_validity_flag" in df:
        df = df[df.rv_validity_flag.astype(str).str.lower().isin(["true", "1", "1.0"])]
    df = df.dropna(subset=["radial_velocity", "radial_velocity_error", "obs_time_rv"])
    if len(df) == 0:
        return None
    return df

def rv_time_days_j2010(x):
    x = np.asarray(x, float)
    # obs_time_rv: detect units (ns since J2010 vs days)
    if np.nanmedian(np.abs(x)) > 1e12:
        return x / NS_PER_DAY
    if np.nanmedian(x) > 2.4e6:  # JD/BJD
        return x - 2455197.5
    return x  # assume days since J2010

def rv_model_shape(t, P, e, tp, om):
    X, Y = kepler_XY(t, P, e, tp)
    E = np.arctan2(Y / np.sqrt(1 - e * e), X + e)
    nu = 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2))
    return np.cos(nu + om) + e * np.cos(om)

def k_dark(a0_mas, plx_mas, P, e, inc_deg):
    a1_au = a0_mas / plx_mas
    return 2 * np.pi * a1_au * np.sin(np.deg2rad(inc_deg)) / (P * np.sqrt(1 - e * e)) * 1.495978707e8 / 86400.0

# ---------------------------------------------------------------- masses
def solve_m2(F, M1):
    """M2^3/(M1+M2)^2 = F (vectorised bisection)."""
    lo = np.zeros_like(F); hi = np.full_like(F, 500.0)
    for _ in range(80):
        m = 0.5 * (lo + hi); f = m ** 3 / (M1 + m) ** 2 - F
        hi = np.where(f > 0, m, hi); lo = np.where(f > 0, lo, m)
    return 0.5 * (lo + hi)

def split_normal(rng, mu, lo, hi, n):
    z = rng.standard_normal(n)
    sl = max(mu - lo, 1e-3) if np.isfinite(lo) else 0.1 * mu
    sh = max(hi - mu, 1e-3) if np.isfinite(hi) else 0.1 * mu
    return np.where(z < 0, mu + z * sl, mu + z * sh)

TYPE_EDGE = {"WD": None, "UMWD": 0.9, "WD/NS": 1.2, "NS": 1.38, "NS/BH": 2.3, "BH": 3.0, "DC": None}

def type_check(ctype, p05, p50):
    if ctype == "WD":
        return ("secure" if p50 <= 1.38 else "not supported"), ("consistent" if p50 <= 1.38 else "no")
    if ctype == "UMWD":
        sec = p05 >= 0.9 and p50 <= 1.38; con = p50 >= 0.9 and p50 <= 1.38
        return ("secure" if sec else "consistent" if con else "not supported"), ("consistent" if con else "no")
    if ctype == "DC" or ctype not in TYPE_EDGE:
        return "n/a (darkness only)", "n/a"
    edge = TYPE_EDGE[ctype]
    return ("secure" if p05 >= edge else "consistent" if p50 >= edge else "not supported"), ("consistent" if p50 >= edge else "no")

# ---------------------------------------------------------------- MS light
_mam = None
def ms_MG(mass):
    global _mam
    if _mam is None:
        m = pd.read_csv(f"{D}/mamajek_ms_clean.csv")
        m = m[["Msun", "M_G"]].apply(pd.to_numeric, errors="coerce").dropna().sort_values("Msun")
        _mam = (m.Msun.values, m.M_G.values)
    ms, mg = _mam
    mass = np.clip(mass, ms.min(), ms.max())  # above table max -> table max (conservative: fainter)
    return np.interp(mass, ms, mg)

def lum_fractions(MG1, M2):
    f1 = 10 ** (-0.4 * MG1)
    fs = 10 ** (-0.4 * ms_MG(M2)); fp = 2 * 10 ** (-0.4 * ms_MG(M2 / 2))
    return fs / (f1 + fs), fp / (f1 + fp)

# ---------------------------------------------------------------- PMa prediction
def thiele_innes(a, inc, om, Om):
    i, w, W_ = np.deg2rad([inc, om, Om])
    A = a * (np.cos(w) * np.cos(W_) - np.sin(w) * np.sin(W_) * np.cos(i))
    B = a * (np.cos(w) * np.sin(W_) + np.sin(w) * np.cos(W_) * np.cos(i))
    F = -a * (np.sin(w) * np.cos(W_) + np.cos(w) * np.sin(W_) * np.cos(i))
    G = -a * (np.sin(w) * np.sin(W_) - np.cos(w) * np.cos(W_) * np.cos(i))
    return A, B, F, G

def orbit_offset(t_yr, P_d, e, tp_yr, A, B, F, G):
    X, Y = kepler_XY(np.asarray(t_yr) * YR, P_d, e, tp_yr * YR)
    return B * X + G * Y, A * X + F * Y  # (dra*, ddec) mas

def pma_pred(P_d, e, tp_yr, A, B, F, G):
    tw = np.linspace(2014.6, 2017.4, 200)
    xa, xd = orbit_offset(tw, P_d, e, tp_yr, A, B, F, G)
    mua = np.polyfit(tw - 2016.0, xa, 1)[0]; mud = np.polyfit(tw - 2016.0, xd, 1)[0]
    a16, d16 = orbit_offset(np.array([2016.0]), P_d, e, tp_yr, A, B, F, G)
    th = np.linspace(1989.85, 1993.21, 100)
    ah, dh = orbit_offset(th, P_d, e, tp_yr, A, B, F, G)
    hga = (a16[0] - ah.mean()) / 24.75; hgd = (d16[0] - dh.mean()) / 24.75
    return mua - hga, mud - hgd
