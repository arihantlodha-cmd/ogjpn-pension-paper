"""List the periods where a TPI solution's resource-constraint error exceeds 1e-6.

Usage: python code/rc_check.py RUN_DIR [RUN_DIR ...]   (dirs under output/runs/)
"""
import os
import pickle
import sys

import numpy as np

RUNS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "output", "runs")
for d in sys.argv[1:]:
    with open(os.path.join(RUNS, d, "TPI", "TPI_vars.pkl"), "rb") as f:
        v = pickle.load(f)
    rc = np.abs(np.asarray(v["resource_constraint_error"], float))
    bad = np.where(rc > 1e-6)[0]
    print(d, "periods >1e-6:", bad.tolist(), "max:", f"{rc.max():.2e}")
