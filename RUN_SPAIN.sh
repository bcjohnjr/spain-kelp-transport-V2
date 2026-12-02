#!/bin/sh
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python v14_model.py
python v14_prices.py
python v15_model.py
python v15_figures.py
python v15_graphical_abstract.py
python v16_benefits.py
python v16_figures.py
python v17_retention.py
python v17_figures.py
python v18_primary.py
python v18_figures.py
python v18_marine_automation.py
python v20_model.py
python v20_figures.py
python v21_screens.py
python v23_balances.py
python -m unittest -v test_spain test_v11 test_v12 test_v12_prices test_v14 test_v15 test_v16 test_v17 test_v18 test_v20 test_v21 test_v23

rm -f Graphical_Abstract.svg Graphical_Abstract.tif Graphical_Abstract_V17.svg Graphical_Abstract_V17.tif Graphical_Abstract_V18.svg Graphical_Abstract_V18.tif
