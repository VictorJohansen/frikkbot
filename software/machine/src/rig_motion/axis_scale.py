"""Predict an axis's scale offline from its physical drive record."""
import argparse
import json
import math
from pathlib import Path


MOTOR = ("motor_steps_per_revolution", "microsteps", "motor_pulley_teeth")
FIELDS = {
    "H": (*MOTOR, "screw_pulley_teeth", "screw_lead_mm_per_revolution"),
    "R": (*MOTOR, "belt_pitch_mm"),
    "theta": (*MOTOR, "platter_gear_teeth"),
}


def predict(record):
    axis = record["axis"]
    fields = FIELDS[axis]
    inputs = record["inputs"]
    if not isinstance(inputs, dict) or set(inputs) != set(fields):
        raise ValueError(f"Expected inputs for the {axis} drive: {', '.join(fields)}.")
    revision = record["drive_revision"]
    if not isinstance(revision, str) or not revision.strip():
        raise ValueError("A drive revision is required.")

    missing, design = [], []
    values = {}
    for name in fields:
        entry = inputs[name]
        value, basis = entry["value"], entry["basis"]
        if not isinstance(entry["source"], str) or not entry["source"].strip():
            raise ValueError(f"{name} needs a source.")
        if value is None and basis == "unknown":
            missing.append(name)
            continue
        if basis not in {"installed-confirmed", "design-only"}:
            raise ValueError(f"Unknown basis for {name}.")
        if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be positive and finite.")
        if name not in {"screw_lead_mm_per_revolution", "belt_pitch_mm"} and value != int(value):
            raise ValueError(f"{name} must be a whole count.")
        if basis == "design-only":
            design.append(name)
        values[name] = value

    result = {"axis": axis, "drive_revision": revision, "units": "steps/degree" if axis == "theta" else "steps/mm",
              "missing": missing, "design_only_inputs": design, "predicted_scale": None}
    if missing:
        result["status"] = "incomplete"
    else:
        pulses = values["motor_steps_per_revolution"] * values["microsteps"]
        motor_teeth = values["motor_pulley_teeth"]
        if axis == "H":
            scale = pulses * values["screw_pulley_teeth"] / (motor_teeth * values["screw_lead_mm_per_revolution"])
        elif axis == "R":
            scale = pulses / (motor_teeth * values["belt_pitch_mm"])
        else:
            scale = pulses * values["platter_gear_teeth"] / (motor_teeth * 360)
        if not math.isfinite(scale) or scale <= 0:
            raise ValueError("Predicted scale is outside the supported numeric range.")
        result.update(predicted_scale=scale, status="includes-design-assumptions" if design else "awaiting-travel-test")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("axis", choices=tuple(FIELDS))
    parser.add_argument("--drives", type=Path, help="directory containing the axis drive records")
    args = parser.parse_args()
    directory = args.drives
    if directory is None:
        package = Path(__file__).resolve().parent
        if package.parts[-4:] != ("software", "machine", "src", "rig_motion"):
            parser.error("Provide the machine's records with --drives PATH.")
        directory = package.parents[3] / "machine" / "drives"
    try:
        record = json.loads((directory / f"{args.axis.lower()}.json").read_text(encoding="utf-8"))
        if record["axis"] != args.axis:
            raise ValueError(f"Expected a drive record for {args.axis}.")
        report = predict(record)
    except (ValueError, TypeError, KeyError, OSError, ArithmeticError) as error:
        parser.exit(1, f"Invalid drive record: {error}\n")
    print(json.dumps(report, indent=2, allow_nan=False))
    return 2 if report["missing"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
