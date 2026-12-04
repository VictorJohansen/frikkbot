import time

import pytest

from rig_motion.tui_console import ConsoleSession


def eventually(check):
    deadline = time.monotonic() + 4
    while not check():
        assert time.monotonic() < deadline
        time.sleep(0.01)


def test_console_preserves_session_and_reports_replies(make_rig):
    _, _, rig = make_rig()
    console = ConsoleSession(rig)
    try:
        assert not console.send("G91")
        assert rig.status()["holder"] is None
        assert console.acquire()
        eventually(lambda: console.snapshot().phase == "held")
        holder = rig.status()["holder"]
        assert holder["mode"] == "console"
        assert not console.acquire()
        for line in ["G91", "G1 X4 F300", "M9999", "G1 X4 F300", "M114"]:
            assert console.send(line)
            eventually(lambda: console.snapshot().phase == "held")
        assert rig.status()["holder"]["granted_at"] == holder["granted_at"]
        output = console.snapshot().lines
        assert any("Marlin rejected" in line for line in output)
        assert any("X:8." in line for line in output)
        assert output[-1] == "ok"
        with pytest.raises(ValueError):
            console.send("G90\nG1 X9")
    finally:
        console.close()
    assert rig.status()["holder"] is None


def test_console_withdraws_and_can_reopen(make_rig):
    _, fake, rig = make_rig()
    console = ConsoleSession(rig)
    try:
        with rig.reserve("another job"):
            console.acquire()
            eventually(lambda: rig.status()["waiting"])
            assert console.release()
            eventually(lambda: console.snapshot().phase == "idle")
            eventually(lambda: not rig.status()["waiting"])
            assert console.snapshot().message == "Request withdrawn"
            assert not console.send("G1 X11")
        assert console.acquire()
        eventually(lambda: console.snapshot().phase == "held")
    finally:
        console.close()
    assert "G1 X11" not in fake.received
    assert rig.status()["holder"] is None


def test_auto_release_ignores_stale_poll_and_observes_expiry(make_rig):
    _, _, rig = make_rig(console_idle_release_s=0.2)
    console = ConsoleSession(rig)
    try:
        before = time.monotonic()
        empty = rig.status()
        console.acquire()
        eventually(lambda: console.snapshot().phase == "held")
        console.observe(empty, before)
        assert console.snapshot().phase == "held"
        eventually(lambda: rig.status()["holder"] is None)
        # A second console can acquire with exactly the same user, owner, purpose and mode.
        with rig.reserve("G-code terminal", mode="console"):
            started = time.monotonic()
            console.observe(rig.status(), started)
            eventually(lambda: console.snapshot().phase == "idle")
            assert "idle" in console.snapshot().message
            assert rig.status()["holder"] is not None
    finally:
        console.close()


def test_release_finishes_command_already_submitted(make_rig):
    _, _, rig = make_rig()
    console = ConsoleSession(rig)
    try:
        console.acquire()
        eventually(lambda: console.snapshot().phase == "held")
        assert console.send("G1 X2 F300")
        assert console.release()
        assert not console.send("G1 X3 F300")
        eventually(lambda: console.snapshot().phase == "idle")
        assert rig.status()["position"]["X"] == 2
        assert rig.status()["holder"] is None
    finally:
        console.close()
