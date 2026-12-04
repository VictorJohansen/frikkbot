from pathlib import Path

import pytest

from rig_motion.server import Config

EXAMPLE = Path(__file__).resolve().parents[2] / "deploy" / "rig-motion.toml.example"


def test_example_config_loads():
    config = Config.load(EXAMPLE)
    assert config.device.startswith("/dev/serial/by-id/")
    assert config.socket_mode == 0o660
    assert config.home_axes == "XZ"
    assert config.console_idle_release_s == 60
    catalog = (EXAMPLE.parents[2] / "hardware/parts/catalog.md").read_text()
    assert set(config.resource_tags) == {"motion", *config.cameras}
    for tag in config.resource_tags.values():
        assert tag in catalog


def test_unknown_setting_is_an_error(tmp_path):
    path = tmp_path / "bad.toml"
    path.write_text('[serial]\ndevise = "/dev/ttyUSB0"\n')
    with pytest.raises(ValueError, match="devise"):
        Config.load(path)


def test_tag_requires_a_configured_resource(tmp_path):
    path = tmp_path / "rig.toml"
    path.write_text('[resource_tags]\nwebcam = "SEN-CAM-001-001"\n')
    with pytest.raises(ValueError, match="unknown resource"):
        Config.load(path)


def test_cameras_table(tmp_path):
    path = tmp_path / "rig.toml"
    path.write_text('[serial]\ndevice = "/dev/null"\n[cameras]\noakd = ""\nusbcam = "/tmp/usb.lock"\n'
                    '[reservations]\nlock_dir = "/run/x"\n')
    config = Config.load(path)
    assert config.camera_locks() == {"oakd": "/run/x/oakd.lock", "usbcam": "/tmp/usb.lock"}
