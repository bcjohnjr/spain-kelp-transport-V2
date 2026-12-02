"""Figures for the integrated cost sweet spot (reads outputs/sweetspot/*)."""
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

import integrated_sweetspot as I

HERE = Path(__file__).resolve().parent
D = HERE / "outputs" / "sweetspot"
FIG = D / "figures"; FIG.mkdir(exist_ok=True)
C = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
INK, INK2, GRID = "#0b0b0b", "#52514e", "#d9d8d4"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7.5, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.titlesize": 8.5, "axes.titleweight": "bold", "axes.titlelocation": "left", "legend.frameon": False,
                     "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.5, "axes.axisbelow": True, "savefig.dpi": 300})
BLUES = LinearSegmentedColormap.from_list("b", ["#e8f1fb", "#9cc3ef", "#2a78d6", "#123f75"])
G = pd.read_csv(D / "sweetspot_grid.csv")
R = json.load(open(D / "sweetspot_results.json"))
S = R["summary"]["central"]["system_optimum"]


def save(fig, name):
    fig.savefig(FIG / f"{name}.png", bbox_inches="tight"); fig.savefig(FIG / f"{name}.pdf", bbox_inches="tight"); plt.close(fig)


def fig1():
    c = G[G.case == "central"]
    fig = plt.figure(figsize=(7.2, 5.6))
    gs = fig.add_gridspec(2, 2, height_ratios=[1, 1], hspace=0.5, wspace=0.5)
    ax = fig.add_subplot(gs[0, 0])
    sub = c[c.rail_tranche == S["rail_tranche"]].pivot(index="smr_hubs", columns="ers_km", values="system_beur")
    im = ax.imshow(sub.values, origin="lower", aspect="auto", cmap=BLUES.reversed(),
                   extent=[-250, 7250, -1.5, 73.5], vmin=sub.values.min(), vmax=sub.values.min() + 8)
    ax.grid(False)
    ax.plot(S["ers_km"], S["smr_hubs"], marker="*", ms=11, color="white", mec=INK, mew=0.8)
    pl = c[(c.rail_tranche == S["rail_tranche"]) & (c.system_beur <= S["system_beur"] * 1.002)]
    ax.scatter(pl.ers_km, pl.smr_hubs, s=6, color=INK, lw=0, label="within 0.2% of minimum")
    ax.set_xlabel("Motorway catenary (route-km)"); ax.set_ylabel("SMR heat-cascade hubs")
    cb = fig.colorbar(im, ax=ax, fraction=0.05, pad=0.02); cb.set_label("System cost (€ bn yr⁻¹)"); cb.outline.set_visible(False)
    ax.legend(loc="upper right", fontsize=6.3, handletextpad=0.2)
    ax.set_title("a  Cost landscape (rail tranche R1)")
    ax = fig.add_subplot(gs[0, 1])
    for r, col in zip(range(4), C):
        q = c[(c.smr_hubs == 0) & (c.rail_tranche == r)].sort_values("ers_km")
        ax.plot(q.ers_km, q.system_beur, "-", lw=2, color=col, label=["No rail shift", "R1 (+6% of truck energy)", "R1+R2 (+15%)", "R1–R3 (+25%)"][r])
    ax.axvline(S["ers_km"], color=INK2, lw=0.8, ls=":")
    ax.set_xlabel("Motorway catenary (route-km)"); ax.set_ylabel("System cost (€ bn yr⁻¹)")
    ax.legend(fontsize=6.3, loc="upper right"); ax.set_title("b  Catenary and rail tranches (no SMR hubs)")
    ax = fig.add_subplot(gs[1, :])
    det = R["detail"]; ref = det["reference_no_additions"]; ss = det["sweet_spot"]
    # stepwise from reference to sweet spot
    steps = [("Reference\n(design rules,\nno additions)", ref["system_beur"])]
    e = I.evaluate(0, S["ers_km"], 0); r1 = I.evaluate(0, S["ers_km"], S["rail_tranche"])
    steps += [("+ 3,000 km\ncatenary", e["system_beur"]), ("+ rail\ntranche R1", r1["system_beur"]),
              ("+ 36 SMR\ncascade hubs", ss["system_beur"])]
    xs = np.arange(len(steps) + 1)
    prev = steps[0][1]
    B0 = 50.0
    ax.bar(0, prev - B0, bottom=B0, color=C[0], width=0.62); ax.text(0, prev + 0.3, f"{prev:.2f}", ha="center", color=INK)
    for i, (lab, v) in enumerate(steps[1:], start=1):
        d = v - prev
        ax.bar(i, d if abs(d) > 0.06 else (-0.06 if d < 0 else 0.06), bottom=prev, color=C[2] if d < 0 else C[1], width=0.62)
        ax.text(i, max(prev, v) + 0.3, f"{d:+.2f}", ha="center", color=INK)
        prev = v
    ax.bar(len(steps), ss["system_beur"] - B0, bottom=B0, color=C[0], width=0.62)
    ax.text(len(steps), ss["system_beur"] + 0.3, f"{ss['system_beur']:.2f}", ha="center", color=INK)
    # split of the sweet-spot total
    bot = 0
    for lab, val, col in (("Energy supply incl. SMR, catenary, rail, drones", ss["supplier_beur"], C[0]),
                          ("Co-product margins (subtracted)", -(ss["salmon_margin_beur"] + ss["cascade_credit_beur"] + ss["seabass_credit_beur"]), C[3]),
                          ("Vehicle purchase premia", ss["vehicle_premia_beur"], C[6])):
        pass
    ax.axhline(ss["fossil_oct2026_beur"], color=INK, ls="--", lw=0.9)
    ax.text(len(steps) + 0.45, ss["fossil_oct2026_beur"], "fossil, Oct 2026\n(same service)", va="center", fontsize=6.3, color=INK2)
    ax.text(-0.55, B0 + 0.4, f"axis starts at €{B0:.0f} bn; 2025-price fossil comparator €{ss['fossil_2025_beur']:.1f} bn", fontsize=6.0, color=INK2)
    ax.set_xticks(xs); ax.set_xticklabels([s[0] for s in steps] + ["Sweet spot"], fontsize=6.6)
    ax.set_xlim(-0.6, len(steps) + 1.4); ax.set_ylim(B0, 69)
    ax.set_ylabel("System cost (€ bn yr⁻¹)")
    ax.set_title("c  From the design-rule reference to the sweet spot (energy supply − co-products + vehicle premia)")
    save(fig, "Figure_1_cost_sweet_spot")


def fig2():
    c = G[(G.case == "central") & (G.smr_hubs == S["smr_hubs"]) & (G.rail_tranche == S["rail_tranche"])].sort_values("ers_km")
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.9), gridspec_kw={"wspace": 0.95, "width_ratios": [1, 1.15]})
    ax = axs[0]
    layers = [("Battery-electric", c.bet_service_twh, C[0]), ("Catenary-hybrid", c.ers_service_twh, C[2]),
              ("Drop-in / ED95 trucks", c.truck_liquid_twh, C[1]), ("Electrified rail", c.rail_service_twh, C[6])]
    ax.stackplot(c.ers_km, *[l[1] for l in layers], colors=[l[2] for l in layers], labels=[l[0] for l in layers],
                 edgecolor="white", linewidth=0.6)
    ax.axvline(S["ers_km"], color=INK, lw=0.8, ls=":")
    ax.set_xlabel("Motorway catenary (route-km)"); ax.set_ylabel("Heavy-truck service (TWh diesel-eq. yr⁻¹)")
    ax.legend(fontsize=6.0, loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=2); ax.set_title("a  Heavy-freight service mix")
    ax = axs[1]
    lab = {"central": "Central", "smr_cost_high": "SMR cost high", "smr_cost_low": "SMR cost low",
           "cascade_downside": "Cascade downside", "cascade_upside": "Cascade upside", "ers_cost_high": "Catenary €4.0M km⁻¹",
           "ers_cost_low": "Catenary €1.5M km⁻¹", "truck_premia_low": "Truck premia low", "truck_premia_high": "Truck premia high",
           "rail_capex_x1.5": "Rail capex ×1.5", "rail_logistics_saving": "Rail logistics −€33 MWh⁻¹",
           "rail_logistics_penalty": "Rail logistics +€33 MWh⁻¹", "finance_7pct": "Finance 7%", "kelp_yield_15": "Kelp 15 t ha⁻¹ yr⁻¹",
           "no_salmon_margin": "No salmon margin", "kelp_area_30000": "Kelp ceiling 30,000 km²",
           "ers_not_liquid_capable": "Catenary trucks not liquid-capable", "open_rules_methane_allowed": "Open rules (methane allowed)"}
    rows = [(lab[k], v["saving_vs_reference_beur"], v["system_optimum"]) for k, v in R["summary"].items()]
    rows.sort(key=lambda r: r[1])
    y = np.arange(len(rows))
    ax.barh(y, [r[1] for r in rows], color=C[0], height=0.62)
    for yy, r in zip(y, rows):
        o = r[2]
        ax.text(r[1] + 0.15, yy, f"N={o['smr_hubs']}, K={o['ers_km']/1000:.1f}k, R{o['rail_tranche']}", va="center", fontsize=5.6, color=INK2)
    ax.set_yticks(y); ax.set_yticklabels([r[0] for r in rows], fontsize=6.0)
    ax.set_xlabel("Sweet-spot saving vs reference (€ bn yr⁻¹)"); ax.set_xlim(0, 13.5)
    ax.set_title("b  Location and value of the optimum")
    save(fig, "Figure_2_roads_rail_sensitivity")


def fig3():
    fl = R["smr_hub_flows"]; A = R["assumptions"]
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.8), gridspec_kw={"wspace": 0.35, "width_ratios": [1.05, 1]})
    ax = axs[0]
    th = fl["thermal_twh"] * 1000
    parts = [("HTL heat", fl["htl_twh"] * 1000, C[1]), ("Electricity", fl["el_twh"] * 1000, C[0]),
             ("MED → greenhouses", 44.6, C[5]), ("MED → prawns", 25.0, C[2]), ("MED → dryers", 18.0, C[3]),
             ("Unused MED heat", 22.65, "#b7b6b0")]
    used = sum(p[1] for p in parts)
    parts.append(("Rejected", th - used, "#e4e3df"))
    left = 0
    for lab_, v, col in parts:
        ax.barh(0, v, left=left, color=col, height=0.5, edgecolor="white", linewidth=1.2)
        if v > 40:
            ax.text(left + v / 2, 0, f"{v:.0f}", ha="center", va="center", color="white" if col not in ("#e4e3df", "#b7b6b0", C[3]) else INK, fontsize=6.5)
        left += v
    ax.set_yticks([]); ax.set_xlabel("GWh yr⁻¹ per 140-MWth hub (90% capacity factor)")
    ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=p[2]) for p in parts], labels=[p[0] for p in parts],
              fontsize=6.0, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.32))
    ax.set_title("a  One hub's heat cascade"); ax.grid(False)
    ax.set_ylim(-0.6, 0.6)
    ax = axs[1]
    cases = [("central", "Central", C[0]), ("smr_cost_low", "SMR cost low", C[2]), ("smr_cost_high", "SMR cost high", C[1]),
             ("cascade_upside", "Cascade upside", C[5]), ("cascade_downside", "Cascade downside", C[3]), ("finance_7pct", "Finance 7%", C[7])]
    for k, l, col in cases:
        q = G[(G.case == k) & (G.ers_km == S["ers_km"]) & (G.rail_tranche == S["rail_tranche"])].sort_values("smr_hubs")
        ax.plot(q.smr_hubs, q.system_beur - q.system_beur.iloc[0], "-", lw=2, color=col, label=l)
    ax.axhline(0, color=INK, lw=0.7)
    ax.set_xlabel("SMR heat-cascade hubs"); ax.set_ylabel("Change in system cost vs no hubs (€ bn yr⁻¹)")
    ax.legend(fontsize=6.0, loc="upper left"); ax.set_title("b  Hub value (3,000 km catenary, R1)")
    save(fig, "Figure_3_smr_heat_cascade")


def fig4():
    det = R["detail"]; ss = det["sweet_spot"]; dr = ss["drones"]
    fig, axs = plt.subplots(1, 3, figsize=(7.4, 3.0), gridspec_kw={"wspace": 0.5, "width_ratios": [1, 1.25, 1.05]})
    ax = axs[0]
    rho = np.linspace(0, 4, 200); B = dr["saturation_benefit_eur_km2"]; cu = dr["unit_cost_eur_yr"]
    ben = B * (1 - np.exp(-rho / 1.0)) / 1000; cost = rho * cu / 1000
    ax.plot(rho, ben, color=C[2], lw=2, label="Avoided reseeding and support fuel")
    ax.plot(rho, cost, color=C[1], lw=2, label="Drone cost (capital, upkeep, power)")
    ax.plot(rho, ben - cost, color=C[0], lw=2, label="Net")
    ax.plot(dr["per_km2"], (B * (1 - math.exp(-dr["per_km2"])) - dr["per_km2"] * cu) / 1000, "o", ms=6, color=C[0], mec="white")
    ax.set_xlabel("Utility drones per km² of kelp"); ax.set_ylabel("€ thousand km⁻² yr⁻¹")
    ax.legend(fontsize=5.4, loc="upper left", bbox_to_anchor=(-0.25, -0.2)); ax.set_title("a  Utility-drone density")
    ax = axs[1]
    labs = [("open_least_cost_rules_off", "Open,\nno adds"), ("reference_no_additions", "Rules,\nno adds"),
            ("best_without_smr", "No\nSMR"), ("sweet_spot", "Sweet\nspot")]
    x = np.arange(len(labs))
    comp = [("Energy supply", lambda d: d["lp_energy_beur"] + d["drones_net_beur"], C[0]),
            ("SMR hubs (fixed)", lambda d: d["smr_fixed_beur"], C[1]),
            ("Catenary + rail infrastructure", lambda d: d["ers_infra_beur"] + d["rail_infra_beur"], C[2]),
            ("Vehicle purchase premia", lambda d: d["vehicle_premia_beur"], C[6])]
    bot = np.zeros(len(labs))
    for name, f, col in comp:
        v = np.array([f(det[k]) for k, _ in labs])
        ax.bar(x, v, bottom=bot, color=col, width=0.6, label=name, edgecolor="white", linewidth=0.8)
        bot += v
    cr = np.array([det[k]["salmon_margin_beur"] + det[k]["cascade_credit_beur"] + det[k]["seabass_credit_beur"] for k, _ in labs])
    ax.bar(x, -cr, color=C[3], width=0.6, label="Co-product margins (credit)")
    for xi, k in zip(x, labs):
        ax.text(xi, bot[xi] + 0.8, f"{det[k[0]]['system_beur']:.1f}", ha="center", color=INK, fontsize=6.8)
    ax.axhline(ss["fossil_oct2026_beur"], color=INK, ls="--", lw=0.9); ax.text(-0.45, ss["fossil_oct2026_beur"] + 1.2, "fossil, Oct 2026", fontsize=6, ha="left", color=INK2)
    ax.axhline(ss["fossil_2025_beur"], color=INK2, ls=":", lw=0.9); ax.text(-0.45, ss["fossil_2025_beur"] + 1.2, "fossil, 2025", fontsize=6, ha="left", color=INK2)
    ax.set_xticks(x); ax.set_xticklabels([l for _, l in labs], fontsize=6.3)
    ax.set_ylabel("€ bn yr⁻¹"); ax.set_ylim(-2, 76)
    ax.legend(fontsize=5.4, loc="upper left", ncol=2, bbox_to_anchor=(0.0, -0.2))
    ax.set_title("b  Cost ledger by design")
    ax = axs[2]
    fos = det["sweet_spot"]["fossil_lifecycle_mt"]
    low = np.array([det[k]["lifecycle_mt"] for k, _ in labs])
    lo = np.array([det[k]["lifecycle_low_mt"] for k, _ in labs]); hi = np.array([det[k]["lifecycle_high_mt"] for k, _ in labs])
    xx = np.arange(len(labs) + 1)
    ax.bar(0, fos, color="#8a8984", width=0.6)
    ax.text(0, fos + 4, f"{fos:.0f}", ha="center", fontsize=6.5, color=INK)
    ax.bar(xx[1:], low, color=C[2], width=0.6, yerr=[low - lo, hi - low], ecolor=INK2, capsize=2, error_kw={"lw": 0.8})
    for xi, k, v in zip(xx[1:], labs, hi):
        d = det[k[0]]
        ax.text(xi, v + 4, f"−{d['avoided_mt']:.0f}\n{d['reduction_pct']:.0f}%", ha="center", fontsize=5.6, color=INK)
    ax.set_xticks(xx); ax.set_xticklabels(["Fossil"] + [l.replace("\n", " ") for _, l in labs], fontsize=5.4, rotation=40, ha="right")
    ax.set_ylabel("Life-cycle GHG (Mt CO₂e yr⁻¹)"); ax.set_ylim(0, 205)
    ax.set_title("c  Emissions avoided"); ax.text(0.98, 0.98, "labels: Mt avoided,\n% reduction", transform=ax.transAxes, ha="right", va="top", fontsize=5.6, color=INK2)
    save(fig, "Figure_4_marine_drones_ledger")


def fig_seg():
    seg = R["detail"]["sweet_spot"]["ghg_by_segment"]
    names = {"ldv_gasoline": "Petrol cars", "ldv_diesel": "Diesel cars, vans", "hdv": "Heavy road", "offroad": "Off-road",
             "aviation": "Aviation", "shipping": "Shipping"}
    fig, ax = plt.subplots(figsize=(5.2, 2.7))
    ks = list(names); y = np.arange(len(ks))
    ax.barh(y + 0.18, [seg[k]["fossil_mt"] for k in ks], height=0.34, color="#8a8984", label="Fossil, same service")
    ax.barh(y - 0.18, [seg[k]["lowcarbon_mt"] for k in ks], height=0.34, color=C[2], label="Sweet spot")
    for yy, k in zip(y, ks):
        ax.text(seg[k]["fossil_mt"] + 0.8, yy + 0.18, f"−{seg[k]['avoided_mt']:.1f} Mt (−{seg[k]['reduction_pct']:.0f}%)", va="center", fontsize=6.2, color=INK)
    ax.set_yticks(y); ax.set_yticklabels([names[k] for k in ks]); ax.invert_yaxis()
    ax.set_xlabel("Screening life-cycle GHG (Mt CO₂e yr⁻¹)"); ax.set_xlim(0, 62); ax.legend(fontsize=6.3, loc="lower right")
    ax.set_title("Emissions by transport segment at the sweet spot")
    save(fig, "Supplementary_Figure_S21_ghg_by_segment")


def fig_mc():
    mc = pd.read_csv(D / "sweetspot_monte_carlo.csv")
    fig, ax = plt.subplots(figsize=(4.6, 2.6))
    labs = [("sweet_spot", "Sweet spot (36, 3,000 km, R1)", C[0]), ("sweet_spot_without_smr", "Without SMR", C[2]),
            ("ers_only", "Catenary only", C[3]), ("maximal_build", "Maximal build", C[1]), ("reference_no_additions", "Reference", C[7])]
    for k, l, col in labs:
        v = np.sort(mc[f"{k}_regret_beur"].values)
        ax.plot(v, np.linspace(0, 1, len(v)), lw=2, color=col, label=l)
    ax.set_xscale("symlog", linthresh=0.5); ax.set_xlabel("Regret vs best design in each draw (€ bn yr⁻¹)")
    ax.set_ylabel("Cumulative share of 500 draws"); ax.legend(fontsize=6.0, loc="lower right")
    ax.set_title("Design regret under joint uncertainty")
    save(fig, "Supplementary_Figure_S16_design_regret")




def fig5():
    T = pd.read_csv(D / "transition_integrated.csv")
    t = T[T.case == "integrated"]; nc = T[T.case == "without_catenary_and_rail"]
    ss = R["detail"]["sweet_spot"]
    fig, axs = plt.subplots(1, 3, figsize=(7.4, 3.4), gridspec_kw={"wspace": 0.6, "width_ratios": [1, 1, 1]})
    ax = axs[0]
    ax.plot(t.year, t.net_beur, color=C[0], lw=2, label="Integrated design")
    ax.plot(nc.year, nc.net_beur, color=C[1], lw=1.6, label="Without catenary and rail")
    ax.plot(t.year, t.fossil_oct2026_beur, color=INK, lw=1.2, ls="--", label="Fossil, Oct 2026 prices")
    ax.plot(t.year, t.fossil_2025_beur, color=INK2, lw=1.2, ls=":", label="Fossil, 2025 prices")
    ax.axhline(ss["supplier_beur"], color=C[2], lw=1.4, ls="-.", label="Completed sweet spot")
    ax.set_ylim(30, 80); ax.set_xlabel("Year"); ax.set_ylabel("Supplier cost, net (€ bn yr⁻¹)")
    ax.legend(fontsize=5.4, loc="upper left", bbox_to_anchor=(-0.25, -0.2), ncol=1); ax.set_title("a  Supplier cost")
    ax.set_xticks([2027, 2031, 2035, 2041])
    ax = axs[1]
    layers = [("Fossil", t.fossil_twh, "#8a8984"), ("E85 (blend)", t.e85_twh, C[3]), ("Battery cars and vans", t.bev_car_twh, C[0]),
              ("Battery trucks", t.truck_bet_twh, C[6]), ("Catenary hybrids", t.truck_ers_twh, C[2]), ("Rail freight", t.truck_rail_twh, C[4])]
    layers.append(("Other low-carbon fuels", t.service_total_twh - sum(l[1] for l in layers), "#d9d8d4"))
    ax.stackplot(t.year, *[l[1] for l in layers], colors=[l[2] for l in layers], labels=[l[0] for l in layers], edgecolor="white", linewidth=0.4)
    ax.set_xlabel("Year"); ax.set_ylabel("Service (TWh yr⁻¹)"); ax.set_title("b  Service by supply")
    ax.legend(fontsize=5.4, loc="upper left", bbox_to_anchor=(-0.25, -0.2), ncol=1); ax.set_xticks([2027, 2031, 2035, 2041])
    ax = axs[2]
    ax.fill_between(t.year, t.ghg_mt, t.fossil_comparator_ghg_mt, color=C[2], alpha=0.25, lw=0, label="Avoided")
    ax.plot(t.year, t.fossil_comparator_ghg_mt, color=INK, lw=1.2, ls="--", label="Fossil, same service")
    ax.plot(t.year, t.ghg_mt, color=C[2], lw=2, label="Integrated transition")
    for y in (2027, 2033, 2041):
        r = t[t.year == y].iloc[0]
        ax.annotate(f"{r.ghg_mt:.0f} Mt\n−{r.reduction_pct:.0f}%", (y, r.ghg_mt), textcoords="offset points",
                    xytext=(12 if y == 2027 else 0, -24 if y != 2041 else 10), ha="left" if y == 2027 else "center", fontsize=5.8, color=INK)
    ax.text(0.03, 0.04, f"2027–2041: {t.avoided_mt.sum():,.0f} Mt avoided ({100 * t.avoided_mt.sum() / t.fossil_comparator_ghg_mt.sum():.1f}%)",
            transform=ax.transAxes, fontsize=5.8, color=INK)
    ax.set_ylim(0, 215); ax.set_xlabel("Year"); ax.set_ylabel("Life-cycle GHG (Mt CO₂e yr⁻¹)")
    ax.legend(fontsize=5.4, loc="upper left", bbox_to_anchor=(-0.25, -0.2), ncol=1); ax.set_title("c  Emissions")
    ax.set_xticks([2027, 2031, 2035, 2041])
    save(fig, "Figure_5_transition_2027_2041")


def fig_yield():
    Y = pd.read_csv(D / "yield_sensitivity.csv"); YA = pd.read_csv(D / "yield_sensitivity_atlantic_only.csv")
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.8), gridspec_kw={"wspace": 0.35})
    ax = axs[0]
    ax.plot(Y.yield_t_ha, Y.opt_system_beur, "-o", color=C[0], lw=2, ms=4, label="Optimum, system cost")
    ax.plot(Y.yield_t_ha, Y.opt_supplier_beur, "-o", color=C[2], lw=2, ms=4, label="Optimum, supplier cost")
    ax.plot(YA.yield_t_ha, YA.opt_system_beur, "--", color=C[0], lw=1.4, label="Optimum, system cost, Atlantic only")
    ax.plot(Y.yield_t_ha, Y.reference_system_beur, "-", color=C[1], lw=1.4, label="No catenary or rail, system cost")
    ax.axhline(Y.fossil_oct2026_beur.iloc[0], color=INK, ls="--", lw=0.9); ax.text(5.5, Y.fossil_oct2026_beur.iloc[0] + 0.8, "fossil, Oct 2026", fontsize=6, color=INK2)
    ax.axhline(Y.fossil_2025_beur.iloc[0], color=INK2, ls=":", lw=0.9); ax.text(5.5, Y.fossil_2025_beur.iloc[0] + 0.8, "fossil, 2025", fontsize=6, color=INK2)
    ax.axvline(20, color=INK2, lw=0.6, ls=":")
    ax.set_xlabel("Atlantic kelp yield (dry t ha⁻¹ yr⁻¹)"); ax.set_ylabel("€ bn yr⁻¹"); ax.set_ylim(35, 80)
    ax.legend(fontsize=5.8, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=2); ax.set_title("a  Cost of the re-optimized design")
    ax = axs[1]
    ax.plot(Y.yield_t_ha, Y.opt_kelp_hc_twh, "-o", color=C[2], lw=2, ms=4, label="Kelp HTL drop-in")
    ax.plot(Y.yield_t_ha, Y.opt_efuel_ft_twh, "-o", color=C[1], lw=2, ms=4, label="Fischer–Tropsch e-fuel")
    ax.plot(YA.yield_t_ha, YA.opt_kelp_hc_twh, "--", color=C[2], lw=1.4, label="Kelp drop-in, Atlantic only")
    ax.plot(YA.yield_t_ha, YA.opt_efuel_ft_twh, "--", color=C[1], lw=1.4, label="E-fuel, Atlantic only")
    ax.annotate("93% of farm area\nin the Canary basin", (5.4, Y.opt_kelp_hc_twh.iloc[0]), xytext=(7.5, 85), fontsize=5.8, color=INK2,
                arrowprops=dict(arrowstyle="-", color=INK2, lw=0.6))
    ax.set_xlabel("Atlantic kelp yield (dry t ha⁻¹ yr⁻¹)"); ax.set_ylabel("TWh yr⁻¹"); ax.legend(fontsize=6, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=2)
    ax.set_title("b  Drop-in supply")
    save(fig, "Supplementary_Figure_S22_kelp_yield_completed_system")


if __name__ == "__main__":
    fig1(); fig2(); fig3(); fig4(); fig_mc(); fig_seg(); fig5(); fig_yield()
    print("figures written to", FIG)
