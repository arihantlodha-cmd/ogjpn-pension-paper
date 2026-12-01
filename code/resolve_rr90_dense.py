"""Re-solve the 10 percent benefit cut (both fiscal rules) with a dense household Jacobian.

With the sparse-Jacobian household solver, one cohort (born in year 12, income group 1) does not converge in these two
runs even with the OG-Core PR #1294 retry. use_sparse_FOC_jac=False solves every household with dense finite
differences. Baselines are reused (their household errors are ~1e-12). OG-Core worktree also has the fresh-start retry (branch ageing-lab-runs), without which these two runs fail.

Run: OGJPN_RUN_DIR=~/ageing-lab/output/runs PYTHONPATH=~/OG-Core-runs:~/OG-JPN python code/resolve_rr90_dense.py
"""

import os
import sys

from dask.distributed import Client, LocalCluster
from ogcore import utils
from ogcore.parameters import Specifications

OGJPN = os.path.expanduser("~/OG-JPN")
sys.path[:0] = [os.path.join(OGJPN, "examples"), os.path.join(OGJPN, "scripts")]
import analysis_replacement_rate_tpi as rr  # noqa: E402  (also switches off the strict checks)
import closure_experiment as cl  # noqa: E402

from ogjpn import calibrate  # noqa: E402
from ogjpn.constants import START_YEAR  # noqa: E402

RUNS = os.environ["OGJPN_RUN_DIR"]


def init_dist(base_dir):
    p = utils.safe_read_pickle(os.path.join(base_dir, "model_params.pkl"))
    return p.initial_hhwealth_dist.tolist()


def main():
    cluster = LocalCluster(n_workers=2, threads_per_worker=1)
    client = Client(cluster)
    try:
        p0 = Specifications(baseline=True, num_workers=2)
        p0.update_specifications({"start_year": START_YEAR})
        calibrated = calibrate.Calibration(p0, use_demographics=True).get_dict()
        calibrated["use_sparse_FOC_jac"] = False
        base = os.path.join(RUNS, "ogjpn_rr_tpi_100")
        rr.solve_tpi(calibrated, 0.90, os.path.join(RUNS, "ogjpn_rr_tpi_90"), client, base, init_dist=init_dist(base))
        print("rr90 solved", flush=True)
        base = os.path.join(RUNS, "ogjpn_closure_base")
        cl.solve(calibrated, {"replacement_rate_adjust": [[0.9]]}, os.path.join(RUNS, "ogjpn_closure_rr90"), client,
                 baseline_dir=base, init_dist=init_dist(base))
        print("closure rr90 solved", flush=True)
    finally:
        client.close()
        cluster.close()


if __name__ == "__main__":
    main()
