"""Checks on the integrated sweet-spot module and its saved results. Run after integrated_sweetspot.py."""
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

import optimise as o
import paper_analyses as pa
import integrated_sweetspot as I

D = Path(__file__).resolve().parent / "outputs" / "sweetspot"
R = json.load(open(D / "sweetspot_results.json")); G = pd.read_csv(D / "sweetspot_grid.csv")
MC = pd.read_csv(D / "sweetspot_monte_carlo.csv")
ok = []


def check(name, cond):
    assert cond, name
    ok.append(name)


base = o.solve(pa.build_case(learning=True, demand=True))
check("national LP reproduces the completed learning optimum", abs(base["total_cost_beur"] - 42.7772) < 1e-3)
r0 = I.evaluate(0, 0, 0, rules=False, salmon=False, a=I.variant(kelp_area_cap_km2=None))
check("extension with nothing switched on reproduces the national LP", abs(r0["lp_energy_beur"] - base["total_cost_beur"]) < 1e-6)
ss = I.evaluate(36, 3000, 1, keep=True)
s = ss["_s"]; u = s["end_use_twh"]; d = s["demand_twh"]
check("ledger: net = supplier - credits", abs(ss["net_beur"] - (ss["supplier_beur"] - ss["salmon_margin_beur"] - ss["cascade_credit_beur"] - ss["seabass_credit_beur"])) < 1e-9)
check("ledger: system = net + vehicle premia", abs(ss["system_beur"] - ss["net_beur"] - ss["vehicle_premia_beur"]) < 1e-9)
check("ledger: supplier components", abs(ss["supplier_beur"] - (ss["lp_energy_beur"] + ss["smr_fixed_beur"] + ss["ers_infra_beur"] + ss["rail_infra_beur"] + ss["drones_net_beur"] + ss["rail_nonenergy_beur"])) < 1e-9)
check("catenary off-wire share 20%", abs(u.get("hdv|ers_off", 0) - 0.25 * u.get("hdv|ers_wire", 0)) < 1e-6)
check("catenary service within coverage", ss["ers_service_twh"] <= I.ers_coverage(3000) * d["hdv"] + 1e-6)
liq = u.get("hdv|liq", 0) + u.get("hdv|ed95", 0) + ss["ers_service_twh"]
check("liquid-capable rule", liq >= 0.5 * (d["hdv"] - ss["rail_service_twh"]) - 1e-6)
check("no methane end use under design rules", all(u.get(k, 0) < 1e-6 for k in ("hdv|lng", "offroad|cng", "shipping|lng")))
check("off-road on drop-in only", abs(u.get("offroad|liq", 0) - d["offroad"]) < 1e-6)
check("heavy-road demand balance", abs(sum(v for k, v in u.items() if k.startswith("hdv|")) - d["hdv"]) < 1e-6)
fl = I.smr_hub_flows()
check("SMR heat within hub capacity", ss["smr_heat_twh"] <= 36 * fl["htl_twh"] + 1e-9)
check("SMR electricity within hub capacity", ss["smr_el_twh"] <= 36 * fl["el_twh"] + 1e-9)
check("hub electricity arithmetic", abs(fl["el_twh"] - 128 * 0.393 * 0.9 * 8.76 / 1000) < 1e-12)
check("kelp throughput supports the hubs", ss["kelp_dry_mt"] * 1e6 >= 36 * 200000 - 1)
check("kelp area ceiling", ss["kelp_km2"] <= 20000 + 1e-6)
check("salmon within market tranches", ss["salmon_kt"] <= 100 + 1e-9)
seg = ss["_seg"]
check("segment emissions sum to system total", abs(sum(v["lowcarbon_mt"] for v in seg.values()) - ss["lifecycle_mt"]) < 1e-6)
check("segment fossil sums to comparator", abs(sum(v["fossil_mt"] for v in seg.values()) - ss["fossil_lifecycle_mt"]) < 1e-6)
check("avoided = fossil - low carbon", abs(ss["avoided_mt"] - (ss["fossil_lifecycle_mt"] - ss["lifecycle_mt"])) < 1e-9)
check("factor range brackets central", ss["lifecycle_low_mt"] <= ss["lifecycle_mt"] <= ss["lifecycle_high_mt"])
dr = ss["_drones"]
B, c = dr["saturation_benefit_eur_km2"], dr["unit_cost_eur_yr"]
check("drone first-order condition", abs(B * math.exp(-dr["per_km2"]) - c) / c < 1e-9)
# learning curve: cumulative capex of n units
ann, cap = I.smr_fixed_beur(36)
check("SMR learning-curve capital", abs(cap - sum(12000 * i ** math.log2(0.9) for i in range(1, 37)) * 55e3 / 1e9) < 1e-9)
c0 = G[G.case == "central"]
best = c0.loc[c0.system_beur.idxmin()]
so = R["summary"]["central"]["system_optimum"]
check("reported optimum is the grid minimum", best.smr_hubs == so["smr_hubs"] and best.ers_km == so["ers_km"] and best.rail_tranche == so["rail_tranche"])
check("saved optimum reproduces", abs(ss["system_beur"] - so["system_beur"]) < 1e-6)
check("grid complete", len(c0) == len(I.N_GRID) * len(I.K_GRID) * len(I.R_GRID))
reg = [col for col in MC.columns if col.endswith("_regret_beur")]
check("Monte Carlo regrets non-negative and zero for the winner", (MC[reg].values >= -1e-9).all() and (MC[reg].min(axis=1).abs() < 1e-9).all())
check("Monte Carlo size", len(MC) == 500)
# kelp-yield stress test and rule decomposition (sweetspot_extensions.py)
Y = pd.read_csv(D / "yield_sensitivity.csv")
check("catenary and rail optimum invariant to kelp yield", (Y.opt_ers_km == 3000).all() and (Y.opt_rail == 1).all())
check("yield 20 reproduces the central optimum", abs(Y[Y.yield_t_ha == 20].opt_system_beur.iloc[0] - so["system_beur"]) < 1e-6)
check("optimum below the October 2026 comparator at every yield", (Y.opt_system_beur < Y.fossil_oct2026_beur).all())
check("cost falls monotonically with yield", (np.diff(Y.opt_supplier_beur.values) < 0).all())
YA = pd.read_csv(D / "yield_sensitivity_atlantic_only.csv")
check("Atlantic-only variant uses no Canary or Mediterranean area", (YA.opt_kelp_canary_km2 + YA.opt_kelp_med_km2 < 1e-6).all())
check("warm basins enter only at the lowest Atlantic yield", list(Y[Y.opt_kelp_canary_km2 + Y.opt_kelp_med_km2 > 1].yield_t_ha) == [5.4])
check("zone areas sum to total kelp area", (abs(Y.opt_kelp_atlantic_km2 + Y.opt_kelp_canary_km2 + Y.opt_kelp_med_km2 - Y.opt_kelp_km2) < 1e-6).all())
check("Atlantic-only optimum below the October 2026 comparator at every yield", (YA.opt_system_beur < YA.fossil_oct2026_beur).all())
check("Atlantic-only identical where warm basins are not chosen", (abs(YA[YA.yield_t_ha > 5.4].opt_system_beur.values - Y[Y.yield_t_ha > 5.4].opt_system_beur.values) < 1e-6).all())
X = json.load(open(D / "sweetspot_extensions.json"))
check("both-rule optimum equals central optimum", abs(X["rules"]["both_rules"]["opt_system_beur"] - so["system_beur"]) < 1e-6)
check("open-rule reference equals open least cost", abs(X["rules"]["open"]["no_additions_system_beur"] - R["detail"]["open_least_cost_rules_off"]["system_beur"]) < 1e-6)
# integrated transition (transition_integrated.py)
T = pd.read_csv(D / "transition_integrated.csv")
for case, df in T.groupby("case"):
    check(f"transition {case}: fossil within cap", (df.fossil_twh <= df.fossil_cap_twh + 1e-6).all())
    check(f"transition {case}: zero fossil in 2041", abs(df[df.year == 2041].fossil_twh.iloc[0]) < 1e-6)
    check(f"transition {case}: net = supplier - credits", (abs(df.net_beur - (df.supplier_beur - df.credits_beur)) < 1e-9).all())
ti = T[T.case == "integrated"]
check("transition catenary schedule", ti[ti.year == 2036].ers_km.iloc[0] == 3000 and ti[ti.year == 2028].ers_km.iloc[0] == 0)
check("transition hubs reach 36", ti[ti.year == 2041].smr_hubs.iloc[0] == 36)
TS = json.load(open(D / "transition_integrated_summary.json"))
check("transition cumulative avoided", abs(TS["integrated"]["cumulative_avoided_mt"] - ti.avoided_mt.sum()) < 1e-6)
print(f"PASS: {len(ok)} checks")
for n in ok:
    print("  -", n)
