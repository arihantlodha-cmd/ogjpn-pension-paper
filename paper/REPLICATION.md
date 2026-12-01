# Run order for the pension paper

A UN WPP API token is needed for demographics. Run one job at a time. Each step names the code it ran on
(OG-JPN branch `ageing-lab` / OG-Core).

0. (Set `OGJPN_RUN_DIR=~/ageing-lab/output/runs` for every step that solves a transition.) First solutions, used only to report how far the solver changes move results (OG-JPN a66d871 for the three
   transition scripts, 38502f0 for the closure script / OG-Core ffcb9ce0): run the four transition scripts listed in
   `code/rerun_all_tpi.sh` with PYTHONPATH pointing at OG-Core ffcb9ce0, then move `output/runs` to
   `output/runs_unfixed`. Some households in these runs are unconverged; no paper number other than the comparison
   comes from them.
1. Steady-state sensitivity grid (OG-JPN a0b0b08 / ffcb9ce0):
   `python scripts/sensitivity_ss.py --out ~/ageing-lab/output/m1` (17 settings, 51 reform solutions), then
   `python code/m1_report.py`.
2. Foreign-share check (OG-JPN e6c9e11 / ffcb9ce0):
   `python scripts/sensitivity_ss.py --only default,zeta_D_low,zeta_D_high --out ~/ageing-lab/output/m2/zeta`
3. Transitions (OG-JPN 38502f0 / d7350be1): `sh code/rerun_all_tpi.sh`.
4. The two 10 percent benefit-cut runs (OG-JPN 38502f0 / 2601205d): `code/resolve_rr90_dense.py`.
5. Pension-age reforms that protect pensions in payment (OG-JPN 535940a / OG-Core 2601205d). Run from
   ~/OG-JPN, in the `ogcore-dev` conda environment:

       export OGJPN_RUN_DIR=$HOME/ageing-lab/output/runs PYTHONPATH=$HOME/OG-Core-runs:$HOME/OG-JPN
       python scripts/grandfather_experiment.py
       python scripts/grandfather_experiment.py --hold-theta
   Then the slide baseline runs (OG-JPN 0af763b), same environment: `python scripts/slide_experiment.py`.
6. Checks (any OG-Core above, only reads pickles): `code/euler_check.py` (all household errors below 1e-5),
   `code/rc_check.py`.
7. Numbers, tables, figures (OG-JPN 38502f0 / 2601205d): `code/m2_numbers.py` (refuses unconverged runs),
   `code/m2_calib.py`, `code/m2_figures.py`.
8. `cd paper && tectonic main.tex`.

The results come from the commits listed above, not from a single released OG-Core version.
