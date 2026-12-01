# Deployment references

The lab configuration provides concrete examples for a future installer.

- [Service configuration](rig-motion.toml.example) — controller identity, serial settings, socket and cameras.
- [Linux service unit](systemd/rig-motion.service) — account, executable and startup behavior.
- [Controller rule](udev/99-frikkbot-controller.rules) — grants the service access to the controller's USB serial device.
- [OAK-D rule](udev/99-frikkbot-camera.rules) and [MakerBot rule](udev/99-frikkbot-makerbot-camera.rules) — device permissions on Linux.

On a fresh Pi, provision the `rig-motion` service account and group and the `frikkbot-controller` and `frikkbot-camera` groups before installing the unit and rules. The unit gives the service `frikkbot-controller` as a supplementary group. Operators use the service socket through the `rig-motion` group. An application opening a reserved camera also needs permission on the camera device.

The controller rule matches the lab Pi’s `ttyUSB0`, USB vendor/product `1a86:7523` and physical USB path together. It gives the matching tty mode `0660` and group `frikkbot-controller`. For another host, identify the controller’s tty and `ID_PATH` there and update those matches and the configured serial device path as needed.

Installation and rollback on a Pi are currently manual. Use the [local setup guide](../../docs/local-setup.md) for a simulated run.
