# When does the lane change start?

**Predicted 9.10 s · Observed 9.10 s**  
BMW’s [OpenSCENARIO 4.4_1 template](https://github.com/openMSL/sl-3-1-osc-alks-scenarios/blob/b49dc1dd1750692502c3fc98436f19c6a16ee9f1/logical_scenarios/concrete_scenarios/alks_scenario_4_4_1_cut_in_no_collision_template.xosc) in openMSL implements a cut-in example for UN Regulation No. 157, Annex 5. The 30 m threshold comes from this example.

## What the simulator measures

The ego vehicle starts at 60 km/h and the adjacent vehicle at 40 km/h. The scenario places their reference points 85.5556 m apart along the road. The trigger uses `RelativeDistanceCondition` with `freespace="true"` and `rule="lessThan"`. I therefore measured the clearance from the ego vehicle’s front bumper to the other vehicle’s rear bumper.

The two bounding boxes have the same longitudinal offset and are each 5 m long. The offsets cancel, leaving one vehicle length to subtract.

```text
Initial clearance   = 85.5556 − 5.0000         = 80.5556 m
Closing speed       = (60 − 40) / 3.6          =  5.5556 m/s
Time to 30 m        = (80.5556 − 30) / 5.5556 ≈  9.10 s
```

Using reference points alone would give 10.00 s. That 0.90 s difference is 90 simulation steps.

## Check against the run

I reconstructed the bumper positions from the six-decimal CSV coordinates.

| Simulation time | Clearance | Observation |
| ---: | ---: | --- |
| 9.09 s | 30.055552 m | The lane-change action has not started. |
| 9.10 s | 29.999996 m | The log records the start of `CutInAction`. |

The event log rounds the distance to 30.00 m. The coordinates explain why a strict less-than trigger can fire on that sample. The 10 ms step limits the timing precision.

The controller activation was logged at 3.00 s. No contact was recorded through 21.85 s. This check covers one scenario with its default parameters and cannot establish regulatory compliance.

[Run the check](README.md#repeat-the-three-runs) · [Event data](events.csv) · [Compare the headway experiment](headway.md)
