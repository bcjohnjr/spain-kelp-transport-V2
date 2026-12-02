# Spain transport energy model — V23.0

The public reproducibility release is a flat directory of source code, frozen input data, numerical outputs, figures and tests. The manuscript, cover letter, highlights, referee response and author declarations are distributed separately and are not part of this repository.

## Reproduction

Use Python 3.13 (the locked environment); from this directory run:

```sh
python -m pip install -r requirements-lock.txt
python verify_manifest.py
sh RUN_SPAIN.sh
```

Windows: `RUN_SPAIN.bat` (not tested on native Windows). **Verify the release manifest BEFORE running any regeneration.** The SHA-256 manifest attests to the untouched distribution, not to regenerated files. Figure metadata, font availability and CSV floating-point formatting can differ after regeneration. The pipeline does not require network access once dependencies are installed. `RUN_LEGACY.sh` is optional and regenerates earlier model outputs and figures; they are not current submission figures.

## V23 nutrient and soil-carbon balances, restored illustrations

`v23_balances.py` reconstructs the exact N/P/K and retained-carbon proxy ledgers from `v14_allocations.csv` and checks the optimistic residue inputs against `v20_scenarios.csv`. The conditional bamboo ledger is reconstructed separately from V12. It writes `v23_npk_balance.csv`, `v23_soil_carbon_balance.csv`, Fig8 and Fig9 (RGB TIFF). `test_v23.py` checks mass closure and the carbon reference. These are reporting calculations, not a new national optimization or a credit for sequestration. FigS14, FigS15 and Fig10 are fixed author-provided explanatory artwork, converted without generative alteration. Fig10 is an earlier illustrative deployment concept with historical and conditional annotations, not the V23 optimum or a geographic siting result. The supplied harvesting chart rounds some values differently from the full reference CSV; use `v18_harvester_energy.csv` for exact numerical results and adverse cases. The primary runner generates TIFF figures only. The optional RUN_LEGACY script is historical and not required for current reproduction.

## V21 supplemental screens

The national optimization is unchanged from V20. `v21_screens.py` computes finite-difference bunker import parity and the truck energy screen; the V22 correction uses 10%, 10.3% and 13% dry-matter fractions for the Chilean kelp evidence CSV, with 10% the primary literature conversion and 13% a separate model assumption. `test_v21.py` verifies all four CSVs. The 20 dry t/ha/year design target remains unchanged. See `V22_SOURCES.md`. Use MANIFEST_SHA256.csv to identify the authoritative V23 release. The existing remote repository may retain additional historical files outside this manifest. Historical scripts and CSVs remain solely for required regression reproduction.

## V20 national optimization (unchanged)

`v20_model.py` regenerates 74 deterministic, 160 uncertainty and 21 additional retained-fleet pairs with the speculative utility-drone cost credit disabled for both arms. Vehicle premiums remain in the LP. The optimistic design is €54.184bn/year, the paired reference €55.681bn/year, and the ensemble median €84.101bn/year. All 160 draws reduce resource costs relative to the matched reference; 156 raise screening emissions; none beats the November petroleum comparator. The V18 drone-on result and engineering audit remain historical/sensitivity data only. `v20_figures.py` regenerates the current figures and graphical abstract. The nine `v20_*.csv` outputs include conditional price, vehicle and carbon comparisons and fixed-service import and truck-energy screens; these do not add new nationally optimized fuel or vehicle pathways. See `V20_SOURCES.md`. No Canadian calculation is part of this release.

## Historical regression inputs

- `v15_uncertainty.csv`: 160 reoptimized paired uncertainty draws with sampled kelp intensity applied in the LP proxy; prior values in `v14_*` comparison columns.
- `v15_kelp_ci.csv`: three paired carbon-intensity checks (22, 14 and 32 g/MJ).
- `v14_scenarios.csv`: retained 150 deterministic solutions; the row named `central` is the optimistic design, not an ensemble representative. V14 filenames and machine-readable identifiers are preserved for regression reproducibility.
- `v14_generation.csv`, `v14_kelp.csv`, `v14_vehicle.csv`, `v14_allocations.csv`: detailed deterministic ledgers.
- `v14_price_inputs.csv`, `v14_price_results.csv`, `v14_vehicle_parity.csv`: frozen market proxies and price comparisons; the precise Mediterranean historical series is unavailable.
- `Fig1`–`Fig5` and `Graphical_Abstract` RGB TIFF: historical figures (overwritten by V18). `v15_figures.py` and `v15_graphical_abstract.py` regenerate these. Older visual assets and logs are separately archived outside this public release. The original source scripts and data required for regression remain flat.

The sample is an assumption ensemble, not a statistically calibrated forecast. All draws save versus their matched low-carbon references, 157 increase screening emissions, and none beats the late-November petroleum comparator. The optimistic design (€54.19bn/year) is below the ensemble minimum; its favorable petroleum snapshot is conditional. The sampled kelp coefficient now enters the LP proxy, which still differs from exact lifecycle accounting. See `V15_SOURCES.md` and prior source ledgers for provenance and limitations. No geographical siting, field validation or hourly dispatch feasibility is established.

## V16 national benefit extension

`python v16_benefits.py` uses frozen V15 transport outputs, the original hub seasonal profiles and a monthly LP to maximize irrigation hectares given available grade-compatible heat, distillation plant capacity and cyclic storage. `python v16_figures.py` creates Fig6. The transport LP is unchanged. 12 seasonal cases, 144 monthly rows, 320 transport benchmark comparisons, market elasticity sensitivities, selected operating-workforce requirements and a conventional uranium-demand proxy are published in `v16_*.csv`. The full runner regenerates V14/V15 outputs before the new module. The short runner commands above can reproduce V16 alone without rerunning transport. All new food/water/employment estimates are conditional, not empirical or geographically resolved; no new fuel production or food emissions is added to the transport ledger. The optional financial adjustment removes the original cascade credit before adding an explicit margin. See V16_SOURCES.md.

## V17 historical retained-reactor extension

`python v17_retention.py` runs 21 paired deterministic scenarios and 160 paired retained-fleet stress draws (362 LP solves), six seasonal water configurations, a carbon cash screen, reactor and low-grade heat/cooling tower resource ledgers. All seven units remain operational exogenously; the available transport share is costed at an opportunity price and remaining generation is reserved for other grid users. No existing power is free. Steam offsets only a limited eligible SOEC preheat duty; high-temperature HTGR duties remain. Partial bunker scenarios retain fossil purchases and emissions, and compare only against the matching price vector. Maintenance and carbon cash screens are not main resource costs. `python v17_figures.py` produces Fig7 and Graphical_Abstract_V17; Fig1–5 and Fig6 preserve the no-allocation benchmark and ancillary screen. V17 output files: `v17_retention.csv`, `v17_uncertainty.csv`, `v17_reactors.csv`, `v17_water.csv`, `v17_water_monthly.csv`, `v17_carbon_cash.csv`, `v17_low_grade_heat.csv`, `v17_tower_capture.csv`. The V16 heat-grade assumption is a conditional screen rather than proof of direct condenser-driven MED. See V17_SOURCES.md. `RUN_SPAIN.sh` runs both inherited and new components. The final package distinguishes the old and new ensembles; the old files are necessary for reproducibility.

## V18 historical comparisons and automation

`v18_primary.py` regenerates 74 deterministic paired retained-fleet cases at 50% allocation and €45/MWh. The 160 V17 paired draws are retained for historical regression. `v18_figures.py` regenerates Fig1–5, Fig7 and Graphical_Abstract_V18, with Fig6 generated by V16. The historical zero-allocation outputs are regression data only. `v18_marine_automation.py` reruns the optimistic allocation, audits the inherited post-LP utility-drone optimum and produces three CSVs and supplementary FigS14–S16 (RGB TIFF; V23 preserves the supplied S14/S15 plates). No additional national Grid Harvester credit is taken. Drone de-credit and adverse benefit/capex cases are fixed-allocation sensitivities. Verify the untouched manifest before running; the runner removes superseded graphical abstracts after regeneration.
