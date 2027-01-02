"""Replay three OpenSCENARIO runs and cross-check esmini's log and CSV."""
import argparse
import csv
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

ALKS = Path("logical_scenarios/concrete_scenarios/alks_scenario_4_4_1_cut_in_no_collision_template.xosc")
CUT_IN = Path("resources/xosc/cut-in.xosc")
STEP = 0.01


def prepare_variant(root, scratch):
    """Keep the upstream example intact and change one parameter in a private copy."""
    for name in ("resources/xodr/e6mini.xodr", "resources/xosc/Catalogs/Vehicles/VehicleCatalog.xosc"):
        dest = scratch / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / name, dest)
    tree = ET.parse(root / CUT_IN)
    params = tree.findall("./ParameterDeclarations/ParameterDeclaration[@name='HeadwayTime_Brake']")
    if len(params) != 1 or float(params[0].get("value")) != 0.7:
        raise ValueError("Expected the stock 0.7 s brake threshold in esmini v3.13.0")
    params[0].set("value", "1.1")
    tree.write(scratch / CUT_IN, encoding="utf-8", xml_declaration=True)
    return scratch / CUT_IN


def read_trace(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        lines = csv.reader(stream, skipinitialspace=True)
        header = next(row for row in lines if row and row[0] == "Index [-]")
        return [dict(zip(header, row)) for row in lines if row and row[0].isdigit()]


def event(log, label):
    match = re.search(r"^\[([\d.]+)\] \[info\] " + re.escape(label), log, re.M)
    if not match:
        raise ValueError(f"Missing event: {label}")
    return float(match[1])


def check(value, expected, tolerance=0.0001):
    if not abs(value - expected) <= tolerance:
        raise ValueError(f"Measured {value}, expected {expected} ± {tolerance}")


def summarise(folder, name, threshold=None):
    log = (folder / f"{name}.log").read_text(encoding="utf-8", errors="replace")
    if "esmini GIT TAG: v3.13.0" not in log or "storyBoard runningState -> stopTransition -> completeState" not in log:
        raise ValueError(f"{name}: check esmini version and scenario completion")
    trace = read_trace(folder / f"{name}.csv")
    check(float(trace[0]["TimeStamp [s]"]), 0)
    for i, row in enumerate(trace):
        check(float(row["TimeStamp [s]"]), i * STEP)
    cut_in = event(log, "CutInAction initState -> startTransition")
    first = next((r for r in trace if r["#1 collision_ids"].strip()), None)
    contact_logged = "Collision between " in log
    result = dict(case=name, brake_headway_s="", cut_in_s=f"{cut_in:.2f}", brake_s="",
                  contact_s="", ego_mps="", other_mps="", closing_mps="",
                  end_s=f"{float(trace[-1]['TimeStamp [s]']):.2f}")
    if threshold is None:
        # Parallel vehicles on a straight road. Positions refer to rear axles.
        start = trace[0]

        def bumper(n, sign):
            return (float(start[f"#{n} World_Position_X [m]"]) + float(start[f"#{n} bb_x [m]"])
                    + sign * float(start[f"#{n} bb_length [m]"]) / 2)

        gap = bumper(2, -1) - bumper(1, 1)
        closing = float(start["#1 Current_Speed [m/s]"]) - float(start["#2 Current_Speed [m/s]"])
        check(event(log, "ActivateALKSControllerAction initState"), 3)
        check(gap, 80.555556)
        check(cut_in, (gap - 30) / closing, STEP + 1e-6)
        check(float(result["end_s"]), 21.85, STEP + 1e-6)
        if first is not None or contact_logged:
            raise ValueError("Unexpected contact in the ALKS run")
    else:
        if first is None or not contact_logged:
            raise ValueError("Missing contact in the overtaking example")
        brake = event(log, "OvertakerBrakeAction initState -> startTransition")
        contact = event(log, "Collision between Ego and OverTaker")
        check(contact, float(first["TimeStamp [s]"]))
        ego, other = (float(first[f"#{n} Current_Speed [m/s]"]) for n in (1, 2))
        check(cut_in, 6.24)
        check(ego, 30)
        check(other, 36 - 4 * (contact - brake))
        result.update(brake_headway_s=f"{threshold:.1f}", brake_s=f"{brake:.2f}",
                      contact_s=f"{contact:.2f}", ego_mps=f"{ego:.2f}",
                      other_mps=f"{other:.2f}", closing_mps=f"{ego-other:.2f}")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, required=True, help="esmini v3.13.0 executable")
    parser.add_argument("--alks", type=Path, required=True, help="openMSL scenario repository root")
    parser.add_argument("--examples", type=Path, required=True, help="esmini source repository root")
    parser.add_argument("--out", type=Path, required=True, help="new directory for raw logs and summary")
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    results = []
    with TemporaryDirectory() as tmp:
        variant = prepare_variant(args.examples, Path(tmp))
        for name, path, threshold in (("bmw", args.alks / ALKS, None),
                                      ("base", args.examples / CUT_IN, 0.7),
                                      ("brake11", variant, 1.1)):
            subprocess.run([str(args.binary.resolve()), "--osc", str(path.resolve()), "--headless",
                            "--seed", "42", "--fixed_timestep", str(STEP), "--collision",
                            "--csv_logger", f"{name}.csv", "--logfile_path", f"{name}.log"],
                           cwd=out, check=True, timeout=90, stdout=subprocess.DEVNULL)
            results.append(summarise(out, name, threshold))
    with (out / "events.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=results[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)
    print((out / "events.csv").read_text(encoding="utf-8"), end="")
    reference = Path(__file__).with_name("events.csv")
    if reference.exists() and reference.read_text() != (out / "events.csv").read_text():
        raise SystemExit("Results differ from the reference. Inspect the event times and raw traces.")


if __name__ == "__main__":
    main()
