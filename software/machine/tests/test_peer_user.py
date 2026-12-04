import os
import pwd
import sys

import pytest

from rig_motion.client import RigClient


@pytest.mark.skipif(sys.platform not in {"darwin", "linux"}, reason="requires Unix peer credentials")
def test_status_identifies_the_peer_account_independently_of_the_client_label(make_rig):
    _, _, rig = make_rig()
    client = RigClient(rig.socket_path, owner="capture")
    with client.reserve("camera calibration"):
        holder = rig.status()["holder"]
        assert holder["user"] == pwd.getpwuid(os.geteuid()).pw_name
        assert holder["owner"] == "capture"
