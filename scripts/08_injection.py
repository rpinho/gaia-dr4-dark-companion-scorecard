"""Long-period injection-recovery control for T2 (referee R1 issue 1).
Hosts: 8 GAMS sources with a short catalogue period (P < 400 d) and >= 60 transits. For each host its own catalogue
orbit is fitted out of the real epoch astrometry (keeping the real noise, scan angles and visit structure), and a
synthetic orbit is injected at P = 1700, 2200, 2800, 3500 d (e = 0.3, random orientation and phase), scaled so the
orbit alone gives delta-chi2 = 500 or 3000 under the fitted noise model. Each injected data set is run through T2
with the frozen rules (R1) and the amended rules (A4+A4.1+A5, R3), with the injected elements as the 'catalogue'.
A true orbit should pass, so the T2 failure rate here is a false-negative rate at long periods.
Writes out/injection.csv."""
import os, sys, importlib.util, numpy as np, pandas as pd
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import battery as B
spec = importlib.util.spec_from_file_location("run04", os.path.join(os.path.dirname(os.path.abspath(__file__)), "04_run.py"))
R = importlib.util.module_from_spec(spec); spec.loader.exec_module(R)
OUT = f"{B.W}/out"
PS = (1700.0, 2200.0, 2800.0, 3500.0); D2S = (500.0, 3000.0)

def hosts():
    ps = pd.read_csv(f"{OUT}/R1_before_A1fix/per_source.csv", dtype={"source_id": str})
    h = ps[(ps.orbit_src == "GAMS (main NSS)") & (ps.P < 400) & (ps.n_transits >= 60)].sort_values("source_id")
    return list(h.source_id[:8])

def job(args):
    sid, Pi, d2, seed = args
    T = R.load_tables(); o = R.pick_orbit(sid, T)
    d = B.load_transits(sid)
    X5 = B.design5(d, R.J2017_5)
    X9 = B.design9(d, X5, o["P"], o["e"], o["tp_rel"] + R.J2017_5)
    b, *_ = np.linalg.lstsq(X9 / d["sig"][:, None], d["w"] / d["sig"], rcond=None)
    resid = d["w"] - X9 @ b
    rng = np.random.default_rng(seed)
    inc = np.degrees(np.arccos(rng.uniform(-1, 1))); om, Om = rng.uniform(0, 360, 2); tp = rng.uniform(0, Pi)
    A, Bt, F, G = B.thiele_innes(1.0, inc, om, Om)
    X, Y = B.kepler_XY(d["t"], Pi, 0.3, tp)
    s, c = np.sin(d["psi"]), np.cos(d["psi"])
    orb1 = s * (Bt * X + G * Y) + c * (A * X + F * Y)  # a0 = 1 mas
    sj, tau = B.fit_noise(d, resid)
    Wt = B.whitener(d, sj, tau); X5w = Wt @ X5; Q5, _ = np.linalg.qr(X5w)
    ow = Wt @ orb1; ow -= Q5 @ (Q5.T @ ow)
    a0 = np.sqrt(d2 / float(ow @ ow))
    di = dict(d); di["w"] = X5 @ b[:5] + resid + a0 * orb1
    cat = dict(P=Pi, e=0.3, tp=tp, t_ref=R.J2017_5)
    rows = []
    for rule, kw in (("R1 frozen", {}), ("R3 amended", dict(amend=True, a5=True))):
        t = B.t2_refit(di, cat, **kw)
        rows.append(dict(host=sid, P_inj=Pi, dchi2_inj=d2, a0_inj=a0, rule=rule, t2=t["t2"], unique_ok=t["unique_ok"],
                         boot_stable=t["boot_stable"], p_noise=t["p_noise"], reason=t.get("t2_reason", "")))
    return rows

if __name__ == "__main__":
    H = hosts(); print("hosts:", H)
    jobs = [(h, P, d2, 1000 * i + 10 * j + k) for i, h in enumerate(H) for j, P in enumerate(PS) for k, d2 in enumerate(D2S)]
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 8) as p:
        res = [r for rr in p.map(job, jobs) for r in rr]
    df = pd.DataFrame(res); df.to_csv(f"{OUT}/injection.csv", index=False)
    print(df.groupby(["rule", "P_inj", "dchi2_inj"]).t2.apply(lambda x: f"{(x == 'PASS').sum()}/{len(x)}").unstack().to_string())
    print(df.groupby("rule").t2.apply(lambda x: f"{(x == 'PASS').sum()}/{len(x)} pass").to_string())
