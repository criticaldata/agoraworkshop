# Received uptake • prospective synthetic checks

Run from this directory with Python 3.11+, NumPy 2.3.5 and Matplotlib 3.10.8 (tested versions).

    python -m unittest -v
    python reproduce.py

Outputs in the current directory are overwritten. sensitivity.csv contains exact trinomial results and seeded simulations. coverage.csv gives a discrete null reference bound and its coverage under dependence, not confidence intervals for a workshop. sensitivity.svg and sensitivity.png show the four diagnostics. No network calls or annotation files are needed.

For data requirements, scenarios and interpretation see ../../docs/research/uptake.md.
