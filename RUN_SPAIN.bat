@echo off
cd /d "%~dp0"
set OPENBLAS_NUM_THREADS=1
set OMP_NUM_THREADS=1
python v14_model.py || exit /b 1
python v14_prices.py || exit /b 1
python v15_model.py || exit /b 1
python v15_figures.py || exit /b 1
python v15_graphical_abstract.py || exit /b 1
python v16_benefits.py || exit /b 1
python v16_figures.py || exit /b 1
python v17_retention.py || exit /b 1
python v17_figures.py || exit /b 1
python v18_primary.py || exit /b 1
python v18_figures.py || exit /b 1
python v18_marine_automation.py || exit /b 1
python v20_model.py || exit /b 1
python v20_figures.py || exit /b 1
python v21_screens.py || exit /b 1
python v23_balances.py || exit /b 1
python -m unittest -v test_spain test_v11 test_v12 test_v12_prices test_v14 test_v15 test_v16 test_v17 test_v18 test_v20 test_v21 test_v23 || exit /b 1

del /q Graphical_Abstract.svg Graphical_Abstract.tif Graphical_Abstract_V17.svg Graphical_Abstract_V17.tif Graphical_Abstract_V18.svg Graphical_Abstract_V18.tif 2>nul
