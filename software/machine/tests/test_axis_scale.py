import pytest

from rig_motion.axis_scale import FIELDS, predict


def drive(axis):
    values = {"motor_steps_per_revolution": 200, "microsteps": 16, "motor_pulley_teeth": 20,
              "platter_gear_teeth": 160, "belt_pitch_mm": 2, "screw_pulley_teeth": 30,
              "screw_lead_mm_per_revolution": 4}
    return {"axis": axis, "drive_revision": "synthetic",
            "inputs": {name: {"value": values[name], "basis": "installed-confirmed", "source": "fixture"}
                       for name in FIELDS[axis]}}


@pytest.mark.parametrize(("axis", "expected"), [("H", 1200), ("R", 80), ("theta", 3200 * 8 / 360)])
def test_derived_scales(axis, expected):
    report = predict(drive(axis))
    assert report["predicted_scale"] == pytest.approx(expected)
    assert report["status"] == "awaiting-travel-test"


def test_unknown_and_assumed_parts_remain_visible():
    record = drive("H")
    pulley = record["inputs"]["motor_pulley_teeth"]
    pulley.update(basis="design-only")
    assert predict(record)["status"] == "includes-design-assumptions"
    pulley.update(value=None, basis="unknown")
    report = predict(record)
    assert report["missing"] == ["motor_pulley_teeth"]
    assert report["predicted_scale"] is None


@pytest.mark.parametrize("value", [True, -1, float("inf"), 20.5])
def test_invalid_tooth_count(value):
    record = drive("R")
    record["inputs"]["motor_pulley_teeth"]["value"] = value
    with pytest.raises(ValueError):
        predict(record)
