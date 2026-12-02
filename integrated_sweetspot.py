"""Cost sweet spot of the integrated Spanish transport-energy system.

The national annual linear programme (optimise.py, learning case of paper_analyses.build_case) is extended with
the integrated design elements and then searched over the lumpy, non-convex investment decisions:

  * N  lead-cooled SMR heat-cascade hubs (140 MWth each): high-grade heat to kelp HTL, electricity to the refinery
       and grid, lower-grade heat to multi-effect desalination, then to greenhouses, prawn tanks and seasonal dryers;
  * K  route-km of motorway catenary (electric road system, ERS) for catenary-hybrid trucks that run on drop-in
       fuel off the wire;
  * R  rail-freight tranche (electrified rail with modal shift from long-haul trucks);
  * continuous decisions solved inside the LP: kelp area and siting, refinery routes, generation, e-fuels,
       end-use carriers, use of the SMR heat and power, ERS and rail use, and co-located Atlantic salmon;
  * utility-drone density, solved per design by an explicit marginal benefit = marginal cost condition.

The Grid Harvester is the harvest method inside the farm cost; the fleet size it implies is reported.

Design rules (the paper's system definition): aviation and heavy off-road machinery use drop-in liquids;
at least half of on-road heavy-truck service must be liquid-capable (drop-in, ED95 or catenary-hybrid);
methane is not used as a vehicle or ship fuel (it remains a refinery and power-sector carrier).

Objective reported at three boundaries:
  supplier  = LP energy supply + SMR fixed cost + ERS and rail infrastructure + net drone cost
  net       = supplier - co-product margins (salmon, cascade, existing seabass/seabream credit)
  system    = net + annualised vehicle purchase premia (cars, vans, battery and catenary trucks)
The sweet spot is the minimum of the system cost, because the electrified-road and rail choices trade
infrastructure against vehicle batteries, which the supplier boundary excludes.
All inputs below that are not in the national model are design assumptions and are flagged in the output.
"""
import copy
import csv
import itertools
import json
import math
from pathlib import Path

import numpy as np

import optimise as o
import paper_analyses as pa
from lifecycle import sampled_lifecycle

HERE = Path(__file__).resolve().parent
OUT = HERE / "outputs" / "sweetspot"
OUT.mkdir(parents=True, exist_ok=True)
CRF = lambda r, n: r * (1 + r) ** n / ((1 + r) ** n - 1)
BASE_OPTIONS = copy.deepcopy(o.OPTIONS)
from lifecycle import fossil_lifecycle_mt
BASE_2025_LC = fossil_lifecycle_mt({"demand_twh": o.demand("all")})   # well-to-wheel, 2025 fuel sales, no demand measures

# ----------------------------------------------------------------------------------------------- assumptions
A = dict(
    finance_rate=0.04,
    smr=dict(mwth=140.0, mwe_nameplate=55.0, cf=0.90, htl_mwth=12.0, el_eff=0.393,
             foak_eur_kwe=12000.0, learning_rate=0.10, life=40, fom_eur_kwe=110.0, fuel_eur_mwh=9.0,
             backend_eur_mwh=3.0, dry_t_per_hub=200000.0, nuclear_adder=5.0),
    cascade=dict(credit_meur_hub={"downside": -5.19, "central": 6.07, "upside": 14.54},
                 full_hubs=18, half_hubs=36),       # premium-crop and prawn markets: full, half, then none
    ers=dict(counts_liquid_capable=True, capex_meur_km=2.5, om_keur_km=25.0, life=30, max_cov=0.70, k0_km=2500.0, offwire=0.20,
             el_ratio=0.50, extra_eur_mwh=10.0),
    rail=dict(el_ratio=0.233,
              tranches=[dict(name="R1 Mercancias 30 (to ~10% modal share)", share=0.06, capex_beur=8.0),
                        dict(name="R2 Mediterranean/Atlantic corridors", share=0.09, capex_beur=25.0),
                        dict(name="R3 dedicated freight network", share=0.10, capex_beur=45.0)],
              life=40, maint_frac=0.015, nonenergy_eur_mwh=0.0),
    salmon=dict(t_per_km2={"nor_shelf": 300.0, "nor_slope": 300.0, "nor_deep": 0.0},
                tranches=[(40.0, 1.0), (60.0, 0.5)]),   # (kt/yr, net margin EUR/kg)
    seabass_credit_beur=0.12327,
    kelp_area_cap_km2=20000.0,           # national marine-spatial ceiling used in the transition analysis
    drones=dict(capex_eur=8000.0, life=5, maint=0.15, kwh_day=0.4, el_eur_kwh=0.12, rho0=1.0,
                seed_share=0.05, seed_avoid_max=0.50, fuel_avoid_max=0.25, yield_gain_max=0.0),
    vehicle=dict(car=1000.0, van=2000.0, bet_truck=30000.0, ers_truck=18000.0, life=15),
    harvester=dict(t_wet_h=416.7, hours=2400.0, heads_ref=280, pv_wind_gwh_ref=51.84, head_gwh_ref=32.82),
)


def smr_hub_flows(a=A):
    s = a["smr"]
    th = s["mwth"] * s["cf"] * 8.76 / 1000            # TWh_th / yr
    htl = s["htl_mwth"] * s["cf"] * 8.76 / 1000
    el = (s["mwth"] - s["htl_mwth"]) * s["el_eff"] * s["cf"] * 8.76 / 1000
    return dict(thermal_twh=th, htl_twh=htl, el_twh=el)


def smr_fixed_beur(n, a=A, r=None):
    """Annual fixed cost of n modules with a learning curve on overnight cost (cumulative unit cost)."""
    if n <= 0:
        return 0.0, 0.0
    s = a["smr"]; r = a["finance_rate"] if r is None else r
    b = math.log2(1 - s["learning_rate"])
    unit = [s["foak_eur_kwe"] * (i ** b) for i in range(1, n + 1)]
    capex = sum(unit) * s["mwe_nameplate"] * 1000 / 1e9          # EUR bn
    fl = smr_hub_flows(a)
    ann = capex * CRF(r, s["life"]) + n * s["mwe_nameplate"] * 1000 * s["fom_eur_kwe"] / 1e9 \
        + n * fl["el_twh"] * (s["fuel_eur_mwh"] + s["backend_eur_mwh"]) / 1000
    return ann, capex


def cascade_credit_beur(n, case="central", a=A):
    c = a["cascade"]; per = c["credit_meur_hub"][case]
    full = min(n, c["full_hubs"]); half = min(max(n - c["full_hubs"], 0), c["half_hubs"] - c["full_hubs"])
    return (full + 0.5 * half) * per / 1000


def ers_coverage(k, a=A):
    e = a["ers"]
    return e["max_cov"] * (1 - math.exp(-k / e["k0_km"]))


def ers_infra_beur(k, a=A, r=None):
    e = a["ers"]; r = a["finance_rate"] if r is None else r
    return k * (e["capex_meur_km"] * 1e6 * CRF(r, e["life"]) + e["om_keur_km"] * 1e3) / 1e9


def rail_infra_beur(level, a=A, r=None):
    rl = a["rail"]; r = a["finance_rate"] if r is None else r
    tr = rl["tranches"][:level]
    capex = sum(t["capex_beur"] for t in tr)
    return capex * (CRF(r, rl["life"]) + rl["maint_frac"]), sum(t["share"] for t in tr), capex


def rule_flags(rules):
    """True/False, or a dict with keys no_methane and liquid (each design rule switched separately)."""
    if isinstance(rules, dict):
        return dict(no_methane=bool(rules.get("no_methane", False)), liquid=bool(rules.get("liquid", False)))
    return dict(no_methane=bool(rules), liquid=bool(rules))


def set_options(rail_share, design_rules=True, a=A, extra=None):
    """End-use options: the base set plus catenary-hybrid trucks and electrified rail freight."""
    rf = rule_flags(design_rules)
    op = copy.deepcopy(BASE_OPTIONS)
    e = a["ers"]
    op["hdv"]["ers_wire"] = ("el_direct", e["el_ratio"], 1.0, e["extra_eur_mwh"], False)
    op["hdv"]["ers_off"] = ("dropin", 1.0, 1.0, 15, True)
    op["hdv"]["rail"] = ("el_direct", a["rail"]["el_ratio"], max(rail_share, 0.0), 0, False)
    if rf["no_methane"]:
        op["hdv"]["lng"] = ("methane", 1.15, 0.0, 13, False)
        op["offroad"]["cng"] = ("methane", 1.10, 0.0, 10, False)
        op["shipping"]["lng"] = ("methane", 1.0, 0.0, 8, False)
    if rf["liquid"]:
        op["offroad"]["el"] = ("el_direct", 0.45, 0.0, 30, False)
    for sg, opts in (extra or {}).items():
        op[sg].update(opts)
    o.OPTIONS = op
    return op


class Integrated:
    """LP extension for one design (N SMR hubs, K km of ERS, rail tranche) plus continuous salmon."""

    def __init__(self, n_smr=0, ers_km=0.0, rail_share=0.0, design_rules=True, salmon=True, a=A):
        self.n, self.k, self.rail_share, self.rules, self.salmon, self.a = n_smr, ers_km, rail_share, design_rules, salmon, a
        self.v = {}

    @staticmethod
    def _row(rows, tag):
        for co, rhs, t in rows:
            if t == tag:
                return co
        raise KeyError(tag)

    def build(self, c):
        lp, U, K, d, a = c["lp"], c["U"], c["K"], c["d"], self.a
        hdv = d["hdv"]
        # catenary-hybrid trucks: wire share and coverage
        e = a["ers"]
        lp.eqc({U[("hdv", "ers_off")]: 1.0, U[("hdv", "ers_wire")]: -e["offwire"] / (1 - e["offwire"])}, 0.0)
        lp.le({U[("hdv", "ers_off")]: 1.0, U[("hdv", "ers_wire")]: 1.0}, ers_coverage(self.k, a) * hdv)
        if rule_flags(self.rules)["liquid"]:
            # >= half of on-road heavy-truck service liquid-capable (drop-in, ED95, catenary-hybrid or legacy diesel)
            co = {U[("hdv", "liq")]: -1.0, U[("hdv", "ed95")]: -1.0, U[("hdv", "rail")]: -0.5}
            if ("hdv", "fossil") in U:
                co[U[("hdv", "fossil")]] = -1.0
            if e["counts_liquid_capable"]:
                co[U[("hdv", "ers_wire")]] = -1.0; co[U[("hdv", "ers_off")]] = -1.0
            else:
                co[U[("hdv", "ers_wire")]] = 0.5; co[U[("hdv", "ers_off")]] = 0.5   # trucks in ERS leave the base
            lp.le(co, -0.5 * hdv)
            co = {U[("offroad", "liq")]: -1.0}
            if ("offroad", "fossil") in U:
                co[U[("offroad", "fossil")]] = -1.0
            lp.le(co, -d["offroad"])
        # SMR hubs
        fl = smr_hub_flows(a)
        site = lp.var("ext|smr_el_site", 0.0, 0, self.n * fl["el_twh"])
        grid = lp.var("ext|smr_el_grid", a["smr"]["nuclear_adder"] + c["prm"]["adder"]["network_direct"], 0, self.n * fl["el_twh"])
        heat = lp.var("ext|smr_htl_heat", 0.0, 0, self.n * fl["htl_twh"])
        lp.le({site: 1.0, grid: 1.0}, self.n * fl["el_twh"])
        co = {site: 1.0}
        for s in c["systems"]:
            o.add(co, K[s["key"]], -s["t_km2"] * s["el_mwh"] / 1e6)
        lp.le(co, 0.0)                                     # on-site use only up to refinery electricity
        el = self._row(lp.eq, "el_direct"); el[site] = el.get(site, 0) - 1.0; el[grid] = el.get(grid, 0) - 1.0
        hr = self._row(lp.ub, "heat"); hr[heat] = hr.get(heat, 0) - 1.0
        if self.n > 0:
            co = {}
            for s in c["systems"]:
                o.add(co, K[s["key"]], -s["t_km2"])
            lp.le(co, -self.n * a["smr"]["dry_t_per_hub"])  # each hub needs its kelp refinery throughput
        self.v.update(site=site, grid=grid, heat=heat)
        if a.get("kelp_area_cap_km2"):
            lp.le({K[s["key"]]: 1.0 for s in c["systems"]}, a["kelp_area_cap_km2"])
        # co-located Atlantic salmon in northern kelp grids (kt/yr; cost = -margin, M EUR per kt)
        sv = []
        if self.salmon:
            for i, (cap, m) in enumerate(a["salmon"]["tranches"]):
                sv.append((lp.var(f"ext|salmon_t{i}", -m, 0, cap), m))
            co = {v: 1.0 for v, _ in sv}
            for s in c["systems"]:
                dens = a["salmon"]["t_per_km2"].get(s["zone"], 0.0)
                if dens > 0:
                    o.add(co, K[s["key"]], -dens / 1000)
            lp.le(co, 0.0)
        self.v["salmon"] = sv

    def post(self, c, x, duals, s):
        names = c["lp"].names
        val = lambda i: float(x[names[i]])
        s["ext"] = dict(smr_el_site_twh=val(self.v["site"]), smr_el_grid_twh=val(self.v["grid"]),
                        smr_htl_heat_twh=val(self.v["heat"]),
                        salmon_kt=sum(val(v) for v, _ in self.v["salmon"]),
                        salmon_margin_beur=sum(val(v) * m for v, m in self.v["salmon"]) / 1000)
        smr_el = s["ext"]["smr_el_site_twh"] + s["ext"]["smr_el_grid_twh"]
        s["generation_twh"] = dict(s["generation_twh"])
        s["generation_twh"]["Nuclear (new)"] = s["generation_twh"]["Nuclear (new)"] + smr_el   # SMR hubs, 12 gCO2e/kWh
        s["lifecycle"] = o.screening_lifecycle(s)


def drones_optimum(s, prm, a=A):
    """Utility-drone density per km2 where marginal avoided cost equals marginal drone cost."""
    dr = a["drones"]
    area = s["kelp_total_km2"]
    if area <= 0:
        return dict(per_km2=0.0, units=0, net_beur=0.0, gross_benefit_beur=0.0, cost_beur=0.0)
    unit = dr["capex_eur"] * (CRF(a["finance_rate"], dr["life"]) + dr["maint"]) + dr["kwh_day"] * 365 * dr["el_eur_kwh"]
    farm_spend = s["kelp_dry_mt"] * 1e6 * prm["farm"]["base_eur_t"]
    seed_b = farm_spend * dr["seed_share"] * dr["seed_avoid_max"]
    meth = -s["marginal_eur_mwh"].get("methane", 0.0) if s["marginal_eur_mwh"].get("methane", 0.0) < 0 else s["marginal_eur_mwh"].get("methane", 0.0)
    fuel_b = s["kelp_fleet_fuel_twh"] * 1e6 * dr["fuel_avoid_max"] * abs(meth)
    B = (seed_b + fuel_b) / area                      # EUR/km2/yr at saturation
    r0, cu = dr["rho0"], unit
    rho = max(r0 * math.log(B / (r0 * cu)), 0.0) if B > r0 * cu else 0.0
    f = 1 - math.exp(-rho / r0)
    benefit = B * f * area; cost = rho * area * cu
    return dict(per_km2=rho, units=int(round(rho * area)), unit_cost_eur_yr=unit, saturation_benefit_eur_km2=B,
                gross_benefit_beur=benefit / 1e9, cost_beur=cost / 1e9, net_beur=(cost - benefit) / 1e9,
                fuel_avoided_twh=s["kelp_fleet_fuel_twh"] * dr["fuel_avoid_max"] * f)


def vehicle_premia(s, a=A):
    v = a["vehicle"]
    base = pa.vehicle_premium_beur(s, car=v["car"], van=v["van"], truck=v["bet_truck"], r=a["finance_rate"], life=v["life"])
    f = CRF(a["finance_rate"], v["life"])
    per = v["ers_truck"] * f / pa.KM["truck"] * (1000 / pa.KWH_KM["truck"])
    u = s["end_use_twh"]
    ers = (u.get("hdv|ers_wire", 0) + u.get("hdv|ers_off", 0)) * 1e6 * per / 1e9
    return base + ers, ers


def base_prm(overrides=None, rules=True, a=A):
    p = pa.build_case(learning=True, demand=True, r=a["finance_rate"])
    if rules is not False:
        p["liquid_required"] = False          # rules are imposed explicitly by the extension
    for k, v in (overrides or {}).items():
        p[k] = {**p[k], **v} if isinstance(v, dict) and isinstance(p.get(k), dict) else v
    return p


def ghg_by_segment(s):
    """Screening life-cycle emissions by transport segment (Mt CO2e/yr), fossil vs low-carbon.

    Each segment's carriers are charged the average fuel-cycle intensity of the pool that supplies that carrier
    (drop-in/jet, ethanol, methanol, ammonia, methane) and direct electricity at the generation-mix intensity;
    the segment totals are then scaled to the system screening total so that they add up exactly.
    """
    from lifecycle import FUEL_G_PER_MJ, FOSSIL_G_PER_MJ
    f = s["fuels_twh"]
    pools = {"dropin": ["kelp HTL diesel/jet", "HEFA_waste_lipids", "residue_FT", "FAME_biodiesel_existing", "eFT_liquids",
                        "ATJ_jet_from_ethanol"] + list(s.get("crop_factors", {})),
             "ethanol": ["kelp ethanol", "crop_ethanol_existing"], "methanol": ["e_methanol", "bio_methanol_from_CH4"],
             "ammonia": ["e_ammonia"], "methane": ["e_methane", "waste_biomethane", "kelp biomethane (net of fleet)"]}
    inten = {}
    for car, ks in pools.items():
        tw = sum(max(f.get(k, 0), 0) for k in ks)
        inten[car] = sum(max(f.get(k, 0), 0) * (s.get("crop_factors", {}).get(k, FUEL_G_PER_MJ.get(k, 0))) for k in ks) / tw * 0.0036 if tw > 0 else 0.0
    inten["jet"] = inten["dropin"]
    inten["el_direct"] = s["lifecycle"]["electricity_ci_gco2e_kwh"] * 0.001
    raw = {}
    for key, v in s["end_use_twh"].items():
        sg, op = key.split("|")
        car, ratio = o.OPTIONS[sg][op][0], o.OPTIONS[sg][op][1]
        raw[sg] = raw.get(sg, 0.0) + v * ratio * inten.get(car, 0.0)
    tot = sum(raw.values()); target = s["lifecycle"]["lowcarbon_wtw_mtco2e"]
    sc = target / tot if tot > 0 else 0.0
    out = {}
    for sg, dem in s["demand_twh"].items():
        fos = dem * FOSSIL_G_PER_MJ.get(sg, 0.0) * 0.0036
        low = raw.get(sg, 0.0) * sc
        out[sg] = dict(fossil_mt=fos, lowcarbon_mt=low, avoided_mt=fos - low, reduction_pct=100 * (fos - low) / fos if fos else 0.0)
    return out


def evaluate(n=0, k=0.0, rail=0, rules=True, salmon=True, overrides=None, case="central", a=A, keep=False):
    """Solve one design and return its cost ledger."""
    ra, rshare, rcapex = rail_infra_beur(rail, a)
    set_options(rshare, rules, a)
    p = base_prm(overrides, rules, a)
    ext = Integrated(n, k, rshare, rules, salmon, a)
    p["extensions"] = (ext,) + tuple(p.get("additional_extensions", ()))
    try:
        s = o.solve(p)
        seg = ghg_by_segment(s) if keep else None
    except RuntimeError:
        return None
    finally:
        o.OPTIONS = copy.deepcopy(BASE_OPTIONS)
    sm_ann, sm_capex = smr_fixed_beur(n, a)
    salmon_b = s["ext"]["salmon_margin_beur"]
    lp_energy = s["total_cost_beur"] + salmon_b          # LP objective without the salmon credit
    dr = drones_optimum(s, p, a)
    ers_b = ers_infra_beur(k, a)
    u = s["end_use_twh"]
    rail_used = u.get("hdv|rail", 0.0)
    nonenergy = rail_used * a["rail"]["nonenergy_eur_mwh"] / 1000
    supplier = lp_energy + sm_ann + ers_b + ra + dr["net_beur"] + nonenergy
    casc = cascade_credit_beur(n, case, a)
    credits = salmon_b + casc + a["seabass_credit_beur"]
    vp, vp_ers = vehicle_premia(s, a)
    fs = pa.fossil_same(s)
    hv = a["harvester"]
    units = s["kelp_wet_mt"] * 1e6 / (hv["t_wet_h"] * hv["hours"])
    row = dict(smr_hubs=n, ers_km=k, rail_tranche=rail, rail_share_cap=rshare,
               lp_energy_beur=lp_energy, smr_fixed_beur=sm_ann, smr_capex_beur=sm_capex, ers_infra_beur=ers_b,
               rail_infra_beur=ra, rail_capex_beur=rcapex, drones_net_beur=dr["net_beur"], rail_nonenergy_beur=nonenergy,
               supplier_beur=supplier, salmon_margin_beur=salmon_b, cascade_credit_beur=casc,
               seabass_credit_beur=a["seabass_credit_beur"], net_beur=supplier - credits,
               vehicle_premia_beur=vp, vehicle_premia_ers_beur=vp_ers, system_beur=supplier - credits + vp,
               fossil_oct2026_beur=fs["oct2026"], fossil_2025_beur=fs["avg2025"],
               kelp_km2=s["kelp_total_km2"], kelp_dry_mt=s["kelp_dry_mt"], kelp_wet_mt=s["kelp_wet_mt"],
               kelp_hc_twh=s["kelp_hc_twh"],
               kelp_atlantic_km2=sum(v for z, v in s["kelp_by_zone_km2"].items() if z.startswith("nor")),
               kelp_canary_km2=s["kelp_by_zone_km2"].get("can_deep", 0.0), kelp_med_km2=s["kelp_by_zone_km2"].get("med_deep", 0.0), kelp_nor_shelf_slope_km2=s["kelp_by_zone_km2"].get("nor_shelf", 0) + s["kelp_by_zone_km2"].get("nor_slope", 0),
               salmon_kt=s["ext"]["salmon_kt"], smr_el_twh=s["ext"]["smr_el_site_twh"] + s["ext"]["smr_el_grid_twh"],
               smr_heat_twh=s["ext"]["smr_htl_heat_twh"], ers_service_twh=u.get("hdv|ers_wire", 0) + u.get("hdv|ers_off", 0),
               ers_coverage=ers_coverage(k, a), rail_service_twh=rail_used, bet_service_twh=u.get("hdv|bet", 0),
               truck_liquid_twh=u.get("hdv|liq", 0) + u.get("hdv|ed95", 0),
               electricity_twh=s["electricity_delivered_twh"] + s["ext"]["smr_el_site_twh"] + s["ext"]["smr_el_grid_twh"],
               pv_gw=s["capacity_gw"]["PV"], onshore_gw=s["capacity_gw"]["Onshore wind"],
               offshore_gw=s["capacity_gw"]["Offshore wind"], new_nuclear_gw=s["capacity_gw"]["Nuclear (new)"],
               heat_pump_twh=s["heat_twh_th"]["heat pumps"], nuclear_steam_twh=s["heat_twh_th"]["nuclear steam"],
               drones_per_km2=dr["per_km2"], drones_units=dr["units"], harvester_units=units,
               harvester_heads=units, lifecycle_mt=s["lifecycle"]["lowcarbon_wtw_mtco2e"],
               fossil_lifecycle_mt=s["lifecycle"]["fossil_wtw_mtco2e"], reduction_pct=s["lifecycle"]["reduction_pct"],
               avoided_mt=s["lifecycle"]["avoided_wtw_mtco2e"],
               lifecycle_low_mt=s["lifecycle"]["lowcarbon_factor_sensitivity_mtco2e"][0],
               lifecycle_high_mt=s["lifecycle"]["lowcarbon_factor_sensitivity_mtco2e"][1],
               reduction_low_pct=s["lifecycle"]["reduction_factor_sensitivity_pct"][0],
               reduction_high_pct=s["lifecycle"]["reduction_factor_sensitivity_pct"][1],
               direct_co2_fossil_mt=s["fossil_co2_mt"],
               baseline_2025_lifecycle_mt=BASE_2025_LC,
               avoided_vs_2025_mt=BASE_2025_LC - s["lifecycle"]["lowcarbon_wtw_mtco2e"],
               reduction_vs_2025_pct=100 * (1 - s["lifecycle"]["lowcarbon_wtw_mtco2e"] / BASE_2025_LC),
               ammonia_twh=s["fuels_twh"]["e_ammonia"], efuel_ft_twh=s["fuels_twh"]["eFT_liquids"],
               methanol_twh=s["fuels_twh"]["e_methanol"] + s["fuels_twh"]["bio_methanol_from_CH4"])
    if keep:
        row["_s"] = s; row["_drones"] = dr; row["_seg"] = seg
    return row


N_GRID = list(range(0, 73, 3))
K_GRID = list(range(0, 7001, 500))
R_GRID = [0, 1, 2, 3]


def grid(label, a=A, overrides=None, rules=True, case="central", n_grid=None):
    rows = []
    for n, k, r in itertools.product(n_grid or N_GRID, K_GRID, R_GRID):
        row = evaluate(n, k, r, rules=rules, overrides=overrides, case=case, a=a)
        if row is None:
            continue
        row["case"] = label
        rows.append(row)
    return rows


def best(rows, key="system_beur"):
    return min(rows, key=lambda r: r[key])


def plateau(rows, key="system_beur", tol=0.01):
    b = best(rows, key)[key]
    near = [r for r in rows if r[key] <= b * (1 + tol)]
    span = lambda f: (min(r[f] for r in near), max(r[f] for r in near))
    return dict(n=len(near), smr_hubs=span("smr_hubs"), ers_km=span("ers_km"), rail_tranche=span("rail_tranche"))


def variant(**kw):
    a = copy.deepcopy(A)
    for path, v in kw.items():
        d = a; keys = path.split("__")
        for kk in keys[:-1]:
            d = d[kk]
        d[keys[-1]] = v
    return a


SENSITIVITIES = {
    "central": dict(a=A),
    "smr_cost_high": dict(a=variant(smr__foak_eur_kwe=16000.0, smr__learning_rate=0.05)),
    "smr_cost_low": dict(a=variant(smr__foak_eur_kwe=9000.0, smr__learning_rate=0.15)),
    "cascade_downside": dict(a=A, case="downside"),
    "cascade_upside": dict(a=A, case="upside"),
    "ers_cost_high": dict(a=variant(ers__capex_meur_km=4.0, ers__om_keur_km=40.0)),
    "ers_cost_low": dict(a=variant(ers__capex_meur_km=1.5)),
    "truck_premia_low": dict(a=variant(vehicle__bet_truck=15000.0, vehicle__ers_truck=10000.0)),
    "truck_premia_high": dict(a=variant(vehicle__bet_truck=60000.0, vehicle__ers_truck=30000.0)),
    "rail_capex_x1.5": dict(a=variant(rail__tranches=[{**t, "capex_beur": t["capex_beur"] * 1.5} for t in A["rail"]["tranches"]])),
    "rail_logistics_saving": dict(a=variant(rail__nonenergy_eur_mwh=-33.0)),
    "rail_logistics_penalty": dict(a=variant(rail__nonenergy_eur_mwh=33.0)),
    "finance_7pct": dict(a=variant(finance_rate=0.07)),
    "kelp_yield_15": dict(a=A, overrides={"zone_yield": {"nor_shelf": 15.0, "nor_slope": 15.0, "nor_deep": 15.0}}),
    "no_salmon_margin": dict(a=variant(salmon__tranches=[(40.0, 0.0), (60.0, 0.0)])),
    "ers_not_liquid_capable": dict(a=variant(ers__counts_liquid_capable=False)),
    "kelp_area_30000": dict(a=variant(kelp_area_cap_km2=30000.0)),
    "open_rules_methane_allowed": dict(a=A, rules=False),
}


def monte_carlo(designs, n=500, seed=20261105):
    """Re-evaluate candidate designs under joint uncertainty; report win frequency and regret."""
    rng = np.random.default_rng(seed)
    tri = rng.triangular
    out = []
    for i in range(n):
        r = tri(0.03, 0.04, 0.07)
        y = tri(10.0, 17.5, 22.0)
        a = variant(finance_rate=r, smr__foak_eur_kwe=tri(9000, 12000, 18000), smr__learning_rate=tri(0.05, 0.10, 0.15),
                    ers__capex_meur_km=tri(1.5, 2.5, 4.5), ers__k0_km=tri(1800, 2500, 3500),
                    vehicle__bet_truck=tri(10000, 30000, 70000), vehicle__ers_truck=tri(8000, 18000, 35000),
                    rail__nonenergy_eur_mwh=tri(-40, 0, 40),
                    salmon__tranches=[(40.0, tri(-0.5, 1.0, 2.0)), (60.0, tri(-0.5, 0.5, 1.5))])
        a["rail"]["tranches"] = [{**t, "capex_beur": t["capex_beur"] * tri(0.8, 1.0, 1.8)} for t in A["rail"]["tranches"]]
        cm = tri(-0.85, 1.0, 2.4)
        a["cascade"]["credit_meur_hub"] = {"central": A["cascade"]["credit_meur_hub"]["central"] * cm}
        ov = {"zone_yield": {"nor_shelf": y, "nor_slope": y, "nor_deep": y}}
        res = {}; ghg = {}
        for lab, (nn, kk, rr) in designs.items():
            row = evaluate(nn, kk, rr, overrides=ov, a=a, keep=(lab == "sweet_spot"))
            res[lab] = row["system_beur"] if row else float("nan")
            if lab == "sweet_spot" and row:
                low, fos, red = sampled_lifecycle(row["_s"], rng)
                ghg = dict(ss_lifecycle_mt=low, ss_fossil_mt=fos, ss_avoided_mt=fos - low, ss_reduction_pct=red,
                           ss_abatement_2025_eur_t=(row["system_beur"] - row["fossil_2025_beur"]) * 1000 / (fos - low))
        b = min(res.values())
        out.append(dict(draw=i, wacc=r, kelp_yield=y, **ghg, **{f"{k}_beur": v for k, v in res.items()},
                        **{f"{k}_regret_beur": v - b for k, v in res.items()}, winner=min(res, key=res.get)))
    return out



def main():
    allrows = []
    summ = {}
    for name, cfg in SENSITIVITIES.items():
        a = cfg["a"]
        rows = grid(name, a=a, overrides=cfg.get("overrides"), rules=cfg.get("rules", True), case=cfg.get("case", "central"))
        b = best(rows); bs = best(rows, "supplier_beur"); bn = best(rows, "net_beur")
        ref = [r for r in rows if r["smr_hubs"] == 0 and r["ers_km"] == 0 and r["rail_tranche"] == 0][0]
        nosmr = best([r for r in rows if r["smr_hubs"] == 0])
        summ[name] = dict(system_optimum={k: b[k] for k in ("smr_hubs", "ers_km", "rail_tranche", "system_beur", "net_beur", "supplier_beur")},
                          supplier_optimum={k: bs[k] for k in ("smr_hubs", "ers_km", "rail_tranche", "supplier_beur")},
                          net_optimum={k: bn[k] for k in ("smr_hubs", "ers_km", "rail_tranche", "net_beur")},
                          reference_no_additions_system_beur=ref["system_beur"],
                          saving_vs_reference_beur=ref["system_beur"] - b["system_beur"],
                          best_without_smr={k: nosmr[k] for k in ("ers_km", "rail_tranche", "system_beur")},
                          smr_value_beur=nosmr["system_beur"] - b["system_beur"],
                          plateau_1pct=plateau(rows))
        allrows += rows
        print(f"{name:30s} optimum N={b['smr_hubs']:3d} K={b['ers_km']:5.0f} R={b['rail_tranche']} system {b['system_beur']:6.2f} "
              f"(ref {ref['system_beur']:6.2f}, no-SMR best {nosmr['system_beur']:6.2f}) supplier-opt N={bs['smr_hubs']} K={bs['ers_km']:.0f} R={bs['rail_tranche']}")
    keys = [k for k in allrows[0] if not k.startswith("_")]
    with open(OUT / "sweetspot_grid.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["case"] + [k for k in keys if k != "case"]); w.writeheader()
        for r in allrows:
            w.writerow({k: r[k] for k in ["case"] + [k for k in keys if k != "case"]})
    # detailed ledger of the central sweet spot and comparators
    c = summ["central"]["system_optimum"]
    det = {}
    for lab, (n, k, r) in {"sweet_spot": (c["smr_hubs"], c["ers_km"], c["rail_tranche"]),
                           "reference_no_additions": (0, 0, 0),
                           "best_without_smr": (0, summ["central"]["best_without_smr"]["ers_km"], summ["central"]["best_without_smr"]["rail_tranche"]),
                           "open_least_cost_rules_off": (0, 0, 0)}.items():
        row = evaluate(n, k, r, rules=(lab != "open_least_cost_rules_off"), keep=True)
        s = row.pop("_s"); dr = row.pop("_drones")
        row["drones"] = dr
        row["ghg_by_segment"] = row.pop("_seg")
        row["end_use_twh"] = {kk: float(v) for kk, v in s["end_use_twh"].items()}
        row["fuels_twh"] = {kk: float(v) for kk, v in s["fuels_twh"].items()}
        row["capacity_gw"] = {kk: float(v) for kk, v in s["capacity_gw"].items()}
        row["kelp_by_zone_km2"] = {kk: float(v) for kk, v in s["kelp_by_zone_km2"].items()}
        row["marginal_eur_mwh"] = {kk: float(v) for kk, v in s["marginal_eur_mwh"].items()}
        row["capex_beur"] = {kk: float(v) for kk, v in s["build"]["capex_beur"].items()}
        det[lab] = row
    designs = {"sweet_spot": (c["smr_hubs"], c["ers_km"], c["rail_tranche"]),
               "sweet_spot_without_smr": (0, c["ers_km"], c["rail_tranche"]),
               "ers_only": (0, c["ers_km"], 0),
               "reference_no_additions": (0, 0, 0),
               "rail_and_smr_no_ers": (c["smr_hubs"], 0, max(c["rail_tranche"], 1)),
               "maximal_build": (72, 7000, 3)}
    mc = monte_carlo(designs)
    with open(OUT / "sweetspot_monte_carlo.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(mc[0])); w.writeheader(); w.writerows(mc)
    mcs = {}
    for lab in designs:
        v = np.array([m[f"{lab}_beur"] for m in mc]); g = np.array([m[f"{lab}_regret_beur"] for m in mc])
        mcs[lab] = dict(design=designs[lab], p5_p50_p95=np.percentile(v, [5, 50, 95]).tolist(),
                        win_share=float(np.mean([m["winner"] == lab for m in mc])),
                        regret_p50_p95=np.percentile(g, [50, 95]).tolist(), regret_max=float(g.max()))
    mcg = {k: np.percentile([m[k] for m in mc], [5, 50, 95]).tolist()
           for k in ("ss_lifecycle_mt", "ss_avoided_mt", "ss_reduction_pct", "ss_abatement_2025_eur_t")}
    hub = smr_hub_flows()
    json.dump(dict(assumptions=A, smr_hub_flows=hub, summary=summ, detail=det, monte_carlo=mcs, monte_carlo_ghg=mcg,
                   note="Completed-system design search on the learning-case national LP; vehicle premia enter only the system boundary."),
              open(OUT / "sweetspot_results.json", "w"), indent=1, default=float)
    for k, v in mcs.items():
        print(f"MC {k:24s} {v['design']} p50 {v['p5_p50_p95'][1]:6.2f} win {v['win_share']:.2f} regret p95 {v['regret_p50_p95'][1]:.2f}")
    return summ, det


if __name__ == "__main__":
    main()
