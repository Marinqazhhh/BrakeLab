# Model and verification

[Back to BrakeLab](README.md)

## Inputs

Ego front starts at 0 m. The lead rear starts at the configured bumper gap. Except for the stationary case, both vehicles initially travel at the same speed. The lead does not react to the ego vehicle.

| Factor | Default levels |
|---|---|
| Lead profile | Hard stop at 8 m/s², gradual stop at 3 m/s², pulse, steady, stationary |
| Ego speed | 15, 20, 25 m/s |
| Initial gap | 8 to 72 m in 4 m increments |
| Actuator delay | 0.2 or 0.5 s |

The pulse decelerates at 4 m/s² for two seconds and then accelerates at 4 m/s² for another two seconds. This reduces the gap by 16 m if ego coasts. The 24 m gap in C247 therefore leaves 8 m.

## Decision and motion

At each sample the controller measures the exact gap and speed difference. TTC is gap divided by closing speed while closing and infinite otherwise. The first reading at or below threshold latches the command. Braking starts after the actuator delay and continues at 7 m/s² to rest. Coasting disables this controller.

The simulator splits the interval at samples, actuator onset, speed reaching zero, lead acceleration changes and the 12 s horizon. Within each segment, the relative gap follows

$$g(t)=g_0+(v_L-v_E)t+\tfrac12(a_L-a_E)t^2.$$

The solver checks both endpoints and any interior minimum, then stops at the earliest valid zero. A tangency counts as contact. The implementation uses a small numerical tolerance. The post-contact trajectory is outside the model.

## Sampling study

The six sampling periods always use C051 with a 40 m gap, 20 m/s initial speed, 0.2 s actuation lag and a 2.5 s threshold. Before the ego brakes, the gap is 40 − 4t² and closing speed is 8t. The continuous threshold crossing is

$$t_*=(\sqrt{65}-5)/2\approx1.5311\ \mathrm{s}.$$

For sampling period h and ticks starting at zero, the first eligible command is at the first whole multiple of h at or after this crossing. The 100 ms clock reads at 1.50 and 1.60 s. The 110 ms clock reads at 1.43 and 1.54 s. In the latter case the slower clock happens to detect this particular event 60 ms sooner.

The lead rear comes to rest at 65 m. The signed theoretical margin is

$$M=65-20(t_{command}+0.2)-20^2/14.$$

For these runs the lead stops first. A positive margin equals the final clearance. At zero the bumpers touch at rest. For negative margins the relative contact speed is the square root of −14M in SI units. The reported minimum gap is zero at contact. Negative values in the figure refer only to the calculated stop position without a contact constraint.

The threshold time above is independent of the simulator's loop. [sensitivity.py](sensitivity.py) checks trigger time, contact flag, minimum gap and relative contact speed against these expressions. A period sweep with one fixed clock origin does not estimate average sampling effects over random event phases.

## Outputs and interpretation

- In runs.csv, trigger and brake_on are command and actuation times in seconds. t_end marks first contact, both cars at rest, or timeout. min_gap is in metres. ego_hit and closing_hit are in m/s and blank if there is no contact.
- In paired.csv, avoided means late contact and early clearance. An extra intervention requires brake onset and a coast run with no contact over the simulated window.
- In summary.csv, mean_closing_zero_if_clear includes non-contact runs with a zero contribution. It differs from a conditional impact-speed average.
- Some parameter combinations yield duplicate trajectories, particularly steady controls. The grid assigns equal weight to configurations. It has no empirical exposure weights.

Perfect observation, instantaneous changes in acceleration, one-way interaction and latched braking are simplifications. The tests verify implementation against the specified model. Validation against vehicle data remains open.

## Optional OpenX experiment

The core study uses only Python. The [exporter](export_openx.py) writes two OpenSCENARIO XML files linked to a straight OpenDRIVE road. Use the default grid with `python run.py` followed by `python export_openx.py`. The XML replays the measured brake schedules in open loop. The TTC algorithm is not running inside the external engine.

The two reference points start 44.5 m apart for 4.5 m vehicles with identical offsets. The first second is a warm-up. Lead braking starts at 1.0 s in the XML. Ego braking starts at 2.8 or 3.2 s. Subtract the warm-up when comparing event times.

[reproduce.py](reproduce.py) is an experimental Windows helper for a separately downloaded [esmini demo](https://github.com/esmini/esmini/releases). Run `python reproduce.py --help` for the available modes. Use a disposable demo copy for variants. The scripts use an external executable only when an engine mode is requested. The tests check XML fields and a synthetic parameter edit. XSD conformance, execution in esmini and external results have not been verified. No upstream binaries or data are included.
