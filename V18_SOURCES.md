# V18 sources and assumptions

- Retained-fleet baseline: v17_retention.py; v18_primary.py regenerates 74 deterministic pairs and vehicle/price sensitivities. The existing V17 ensemble is the primary ensemble. All prices and nuclear assumptions otherwise unchanged.
- Grid Harvester: inherited harvester_slurry.py and harvester_turns.py; integrated_sweetspot.py A[harvester]. Reproduces the earlier engineering graph with extra adverse cases. Calibration values, slurry rheology, fairing, operating hours and throughput are assumptions, not validation. No new credit.
- Utility drones: inherited integrated_sweetspot.py A[drones] and drones_optimum, captured on the retained-fleet solution. Cost and avoided expense assumptions are not market quotes.
- Stenius et al. (2022), Sensors 22, 5064, doi:10.3390/s22135064, https://pubmed.ncbi.nlm.nih.gov/35808560/ : research precedent for underwater seaweed farm inspection, not evidence for the modeled cost or productivity.
