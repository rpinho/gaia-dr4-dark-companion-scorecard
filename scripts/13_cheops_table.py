"""Ranked CHEOPS target table (markdown + csv) from out/cheops_predictions.csv and the TESS checks."""
import pandas as pd, numpy as np
T = pd.read_csv("out/cheops_predictions.csv", dtype={"source_id": str})
tc = pd.read_csv("out/tess_check.csv", dtype={"source_id": str})
tb = pd.read_csv("out/tess_box_search.csv", dtype={"source_id": str})
T = T.merge(tc[["source_id", "tess_sectors", "rms_2h_ppm", "ls_peak_d", "ls_power"]], on="source_id", how="left")
T = T.merge(tb[["source_id", "box_search"]], on="source_id", how="left")
def fap(s):
    if not isinstance(s, str): return np.nan
    import re; v = [float(x) for x in re.findall(r"FAP ([0-9.]+)", s)]; return min(v) if v else np.nan
T["tess_min_fap"] = T.box_search.map(fap)
def tess_txt(r):
    if not isinstance(r.tess_sectors, str) or r.tess_sectors == "none":
        return "no TESS light curve" if r.cheops_ok or r.P_edgeon_x3err_max > 1e-3 else "not checked"
    t = f"S{r.tess_sectors}; 2-h rms {r.rms_2h_ppm:.0f} ppm"
    if np.isfinite(r.tess_min_fap): t += f"; past conjunction covered, no excess (FAP ≥ {r.tess_min_fap:.2f})"
    else: t += "; no past conjunction covered"
    return t
T["tess"] = T.apply(tess_txt, axis=1)
T = T.sort_values(["cheops_ok", "P_edgeon_x3err_max", "G"], ascending=[False, False, True]).reset_index(drop=True)
T.insert(0, "rank", range(1, len(T) + 1))
T.to_csv("out/cheops_targets_ranked.csv", index=False)
def pe(x):
    return "< 1e-6" if x < 1e-6 else f"{x:.1e}"
L = ["| # | Gaia DR4 source | Claim(s) | G | β (°) | In CHEOPS limits | P (d) | e | i (°) | σ from 90° | P(edge-on), formal / ×3 errors | A_ell peri (ppm) | A_refl, if star (ppm) | Self-lensing peak (ppm) / duration (h) | 2027 conjunctions (A = lensing if RV convention holds) | TESS |",
     "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
for _, r in T.iterrows():
    conj = f"A: {r.conjA_2027}<br>B: {r.conjB_2027}"
    L.append(f"| {r['rank']} | {r.source_id} | {r.claims} ({r.finding}) | {r.G:.1f} | {r.ecl_lat:.0f} | {'yes' if r.cheops_ok else 'no (' + ('G' if not 6 <= r.G <= 13 else '') + (' β' if abs(r.ecl_lat) >= 65 else '') + ')'} | "
             f"{r.P:.0f} | {r.e:.2f} | {r.inc:.1f} ± {r.inc_err:.1f} | {r.sigma_from_90_A:.0f} | {pe(r.P_edgeon_max)} / {pe(r.P_edgeon_x3err_max)} | "
             f"{r.A_ell_ppm_peri:.2f} | {r.A_refl_star_ppm:.1f} | {r.SL_amp_ppm_A:.0f} / {r.SL_dur_h_A:.0f} | {conj} | {r.tess} |")
open("out/cheops_targets_ranked.md", "w").write("\n".join(L) + "\n")
print(T[["rank", "source_id", "G", "cheops_ok", "P_edgeon_x3err_max", "tess"]].head(16).to_string())
