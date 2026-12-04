import asyncio
import threading
import time

from rig_motion.tui_run import FileRun, load_program


def eventually(check):
    deadline = time.monotonic() + 3
    while not check():
        assert time.monotonic() < deadline
        time.sleep(0.01)


def test_run_uses_reviewed_contents_and_finishes(make_rig, tmp_path):
    _, fake, rig = make_rig()
    path = tmp_path / "sample.gcode"
    path.write_text("\ufeff; comment\nG90\nG1 X5 F300\n")
    run = FileRun(rig, path, load_program(path))
    assert run.snapshot().phase == "ready"
    assert rig.status()["holder"] is None
    path.write_text("G1 X75 F300\n")
    run.start()
    run.join(5)
    assert run.snapshot().phase == "done"
    assert rig.status()["position"]["X"] == 5
    assert rig.status()["holder"] is None
    assert "G1 X75 F300" not in fake.received


def test_leave_queue_with_no_motion(make_rig, tmp_path):
    _, fake, rig = make_rig()
    path = tmp_path / "queued.gcode"
    path.write_text("G1 X20 F300\n")
    run = FileRun(rig, path, load_program(path))
    with rig.reserve("already held"):
        run.start()
        eventually(lambda: bool(rig.status()["waiting"]))
        assert run.cancel_wait()
        run.join(5)
        eventually(lambda: not rig.status()["waiting"])
        assert rig.status()["holder"]["purpose"] == "already held"
    assert run.snapshot().phase == "cancelled"
    assert "G1 X20 F300" not in fake.received


def test_leave_during_grant_releases_motion(make_rig, tmp_path, monkeypatch):
    service, fake, rig = make_rig()
    handing_over = threading.Event()

    async def paused_handover(res):
        handing_over.set()
        await asyncio.Future()

    monkeypatch.setattr(service.service, "_handover", paused_handover)
    path = tmp_path / "handover.gcode"
    path.write_text("G1 X25 F300\n")
    run = FileRun(rig, path, load_program(path))
    run.start()
    assert handing_over.wait(3)
    assert run.cancel_wait()
    run.join(5)
    eventually(lambda: not rig.status()["holders"])
    assert run.snapshot().phase == "cancelled"
    assert "G1 X25 F300" not in fake.received


def test_rejected_line_reported_and_released(make_rig, tmp_path):
    _, fake, rig = make_rig()
    path = tmp_path / "failed.gcode"
    path.write_text("; example\nG90\nM9999\nG1 X28 F300\n")
    run = FileRun(rig, path, load_program(path))
    run.start()
    run.join(5)
    assert run.snapshot().phase == "failed"
    assert "failed.gcode:3:" in run.snapshot().message
    assert run.snapshot().line_number == 3
    assert "G1 X28 F300" not in fake.received
    assert rig.status()["holder"] is None
