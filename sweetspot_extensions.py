"""Kelp-yield stress test of the completed sweet spot and decomposition of the cost of the design rules.

Writes outputs/sweetspot/yield_sensitivity.csv, yield_sensitivity_atlantic_only.csv (Canary and Mediterranean
farming excluded), rules_decomposition.csv and sweetspot_extensions.json.
"""
import itertools
import json
from pathlib import Path

import numpy as np
import pandas as pd

import integrated_sweetspot as I

OUT = Path(__file__).resolve().parent / "outputs" / "sweetspot"
YIELDS = [5.4, 7.5, 10.0, 12.5, 15.0, 17.5, 20.0, 22.5, 25.0]
RULES = {"open": False, "no_methane_only": {"no_methane": True}, "liquid_rule_only": {"liquid": True}, "both_rules": True}


def best_grid(rules=True, overrides=None):
    rows = [I.evaluate(n, k, r, rules=rules, overrides=overrides)
            for n, k, r in itertools.product(I.N_GRID, I.K_GRID, I.R_GRID)]
    rows = [r for r in rows if r]
    b = min(rows, key=lambda r: r["system_beur"])
    ref = [r for r in rows if r["smr_hubs"] == 0 and r["ers_km"] == 0 and r["rail_tranche"] == 0][0]
    fixed = [r for r in rows if r["smr_hubs"] == 36 and r["ers_km"] == 3000 and r["rail_tranche"] == 1][0]
    return b, ref, fixed


WARM_OFF = {"area_share": {"can_deep": 0.0, "med_deep": 0.0}}


def yield_rows(extra=None):
    yrows = []
    for y in YIELDS:
        ov = {"zone_yield": {"nor_shelf": y, "nor_slope": y, "nor_deep": y}, **(extra or {})}
        b, ref, fx = best_grid(True, ov)
        yrows.append(dict(yield_t_ha=y, opt_smr=b["smr_hubs"], opt_ers_km=b["ers_km"], opt_rail=b["rail_tranche"],
                          opt_supplier_beur=b["supplier_beur"], opt_system_beur=b["system_beur"],
                          opt_kelp_km2=b["kelp_km2"], opt_kelp_atlantic_km2=b["kelp_atlantic_km2"],
                          opt_kelp_canary_km2=b["kelp_canary_km2"], opt_kelp_med_km2=b["kelp_med_km2"],
                          opt_kelp_hc_twh=b["kelp_hc_twh"], opt_efuel_ft_twh=b["efuel_ft_twh"],
                          opt_electricity_twh=b["electricity_twh"], opt_reduction_pct=b["reduction_pct"], opt_avoided_mt=b["avoided_mt"],
                          fixed_design_supplier_beur=fx["supplier_beur"], fixed_design_system_beur=fx["system_beur"],
                          reference_system_beur=ref["system_beur"], fossil_oct2026_beur=b["fossil_oct2026_beur"],
                          fossil_2025_beur=b["fossil_2025_beur"]))
        print(yrows[-1])
    return pd.DataFrame(yrows)


def main():
    Y = yield_rows(); Y.to_csv(OUT / "yield_sensitivity.csv", index=False)
    YA = yield_rows(WARM_OFF); YA.to_csv(OUT / "yield_sensitivity_atlantic_only.csv", index=False)
    rrows = []
    for lab, rules in RULES.items():
        b, ref, _ = best_grid(rules)
        rrows.append(dict(rules=lab, no_additions_system_beur=ref["system_beur"], no_additions_supplier_beur=ref["supplier_beur"],
                          opt_system_beur=b["system_beur"], opt_supplier_beur=b["supplier_beur"], opt_smr=b["smr_hubs"],
                          opt_ers_km=b["ers_km"], opt_rail=b["rail_tranche"], opt_reduction_pct=b["reduction_pct"]))
        print(rrows[-1])
    Rr = pd.DataFrame(rrows); Rr.to_csv(OUT / "rules_decomposition.csv", index=False)
    # yields at which the completed optimum matches the fossil comparators (linear interpolation on the grid)
    def crossing(col, target):
        x, v = Y.yield_t_ha.values, Y[col].values
        for i in range(len(x) - 1):
            if (v[i] - target) * (v[i + 1] - target) <= 0 and v[i] != v[i + 1]:
                return float(x[i] + (target - v[i]) * (x[i + 1] - x[i]) / (v[i + 1] - v[i]))
        return None
    f26 = float(Y.fossil_oct2026_beur.iloc[0]); f25 = float(Y.fossil_2025_beur.iloc[0])
    summ = dict(breakeven_yield_supplier_oct2026=crossing("opt_supplier_beur", f26), breakeven_yield_system_oct2026=crossing("opt_system_beur", f26),
                breakeven_yield_supplier_2025=crossing("opt_supplier_beur", f25), fossil_oct2026_beur=f26, fossil_2025_beur=f25,
                atlantic_only_max_system_beur=float(YA.opt_system_beur.max()),
                warm_basin_yields=[float(y) for y in Y[Y.opt_kelp_canary_km2 + Y.opt_kelp_med_km2 > 1].yield_t_ha],
                rules={r["rules"]: r for r in rrows})
    json.dump(summ, open(OUT / "sweetspot_extensions.json", "w"), indent=1, default=float)
    print(summ)


if __name__ == "__main__":
    main()
