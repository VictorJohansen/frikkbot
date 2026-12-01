import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from rig_motion import check_settings
from rig_motion.cli import main


def test_settings_query_against_simulator(make_rig, tmp_path, capsys):
    _, fake, rig = make_rig()
    # Independent fixture: changing a lab's accepted scales is a legitimate operation.
    record = tmp_path / "fixture.json"
    record.write_text(json.dumps({
        "schema": "rig-frame/1", "values": {"steps_per_unit": {
            "Z_H": {"status": "measured", "value": 1280.0},
            "X_R": {"status": "measured", "value": 80},
            "A_theta": {"status": "measured", "value": 90},
        }},
    }))
    start = len(fake.received)
    with pytest.raises(SystemExit) as err:
        main(["--socket", rig.socket_path, "check-settings", "--machine-record", str(record)])
    assert err.value.code == 1
    assert fake.received[start:] == ["M92"]
    report = capsys.readouterr().out
    assert "Z_H: match (recorded 1280.0, active 1280.00000 steps/mm)" in report
    assert "X_R: differs (recorded 80, active 91.42858 steps/mm)" in report
    assert "A_theta: differs (recorded 90, active 71.11112 steps/degree)" in report


def test_development_default_is_shared_machine_record():
    scales = check_settings._recorded_scales(check_settings._default_record())
    assert {"X_R", "Z_H", "A_theta"} <= scales.keys()


def test_compare_only_recorded_axes_at_reported_precision(tmp_path, capsys):
    record = tmp_path / "machine.json"
    record.write_text(json.dumps({
        "schema": "rig-frame/1",
        "values": {"steps_per_unit": {"X_R": {"status": "measured", "value": 88.88889}}},
    }))
    rig = Mock()
    rig.query.return_value = ["echo:  M92 X88.89 Z1280.00000 A71.11112", "ok"]
    check_settings.cmd_check_settings(SimpleNamespace(machine_record=record), rig)
    rig.query.assert_called_once_with("M92")
    report = capsys.readouterr().out
    assert "X_R: match" in report
    assert "Z_H" not in report
    assert "A_theta" not in report


@pytest.mark.parametrize("key, entry, reply", [
    ("X_R", {"status": "measured", "value": 80}, "ok"),
    ("X_R", {"status": "measured", "value": 80}, "echo: M92 X80oops"),
    ("X_R", {"status": "measured", "value": 80}, "M92 X80 X88.89"),
    ("X_R", {"status": "measured", "value": True}, "M92 X1"),
    ("X_R", {"status": "measured"}, "M92 X80"),
    ("X_R", {"status": "unknown", "value": 80}, "M92 X80"),
    ("Y_aux", {"status": "measured", "value": 1}, "M92 Y1"),
])
def test_unverified_entries_exit_nonzero(tmp_path, key, entry, reply, capsys):
    record = tmp_path / "machine.json"
    record.write_text(json.dumps({"schema": "rig-frame/1", "values": {"steps_per_unit": {key: entry}}}))
    rig = Mock()
    rig.query.return_value = [reply]
    with pytest.raises(SystemExit) as err:
        check_settings.cmd_check_settings(SimpleNamespace(machine_record=record), rig)
    assert err.value.code == 1
    assert f"{key}: unverified" in capsys.readouterr().out


@pytest.mark.parametrize("contents", [None, "{invalid", "{}", '{"schema":"rig-frame/1","values":{}}'])
def test_unreadable_record_stops_before_query(tmp_path, contents, capsys):
    record = tmp_path / "machine.json"
    if contents is not None:
        record.write_text(contents)
    rig = Mock()
    with pytest.raises(SystemExit) as err:
        check_settings.cmd_check_settings(SimpleNamespace(machine_record=record), rig)
    assert err.value.code == 1
    assert "unverified" in capsys.readouterr().err
    rig.query.assert_not_called()


def test_installed_package_requires_explicit_record(monkeypatch):
    fake_path = Path("/example/site-packages/rig_motion/check_settings.py")
    monkeypatch.setattr(check_settings, "__file__", str(fake_path))
    with pytest.raises(ValueError, match="--machine-record"):
        check_settings._default_record()
