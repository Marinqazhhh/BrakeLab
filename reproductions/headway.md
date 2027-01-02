# Does later contact mean a lower closing speed?

**In this example, contact occurred 2.84 s later at a closing speed that was 3.32 m/s higher.**

I replayed [esmini’s cut-in example](https://github.com/esmini/esmini/blob/v3.13.0/resources/xosc/cut-in.xosc) and changed only `HeadwayTime_Brake` from 0.7 s to 1.1 s. The overtaking vehicle cuts in and then brakes. The ego vehicle holds 30 m/s in both runs.

![Closing speed over time. First contact occurs at 12.44 s and 12.80 m/s for the 0.7 s trigger, versus 15.28 s and 16.12 m/s for 1.1 s.](headway.svg)

## What changed

Both lane changes start at 6.24 s. The trigger measures time headway from Ego to OverTaker and fires when it **exceeds** the threshold. While the overtaker pulls ahead at 36 m/s, it takes longer to build the larger headway. Its braking action starts 2.01 s later.

| Headway threshold | Brake start | First contact | Overtaker speed at contact | Ego minus overtaker |
| ---: | ---: | ---: | ---: | ---: |
| 0.7 s | 7.74 s | 12.44 s | 17.20 m/s | 12.80 m/s |
| 1.1 s | 9.75 s | 15.28 s | 13.88 m/s | 16.12 m/s |

## Cross-check

The larger initial gap at braking gave the overtaker **0.83 s more time to decelerate** before contact. With a constant 4 m/s² deceleration, that accounts for the change in speed difference.

```text
Time under braking   12.44 − 7.74 = 4.70 s     15.28 − 9.75 = 5.53 s
Change in speed      4 × (5.53 − 4.70) = 3.32 m/s
```

I matched the first collision event to the first flagged CSV sample. The plotted quantity is the signed difference between the two reported speeds. It is negative while the overtaker pulls away. Both traces end at first detected overlap.

This experiment changes the overtaker’s behaviour. It does not evaluate an ego braking controller. For this scenario I would report both time to first contact and speed difference at contact.

[Run the check](README.md#repeat-the-three-runs) · [Event data](events.csv) · [Compare the BMW trigger](alks.md)
