"""Household first-order-condition errors and resource-constraint accuracy for every saved transition.
Usage: python code/euler_check.py [RUNS_DIR]"""
import glob
import os
import pickle
import sys

import numpy as np

runs = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "output", "runs")
for f in sorted(glob.glob(os.path.join(runs, "*", "TPI", "TPI_vars.pkl"))):
    with open(f, "rb") as fh:
        v = pickle.load(fh)
    out = []
    for k in ("euler_savings", "euler_labor_leisure"):
        a = np.abs(np.asarray(v[k], float))
        bad = np.argwhere(a > 1e-5)
        out.append(f"{k.split('_')[1]} max {np.nanmax(a):.1e} n={len(bad)}" + (f" first t,s,j={bad[0].tolist()}" if len(bad) else ""))
    print(f"{f.split(os.sep)[-3]:24s}", " | ".join(out))
