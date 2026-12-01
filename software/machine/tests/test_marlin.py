import threading
import time

import pytest

from rig_motion.marlin_simulator import FakeMarlin
from rig_motion.marlin import LinkError


@pytest.fixture
def fake():
    board = FakeMarlin().start(banner=False)
    yield board
    board.close()


def test_open_detects_the_reset_banner(fake):
    link = fake.make_link(reset_on_open=True)
    try:
        assert link.open(boot_wait=1.0) is True
    finally:
        link.close()


def test_reopen_without_reset_finds_the_board_running(fake):
    link = fake.make_link(reset_on_open=False)
    try:
        assert link.open(boot_wait=0.3) is False
        assert link.command("M114").lines   # and it still answers
    finally:
        link.close()


def test_command_collects_reply_lines(fake):
    link = fake.make_link()
    link.open(1.0)
    try:
        reply = link.command("M115")
        assert reply.error is None
        assert reply.lines[0].startswith("FIRMWARE_NAME:Marlin 2.1.2.8")
        assert "Cap:EMERGENCY_PARSER:1" in reply.lines
    finally:
        link.close()


def test_rejection_is_reported_not_raised(fake):
    link = fake.make_link()
    link.open(1.0)
    try:
        assert "Unknown command" in link.command("G203").error
        assert "not configured" in link.command("G28").error
    finally:
        link.close()


def test_m112_is_written_past_a_pending_m400():
    fake = FakeMarlin(time_scale=1.0).start(banner=False)
    link = fake.make_link()
    link.open(1.0)
    try:
        link.command("G1 A90 F600")              # 9 s of simulated motion
        result = {}
        waiter = threading.Thread(target=lambda: result.update(r=link.command("M400", wait_timeout=20)))
        waiter.start()
        time.sleep(0.3)
        started = time.monotonic()
        link.emergency_stop()
        waiter.join(5)
        assert not waiter.is_alive()
        assert time.monotonic() - started < 2
        assert result["r"].error and "halted" in result["r"].error.lower()
        assert link.halted
        with pytest.raises(LinkError, match="halted"):
            link.command("M114")
        assert link.pulse_reset(2.0)             # the simulated board's reset hook
        assert link.command("M114").error is None
    finally:
        link.close()
        fake.close()
