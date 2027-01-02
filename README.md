# BrakeLab

**How much does timing matter in automatic emergency braking?** BrakeLab simulates two vehicles in a single lane and compares braking policies on the same lead-vehicle trajectories. It separates the controller's sampling clock from the physical times of brake onset, stopping and first contact.

In one hard-stop case, the ego vehicle stopped **43 cm short** when it sampled every 100 ms. At 125 ms it hit the lead vehicle at **1.00 m/s** relative speed. The actuator delay stayed fixed. The difference came from when the controller first observed the threshold crossing.

![Signed stopping margins at six sampling periods, with first contact at 125 and 150 ms](results/sampling.svg)

At 110 ms the controller caught the threshold *earlier* than at 100 ms. For this single event, sample alignment matters. [See the six runs](results/sampling.csv) and [check the timing calculation](METHODS.md#sampling-study).

## Reproduce the results

Python 3.12 and its standard library are sufficient. From the repository root, run

```bash
python run.py
python -m unittest -v
python run.py --case C051
```

Open `results/BrakeLab.html` locally to compare all 510 configurations. The last command also produces a time series in `results/C051.csv`. The two files are generated on demand. The checked-in summary tables let readers inspect the results without running code.

## Earlier braking trades fewer contacts for more interventions

The paired sweep uses a fixed 100 ms sample period. Every configuration runs with coasting, a 1.5 s time-to-collision (TTC) threshold and a 2.5 s threshold. The six-run sampling study above is separate.

| Policy | Configurations | Contacts | Brake onsets | Extra interventions |
|---|---:|---:|---:|---:|
| Coast | 510 | 324 | 0 | 0 |
| TTC ≤ 1.5 s | 510 | 263 | 327 | 6 |
| TTC ≤ 2.5 s | 510 | 112 | 339 | 18 |

Increasing the threshold prevented contact in **151 matched configurations**. None changed in the opposite direction. It also led to **12 additional interventions** where the coasting vehicle would have stayed clear throughout the simulated window. The count alone cannot establish whether those interventions were justified.

[Aggregate results](results/summary.csv) · [Paired cases](results/paired.csv) · [All 1,530 runs](results/runs.csv)

### Three cases to inspect

| ID | Change | Observation |
|---|---|---|
| C051 | Raise the threshold from 1.5 to 2.5 s | A 10.30 m/s contact becomes a stop with 0.43 m left. |
| C052 | Increase the actuator delay from 0.2 to 0.5 s relative to C051 | Even the earlier policy makes contact, at 8.83 m/s. |
| C247 | Let the lead car slow down and recover | Coasting retains 8 m. The 2.5 s policy still brakes. |

The default IDs follow the order of [grid.json](grid.json). After a grid change, look up each configuration again in the paired table.

## OpenSCENARIO reproductions

These two cut-in studies run in esmini, separately from the Python sweep above.

- [BMW / openMSL cut-in](reproductions/alks.md) — Check the 9.10 s lane-change trigger using bumper clearance.
- [Braking headway](reproductions/headway.md) — Explain why later contact coincided with a larger speed difference.

[Replay both studies](reproductions/README.md) · [Measured events](reproductions/events.csv)

## Code and scope

- [model.py](model.py) implements the controller, motion updates and within-step contact detection.
- [run.py](run.py) builds the paired sweep, case traces and [offline viewer](viewer.html.in).
- [sensitivity.py](sensitivity.py) reproduces the fixed C051 sampling study and generates the figure.
- [Physics tests](test_lab.py) and [sampling tests](test_sampling.py) check analytical cases, grid invariants and exported fields.
- [Methods and limitations](METHODS.md) document assumptions, KPI definitions and the optional XML experiment.

This is an AI-assisted simulation study using synthetic scenarios. The counts depend on the chosen grid. There is no calibration against road data and no claim of real-world safety performance.
