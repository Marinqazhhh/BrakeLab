# Cut-in scenarios in esmini

I replayed two public OpenSCENARIO examples to check how a test definition translates into a measurable event. Both use a cut-in, but the triggers refer to different quantities.

**[BMW / openMSL · UN R157 cut-in](alks.md)**  
A 30 m gap should trigger the lane change at **9.10 s**. Using vehicle reference points instead of bumper clearance shifts the prediction by 0.90 s.

**[esmini · Braking headway](headway.md)**  
Changing the overtaking vehicle’s brake trigger delayed contact by **2.84 s** and increased the speed difference at contact by **3.32 m/s**.

[Measured events](events.csv) · [Replay and verification script](replay.py) · [BrakeLab](../README.md)

## Repeat the three runs

Use Python 3.10+ and the [esmini v3.13.0 binary for your platform](https://github.com/esmini/esmini/releases/tag/v3.13.0). Extract the binary archive. From the BrakeLab repository root, clone the two source trees into a separate working directory alongside BrakeLab.

```sh
git clone --depth 1 --branch v3.13.0 https://github.com/esmini/esmini.git ../esmini-src
git clone https://github.com/openMSL/sl-3-1-osc-alks-scenarios.git ../alks-src
git -C ../alks-src checkout --detach b49dc1dd1750692502c3fc98436f19c6a16ee9f1
```

Replace the binary path below with the path to the executable you extracted (`esmini.exe` on Windows). Choose a new output directory for each run.

```sh
python reproductions/replay.py --binary ../esmini/bin/esmini --alks ../alks-src --examples ../esmini-src --out ../cut-in-results
```

The script runs headless with collision reporting, a fixed 0.01 s step and seed 42. It changes one XML parameter in a temporary copy. It checks the event log against the time series, then compares the new summary with [events.csv](events.csv). A mismatch exits with an error and leaves the traces available for inspection.

The reference runs used Windows and esmini v3.13.0 (build 6533). A one-step difference is worth investigating around strict trigger thresholds. Blank fields in the BMW row mean the corresponding overtaker brake trigger or collision measurement does not apply.

These are independent reproductions of upstream scenarios. The Python model in [BrakeLab](../README.md) runs separately. I used AI tools to help interpret the XML and develop the checks.
