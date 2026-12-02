#!/bin/sh
set -eu
cd "$(dirname "$0")"
python spain_htl.py
python v11_model.py
python v11_restoration.py
python v11_additional.py
python v11_figures.py
python -m unittest -v test_spain test_v11
python v12_model.py
python v12_current_prices.py
python v12_figures.py
python v12_price_figure.py
python -m unittest -v test_v12 test_v12_prices
