"""2027–2041 transition of the integrated sweet-spot system.

Each year is solved with the same national LP and the same integrated extension as the completed sweet spot, with:
  * parameters moving linearly from today's costs (7% finance, no demand measures) in 2027 to the learning case
    (4% finance, aviation -25%, shipping -15%, wind assist 20%) in 2041;
  * fossil petrol, diesel, jet and marine fuel available at October 2026 prices, capped by the fossil phase-down
    path of the policy-constrained transition (zero in 2041);
  * vehicle and ship turnover: battery cars and vans limited to the replaced share of each fleet, new-technology
    trucks (battery or catenary hybrid) to 1/12 of the fleet per year, new-fuel ships to 1/15 per year;
  * certified ethanol imports at EUR 120/MWh within the declining policy limit of the transition analysis, or up to
    the ethanol content of the E85 bridge when the bridge is imposed;
  * an E85 bridge: converted flex-fuel petrol cars fill with E85 (79% ethanol energy) along the conversion path
    (a variant leaves E85 optional);
  * kelp productive area limited by the farm scale-up path, with farms installed one year ahead and idle area
    charged as a capital annuity;
  * the selected investments phased in: rail tranche R1 by 2030, 375 route-km of catenary per year from 2029
    (3,000 km in 2036), SMR heat-cascade hubs from 2033 (+5 per year, 36 by 2040);
  * the design rules throughout (drop-in fuel for aircraft and off-road machinery, liquid-capable trucks, no
    methane vehicles or ships); legacy diesel trucks and machinery count as liquid-capable.
Outputs: outputs/sweetspot/transition_integrated.csv and transition_integrated_summary.json.
"""
import copy
import json
from pathlib import Path

import numpy as np
import pandas as pd

import optimise as o
import paper_analyses as pa
import integrated_sweetspot as I
from lifecycle import FOSSIL_G_PER_MJ, fossil_lifecycle_mt

HERE = Path(__file__).resolve().parent
OUT = HERE / "outputs" / "sweetspot"
FLEET = pd.read_csv(HERE / "data" / "v10_fleet_path.csv").set_index("year")
PATH = pd.read_csv(OUT / "transition_annual_2027_2041.csv").set_index("year")
YEARS = list(range(2027, 2042))
E85_FOSSIL_PER_ETHANOL = 0.21 / 0.79      # E85 by volume: 79% of energy from ethanol
FARM_CAPEX_EUR_KM2 = 3.6e6
IMPORTED_ETHANOL_EUR_MWH = 120.0       # certified ethanol imports, capped by the declining policy limit


def interp(a, b, w):
    if isinstance(a, bool) or isinstance(b, bool):
        return b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a + (b - a) * w
    if isinstance(a, dict) and isinstance(b, dict):
        return {k: interp(a[k], b[k], w) if k in a else b[k] for k in b}
    return b


def year_params(t):
    w = (t - 2027) / 14
    today = pa.build_case(learning=False, demand=False)
    today["zone_yield"] = {"nor_shelf": 15.0, "nor_slope": 15.0, "nor_deep": 15.0}
    today["demand_mult"] = {"aviation": 1.0, "shipping": 1.0}
    learn = pa.build_case(learning=True, demand=True, r=0.04)
    p = interp(today, learn, w)
    p["liquid_required"] = False
    return p, 0.07 + (0.04 - 0.07) * w, w


def schedule(t, smr=True, ers=True, rail=True):
    k = min(max(t - 2028, 0) * 375.0, 3000.0) if ers else 0.0
    n = min(max(t - 2032, 0) * 5 - 2, 36) if (smr and t >= 2033) else 0
    rs = 0.06 * min(1.0, (t - 2026) / 4) if rail else 0.0
    return n, k, rs


class TransitionExt(I.Integrated):
    def __init__(self, t, n, k, rs, a, e85_forced=True):
        super().__init__(n, k, rs, True, True, a)
        self.t, self.e85_forced = t, e85_forced

    def build(self, c):
        super().build(c)
        lp, U, d, t = c["lp"], c["U"], c["d"], self.t
        fos = [U[(sg, "fossil")] for sg in ("ldv_gasoline", "ldv_diesel", "hdv", "offroad", "aviation", "shipping")]
        fos.append(U[("ldv_gasoline", "e85_fos")])
        lp.le({v: 1.0 for v in fos}, float(PATH.loc[t, "all_transport_fossil_TWh"]))
        lp.eqc({U[("ldv_gasoline", "e85_fos")]: 1.0, U[("ldv_gasoline", "e85_eth")]: -E85_FOSSIL_PER_ETHANOL}, 0.0)
        e85 = max(float(FLEET.loc[t, "E85_service_TWh"]), 0.0)
        co = {U[("ldv_gasoline", "e85_fos")]: 1.0, U[("ldv_gasoline", "e85_eth")]: 1.0}
        (lp.eqc if self.e85_forced else lp.le)(co, e85)      # converted flex-fuel cars fill with E85
        cap = float(FLEET.loc[t, "imported_ethanol_limit_TWh"])
        if self.e85_forced:     # the bridge may draw certified imports up to its own ethanol need
            cap = max(cap, 0.79 * max(float(FLEET.loc[t, "E85_service_TWh"]), 0.0))
        imp = lp.var("ext|imported_ethanol", IMPORTED_ETHANOL_EUR_MWH, 0, cap)
        row = self._row(lp.ub, "ethanol"); row[imp] = row.get(imp, 0) - 1.0
        self.v["imported_ethanol"] = imp
        g = min(1.0, (t - 2026) / 12)
        lp.le({U[("hdv", "bet")]: 1.0, U[("hdv", "ers_wire")]: 1.0, U[("hdv", "ers_off")]: 1.0}, g * d["hdv"])
        sh = min(1.0, (t - 2026) / 15)
        lp.le({U[("shipping", "meoh")]: 1.0, U[("shipping", "nh3")]: 1.0}, sh * d["shipping"])

    def post(self, c, x, duals, s):
        super().post(c, x, duals, s)
        self.imported = float(x[c["lp"].names[self.v["imported_ethanol"]]])


def solve_year(t, smr=True, ers=True, rail=True, e85_forced=True, build_ahead=False):
    p, r, w = year_params(t)
    n, k, rs = schedule(t, smr, ers, rail)
    a = I.variant(finance_rate=r, kelp_area_cap_km2=max(float(PATH.loc[t, "kelp_km2"]), 1.0))
    F = o.FOSSIL["oct2026"]
    extra = {sg: {"fossil": ("fossil", 1.0, 1.0, F[sg], True)} for sg in F}
    extra["ldv_gasoline"].update(e85_eth=("ethanol", 1.0, 1.0, 15, True), e85_fos=("fossil", 1.0, 1.0, F["ldv_gasoline"], True),
                                 bev=("el_direct", 0.31, float(FLEET.loc[t, "BEV_fraction_replaced"]), 45, False))
    extra["ldv_diesel"]["bev"] = ("el_direct", 0.375, float(FLEET.loc[t, "diesel_BEV_share"]), 45, False)
    I.set_options(rs, True, a, extra=extra)
    ext = TransitionExt(t, n, k, rs, a, e85_forced)
    p["extensions"] = (ext,)
    try:
        s = o.solve(p)
        s["x_imported_ethanol"] = ext.imported
        u = s["end_use_twh"]
        fossil = {sg: u.get(f"{sg}|fossil", 0.0) for sg in F}
        fossil["ldv_gasoline"] += u.get("ldv_gasoline|e85_fos", 0.0)
        fossil_ghg = sum(v * FOSSIL_G_PER_MJ[sg] * 0.0036 for sg, v in fossil.items())
        vp, vp_ers = I.vehicle_premia(s, a)
    finally:
        o.OPTIONS = copy.deepcopy(I.BASE_OPTIONS)
    sm_ann, _ = I.smr_fixed_beur(n, a, r)
    ers_b = I.ers_infra_beur(k, a, r)
    rail_ann = I.rail_infra_beur(1, a, r)[0] * (rs / 0.06) if rs > 0 else 0.0
    dr = I.drones_optimum(s, p, a)
    installed = float(PATH.loc[t, "installed_kelp_km2"]) if build_ahead else float(PATH.loc[min(t + 1, 2041), "kelp_km2"])
    idle_km2 = max(installed - s["kelp_total_km2"], 0.0)
    idle = idle_km2 * FARM_CAPEX_EUR_KM2 * I.CRF(r, 20) / 1e9
    salmon_b = s["ext"]["salmon_margin_beur"]
    lp_energy = s["total_cost_beur"] + salmon_b
    supplier = lp_energy + sm_ann + ers_b + rail_ann + dr["net_beur"] + idle
    credits = salmon_b + I.cascade_credit_beur(n, "central", a) + a["seabass_credit_beur"]
    fs = pa.fossil_same(s)
    lc = s["lifecycle"]["lowcarbon_wtw_mtco2e"] + fossil_ghg
    fos_lc = fossil_lifecycle_mt(s)
    return dict(year=t, weight=w, finance=r, smr_hubs=n, ers_km=k, rail_share=rs,
                fossil_twh=sum(fossil.values()), service_total_twh=sum(v for kk, v in s["demand_twh"].items() if kk != "rail_el"), fossil_cap_twh=float(PATH.loc[t, "all_transport_fossil_TWh"]),
                e85_twh=u.get("ldv_gasoline|e85_eth", 0) + u.get("ldv_gasoline|e85_fos", 0),
                imported_ethanol_twh=float(s["x_imported_ethanol"]),
                bev_car_twh=u.get("ldv_gasoline|bev", 0) + u.get("ldv_diesel|bev", 0),
                truck_bet_twh=u.get("hdv|bet", 0), truck_ers_twh=u.get("hdv|ers_wire", 0) + u.get("hdv|ers_off", 0),
                truck_rail_twh=u.get("hdv|rail", 0), truck_fossil_twh=fossil["hdv"],
                kelp_km2=s["kelp_total_km2"], kelp_hc_twh=s["kelp_hc_twh"], idle_kelp_km2=idle_km2,
                electricity_twh=s["electricity_delivered_twh"] + s["ext"]["smr_el_site_twh"] + s["ext"]["smr_el_grid_twh"],
                lp_energy_beur=lp_energy, smr_fixed_beur=sm_ann, ers_infra_beur=ers_b, rail_infra_beur=rail_ann,
                idle_kelp_beur=idle, drones_net_beur=dr["net_beur"], supplier_beur=supplier, credits_beur=credits,
                net_beur=supplier - credits, vehicle_premia_beur=vp, system_beur=supplier - credits + vp,
                fossil_oct2026_beur=fs["oct2026"], fossil_2025_beur=fs["avg2025"],
                ghg_mt=lc, fossil_comparator_ghg_mt=fos_lc, avoided_mt=fos_lc - lc, reduction_pct=100 * (1 - lc / fos_lc))


def run(label, **kw):
    rows = [solve_year(t, **kw) for t in YEARS]
    df = pd.DataFrame(rows); df.insert(0, "case", label)
    return df


def summarise(df):
    prem = (df.net_beur - df.fossil_oct2026_beur)
    prem25 = (df.net_beur - df.fossil_2025_beur)
    parity = df[df.net_beur <= df.fossil_oct2026_beur].year.min()
    return dict(net_2027=df.net_beur.iloc[0], net_2033=df[df.year == 2033].net_beur.iloc[0], net_2041=df.net_beur.iloc[-1],
                supplier_2041=df.supplier_beur.iloc[-1], system_2041=df.system_beur.iloc[-1],
                fossil_2027=df.fossil_oct2026_beur.iloc[0], fossil_2033=df[df.year == 2033].fossil_oct2026_beur.iloc[0],
                fossil_2041=df.fossil_oct2026_beur.iloc[-1],
                parity_year=int(parity) if parity == parity else None, cumulative_premium_oct2026_beur=float(prem.sum()),
                cumulative_premium_system_beur=float((df.system_beur - df.fossil_oct2026_beur).sum()),
                cumulative_premium_2025_beur=float(prem25.sum()),
                abatement_2025_eur_t=float(prem25.sum() * 1000 / df.avoided_mt.sum()),
                cumulative_idle_beur=float(df.idle_kelp_beur.sum()), cumulative_imported_ethanol_twh=float(df.imported_ethanol_twh.sum()),
                ghg_2027=df.ghg_mt.iloc[0], ghg_2033=df[df.year == 2033].ghg_mt.iloc[0], ghg_2041=df.ghg_mt.iloc[-1],
                red_2027=df.reduction_pct.iloc[0], red_2033=df[df.year == 2033].reduction_pct.iloc[0], red_2041=df.reduction_pct.iloc[-1],
                cumulative_ghg_mt=float(df.ghg_mt.sum()), cumulative_fossil_ghg_mt=float(df.fossil_comparator_ghg_mt.sum()),
                cumulative_avoided_mt=float(df.avoided_mt.sum()),
                cumulative_avoided_pct=float(100 * df.avoided_mt.sum() / df.fossil_comparator_ghg_mt.sum()),
                abatement_eur_t=float(prem.sum() * 1000 / df.avoided_mt.sum()),
                peak_e85_twh=float(df.e85_twh.max()), peak_e85_year=int(df.loc[df.e85_twh.idxmax(), "year"]))


def main():
    cases = {"integrated": {}, "integrated_without_smr": dict(smr=False),
             "without_catenary_and_rail": dict(ers=False, rail=False, smr=False),
             "integrated_e85_optional": dict(e85_forced=False),
             "integrated_farms_built_ahead": dict(build_ahead=True)}
    dfs = [run(k, **v) for k, v in cases.items()]
    allrows = pd.concat(dfs)
    allrows.to_csv(OUT / "transition_integrated.csv", index=False)
    summ = {k: summarise(d) for k, d in zip(cases, dfs)}
    json.dump(summ, open(OUT / "transition_integrated_summary.json", "w"), indent=1, default=float)
    for k, v in summ.items():
        print(k, {a: (round(b, 2) if isinstance(b, float) else b) for a, b in v.items()})
    return summ


if __name__ == "__main__":
    main()
