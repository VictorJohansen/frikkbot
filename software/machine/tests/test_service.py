import json
import threading
import time

import pytest

from rig_motion.client import CommandRejected, RigClient, RigError


def test_status_shows_controller_and_free_rig(make_rig):
    st, fake, rig = make_rig()
    status = rig.status()
    assert status["controller"]["connected"]
    assert status["controller"]["identity"].startswith("FIRMWARE_NAME:Marlin 2.1.2.8")
    assert status["holder"] is None and status["waiting"] == []
    assert status["homed_axes"] == [] and not status["soft_limits_active"]


def test_queries_need_no_reservation_but_motion_does(make_rig):
    st, fake, rig = make_rig()
    assert rig.position() == {"X": 0.0, "Y": 0.0, "Z": 0.0, "A": 0.0}
    assert rig.endstops() == {"x_max": "open", "z_max": "open"}
    with pytest.raises(RigError) as err:
        rig.query("G1 X10")
    assert err.value.code == "needs_reservation"


def test_reservation_moves_and_records_position(make_rig):
    st, fake, rig = make_rig()
    with rig.reserve("test move") as job:
        assert rig.status()["holder"]["purpose"] == "test move"
        job.send("G91")
        job.move(theta=30, feed=600)
        job.move(R=12.5, feed=600)
        job.wait()
    assert rig.position() == {"X": 12.5, "Y": 0.0, "Z": 0.0, "A": 30.0}
    status = rig.status()
    assert status["holder"] is None
    assert status["position"]["A"] == 30.0          # snapshot taken on release
    assert "after test" in status["position_note"]
    assert "M400" in fake.received[-2:][0] or "M400" in fake.received   # drained on release


def test_second_job_waits_in_a_visible_queue(make_rig):
    st, fake, rig = make_rig()
    other = RigClient(rig.socket_path, owner="frikkbot")
    first = rig.reserve("scan")
    got = threading.Event()

    def second():
        with other.reserve("cut pass"):
            got.set()

    t = threading.Thread(target=second)
    t.start()
    time.sleep(0.3)
    status = rig.status()
    assert status["holder"]["owner"] == "test"
    assert [w["owner"] for w in status["waiting"]] == ["frikkbot"]
    assert not got.is_set()
    first.release()
    assert got.wait(3)
    t.join(3)
    assert rig.status()["holder"] is None


def test_busy_fails_fast_when_asked(make_rig):
    st, fake, rig = make_rig()
    with rig.reserve("scan"):
        with pytest.raises(RigError) as err:
            RigClient(rig.socket_path, owner="other").reserve("x", wait=False)
        assert err.value.code == "busy"


def test_reservation_dies_with_its_connection(make_rig):
    st, fake, rig = make_rig()
    job = rig.reserve("will crash")
    job._conn.close()                 # the client process "dies" without releasing
    time.sleep(0.3)
    assert rig.status()["holder"] is None
    with rig.reserve("next", wait=False):
        pass


def test_idle_console_is_released(make_rig):
    st, fake, rig = make_rig(console_idle_release_s=0.5)
    job = rig.reserve("console", mode="console")
    time.sleep(2.0)
    assert rig.status()["holder"] is None
    with pytest.raises(RigError) as err:
        job.send("G1 X1")
    assert err.value.code == "not_holder"
    job.release()


def test_force_release(make_rig):
    st, fake, rig = make_rig()
    job = rig.reserve("hung script")
    released = RigClient(rig.socket_path, owner="admin").force_release()
    assert released["purpose"] == "hung script"
    assert rig.status()["holder"] is None
    job.release()


def test_rejected_command_raises_command_rejected(make_rig):
    st, fake, rig = make_rig()
    with rig.reserve("typo") as job:
        with pytest.raises(CommandRejected, match="Unknown command"):
            job.send("G203")
        assert job.send("G203", check=False)      # the lines are still available


def test_stop_works_for_anyone_and_needs_a_reset(make_rig):
    st, fake, rig = make_rig()
    job = rig.reserve("about to be stopped")
    job.send("G91")
    RigClient(rig.socket_path, owner="operator").stop()      # not the holder
    time.sleep(0.3)
    status = rig.status()
    assert status["controller"]["halted"]
    assert status["holder"] is None
    with pytest.raises(RigError):
        job.send("G1 X1")
    job.release()
    with pytest.raises(RigError) as err:
        with rig.reserve("too early") as j:
            j.send("G1 X1")
    assert err.value.code == "halted"
    rig.reset()
    assert not rig.status()["controller"]["halted"]
    with rig.reserve("after reset") as j:
        j.send("G1 X1")


def test_homing_is_tracked_and_survives_a_service_restart(make_rig, tmp_path):
    st, fake, rig = make_rig(homing=True)
    with rig.reserve("home") as job:
        job.home()
    status = rig.status()
    assert status["homed_axes"] == ["X", "Z"] and status["soft_limits_active"]
    assert status["position"]["X"] == 198.0      # switch at 200, 2 mm post-homing back-off

    # restart the service; the board keeps running (HUPCL off: no reset on reopen)
    st.stop()
    st2, _, rig2 = make_rig(fake=fake, reset_on_open=False, state_file=tmp_path / "state.json")
    assert rig2.status()["homed_axes"] == ["X", "Z"]


def test_home_backs_off_a_pressed_switch_first(make_rig):
    st, fake, rig = make_rig(homing=True)
    with rig.reserve("park R on its switch") as job:
        job.send("G91")
        job.send("G1 X300 F600")                  # runs into the switch and stops there
    assert rig.endstops()["x_max"] == "TRIGGERED"
    with rig.reserve("home") as job:
        job.home()
    status = rig.status()
    assert status["homed_axes"] == ["X", "Z"] and not status["controller"]["halted"]
    assert rig.endstops() == {"x_max": "open", "z_max": "open"}
    assert "G1 X-10 F300" in fake.received and fake.received.index("G1 X-10 F300") < fake.received.index("G28 Z X")


def test_raw_g28_on_a_pressed_switch_halts_like_the_rig(make_rig):
    st, fake, rig = make_rig(homing=True)
    with rig.reserve("park R on its switch") as job:
        job.send("G91")
        job.send("G1 X300 F600")
    with pytest.raises(CommandRejected) as err:
        with rig.reserve("unsafe home") as job:
            job.send("G28 X")
    assert "echo:Bad X Endstop?" in err.value.reply["lines"]
    assert rig.status()["controller"]["halted"]


def test_homing_is_forgotten_when_the_board_reset(make_rig, tmp_path):
    st, fake, rig = make_rig(homing=True)
    with rig.reserve("home") as job:
        job.home()
    st.stop()
    st2, _, rig2 = make_rig(fake=fake, reset_on_open=True, state_file=tmp_path / "state.json")
    status = rig2.status()
    assert status["homed_axes"] == []
    assert status["controller"]["reset_count"] >= 1


def test_g28_refused_by_todays_firmware_is_not_counted_as_homed(make_rig):
    st, fake, rig = make_rig(homing=False)
    with rig.reserve("home") as job:
        with pytest.raises(CommandRejected):
            job.home()
    assert rig.status()["homed_axes"] == []


def test_wrong_firmware_refuses_motion_but_allows_queries(make_rig):
    st, fake, rig = make_rig(expect_identity="FrikkBot-General-bfe17b31")
    status = rig.status()
    assert status["controller"]["identity_ok"] is False
    assert rig.position()                              # queries still work
    with pytest.raises(RigError) as err:
        with rig.reserve("move") as job:
            job.send("G1 X1")
    assert err.value.code == "wrong_firmware"


def test_spindle_is_stopped_before_another_owner_gets_the_rig(make_rig):
    st, fake, rig = make_rig(spindle=True)
    assert rig.status()["controller"]["capabilities"]["THETA_SPINDLE"]
    with rig.reserve("cut with the turntable spinning") as job:
        job.send("M4 S10")
        assert fake.spindle_rpm == 10
        with pytest.raises(CommandRejected, match="spindle"):
            job.send("G1 A10")                  # theta belongs to the spindle while it runs
    # the same owner coming back (a jog between cutting runs) keeps the spindle running
    with rig.reserve("jog while cutting") as job:
        assert fake.spindle_rpm == 10
        job.send("G91")
    assert "M5" not in fake.received
    # another owner never inherits a spinning turntable
    with RigClient(rig.socket_path, owner="scan3d").reserve("scan") as job:
        assert fake.spindle_rpm == 0
        assert "M5" in fake.received
        job.send("G1 A10")


def test_no_m5_on_release_without_a_spindle(make_rig):
    st, fake, rig = make_rig(spindle=False)
    with rig.reserve("plain job") as job:
        job.send("G91")
    assert "M5" not in fake.received


def test_events_stream_shows_commands(make_rig):
    st, fake, rig = make_rig()
    seen = []

    def watch():
        for event in rig.events():
            seen.append(event)
            if event["kind"] == "reservation.released":
                return

    t = threading.Thread(target=watch, daemon=True)
    t.start()
    time.sleep(0.3)
    with rig.reserve("watched") as job:
        job.send("G91")
    t.join(3)
    kinds = [e["kind"] for e in seen]
    assert "reservation.granted" in kinds and "command" in kinds and "reservation.released" in kinds


def test_raw_protocol_rejects_garbage(make_rig):
    import socket
    st, fake, rig = make_rig()
    s = socket.socket(socket.AF_UNIX)
    s.connect(rig.socket_path)
    f = s.makefile("rwb")
    f.write(b"not json\n")
    f.flush()
    response = json.loads(f.readline())
    assert response["ok"] is False and response["code"] == "bad_request"
    s.close()
