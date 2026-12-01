import sys
from pathlib import Path

import pytest

from rig_motion.cli import main


def test_run_file_uses_one_reservation(make_rig, capsys):
    _, _, rig = make_rig()
    sample = Path(__file__).parents[1] / "examples" / "first-move.gcode"
    main(["--socket", rig.socket_path, "run", str(sample)])
    status = rig.status()
    assert status["position"]["X"] == 5
    assert status["holder"] is None
    events = [event["kind"] for event in status["recent"]]
    assert events.count("reservation.granted") == events.count("reservation.released") == 1
    assert "3 commands" in capsys.readouterr().out


def test_rejected_line_stops_run(make_rig, tmp_path):
    _, fake, rig = make_rig()
    path = tmp_path / "failed.gcode"
    path.write_text("; demo\nG90\nM9999\nG1 X20 F300\n")
    with pytest.raises(SystemExit, match=r"failed\.gcode:3:"):
        main(["--socket", rig.socket_path, "run", str(path)])
    assert "G1 X20 F300" not in fake.received
    assert rig.status()["holder"] is None


def test_invalid_input_reported_before_contacting_service(tmp_path):
    path = tmp_path / "invalid.gcode"
    path.write_text("G90\ninvalid\n")
    with pytest.raises(SystemExit, match=r"invalid\.gcode:2:"):
        main(["--socket", str(tmp_path / "missing.sock"), "run", str(path)])


def test_run_without_terminal_requires_a_path(tmp_path, monkeypatch):
    monkeypatch.setattr(sys.stdin, "isatty", lambda: False)
    with pytest.raises(SystemExit, match="needs a file path"):
        main(["--socket", str(tmp_path / "missing.sock"), "run"])


def test_empty_socket_does_not_connect_to_default(capsys):
    with pytest.raises(SystemExit) as result:
        main(["--socket", "", "status"])
    assert result.value.code == 2
    assert "--socket needs a nonempty" in capsys.readouterr().err
