"""Reservations of several resources: motion plus cameras guarded by lock files."""
import fcntl
import os
import threading
import time

import pytest

from rig_motion.client import RigClient, RigError

CAMERAS = {"oakd": "", "usbcam": ""}


@pytest.fixture
def rig(make_rig, tmp_path):
    st, fake, client = make_rig(cameras=CAMERAS, lock_dir=str(tmp_path / "locks"))
    return st, fake, client, tmp_path / "locks"


def other(client, owner):
    return RigClient(client.socket_path, owner=owner)


def external_lock(path):
    """Lock a camera's lock file the way frikkbot's camera code does (flock)."""
    fd = os.open(path, os.O_RDWR)
    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    return fd


def lock_is_free(path):
    fd = os.open(path, os.O_RDWR)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError:
        return False
    finally:
        os.close(fd)


def test_status_lists_resources_and_lock_files(rig):
    st, fake, client, locks = rig
    status = client.status()
    assert status["resources"] == ["motion", "oakd", "usbcam"]
    assert status["cameras"]["oakd"]["lock_file"] == str(locks / "oakd.lock")
    assert (locks / "oakd.lock").exists() and oct((locks / "oakd.lock").stat().st_mode & 0o777) == "0o660"
    assert status["cameras"]["oakd"]["held_by"] is None


def test_camera_reservation_holds_the_lock_file_until_released(rig):
    st, fake, client, locks = rig
    with client.reserve("scan", resources=("motion", "oakd")) as job:
        assert not lock_is_free(locks / "oakd.lock")          # frikkbot's flock would fail now
        assert lock_is_free(locks / "usbcam.lock")
        assert client.cameras()["oakd"]["held_by"]["purpose"] == "scan"
        job.send("G91")
    assert lock_is_free(locks / "oakd.lock")


def test_disjoint_reservations_are_held_at_the_same_time(rig):
    st, fake, client, locks = rig
    with client.reserve("cut", resources=("motion",)):
        with other(client, "preview").reserve("usb preview", resources=("usbcam",), wait=False):
            holders = client.status()["holders"]
            assert sorted(h["purpose"] for h in holders) == ["cut", "usb preview"]
            assert client.status()["holder"]["purpose"] == "cut"   # the motion holder


def test_camera_only_reservation_cannot_send_gcode(rig):
    st, fake, client, locks = rig
    with client.reserve("look", resources=("oakd",)) as job:
        with pytest.raises(RigError) as err:
            job.send("G1 A10")
        assert err.value.code == "not_holder"


def test_all_or_nothing_and_first_come_first_served_per_resource(rig):
    st, fake, client, locks = rig
    a = client.reserve("cut", resources=("motion",))
    order = []

    def want(owner, resources):
        with other(client, owner).reserve(owner, resources=resources):
            order.append(owner)
            time.sleep(0.2)

    b = threading.Thread(target=want, args=("scan", ("motion", "oakd")))
    b.start()
    time.sleep(0.3)
    # the scan waits for motion and holds nothing meanwhile: the camera is still free
    assert lock_is_free(locks / "oakd.lock")
    assert client.status()["waiting"][0]["waiting_for"].startswith("motion")
    # a later camera-only request must not overtake the scan on the camera it waits for
    c = threading.Thread(target=want, args=("preview", ("oakd",)))
    c.start()
    time.sleep(0.3)
    assert [w["owner"] for w in client.status()["waiting"]] == ["scan", "preview"]
    # ...but an unrelated request goes straight through
    with other(client, "usb").reserve("usb", resources=("usbcam",), wait=False):
        pass
    a.release()
    b.join(5)
    c.join(5)
    assert order == ["scan", "preview"]


def test_camera_locked_outside_rig_motion_keeps_requests_waiting(rig):
    st, fake, client, locks = rig
    fd = external_lock(locks / "oakd.lock")          # e.g. frikkbot's preview is running
    try:
        assert client.cameras()["oakd"]["in_use_outside"] is True
        with pytest.raises(RigError) as err:
            client.reserve("scan", resources=("motion", "oakd"), wait=False)
        assert "outside rig-motion" in str(err.value)
        got = threading.Event()

        def scan():
            with client.reserve("scan", resources=("motion", "oakd")):
                got.set()
                time.sleep(0.2)

        t = threading.Thread(target=scan)
        t.start()
        time.sleep(0.5)
        assert not got.is_set()
        # motion alone must stay free meanwhile: the waiting scan holds nothing
        with other(client, "jog").reserve("jog", wait=False) as job:
            job.send("G91")
    finally:
        os.close(fd)                                  # the preview stops
    assert got.wait(3), "granted once the outside lock was released"
    t.join(5)


def test_crashed_holder_frees_its_cameras(rig):
    st, fake, client, locks = rig
    job = client.reserve("will crash", resources=("oakd", "usbcam"))
    assert not lock_is_free(locks / "usbcam.lock")
    job._conn.close()
    time.sleep(0.3)
    assert lock_is_free(locks / "oakd.lock") and lock_is_free(locks / "usbcam.lock")
    assert client.status()["holders"] == []


def test_emergency_stop_frees_the_motion_holders_cameras(rig):
    st, fake, client, locks = rig
    job = client.reserve("scan", resources=("motion", "oakd"))
    other(client, "operator").stop()
    time.sleep(0.3)
    assert lock_is_free(locks / "oakd.lock")
    job.release()


def test_force_release_of_a_camera_holder(rig):
    st, fake, client, locks = rig
    job = client.reserve("forgotten preview", resources=("usbcam",))
    released = other(client, "admin").force_release("usbcam")
    assert released["purpose"] == "forgotten preview"
    assert lock_is_free(locks / "usbcam.lock")
    job.release()


def test_unknown_resource_is_refused(rig):
    st, fake, client, locks = rig
    with pytest.raises(RigError) as err:
        client.reserve("x", resources=("lidar",))
    assert err.value.code == "bad_request" and "oakd" in str(err.value)
