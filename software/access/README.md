# Join an existing machine

Use Tailscale to reach the lab Pi and ordinary SSH to sign in with your personal key. Windows users can do this from PowerShell. To try the simulator on your own computer, follow [local setup](../../docs/local-setup.md).

1. Sign in to Tailscale on your computer. If the maintainer shares the Pi with you, accept the invitation using that account. Run `tailscale status` and look for the Pi.
2. Give the maintainer your SSH **public** key (the `.pub` file). The maintainer authorizes it for your individual Pi login and gives you the Pi address, username and SSH host-key fingerprint.
3. Run `ssh YOUR_LOGIN@PI_ADDRESS` using those values. On first connection, compare the fingerprint with the maintainer's copy before accepting it.
4. In the Pi shell, run `id -un` to check your login and `systemctl is-active rig-motion` to check the service. For operator access, the maintainer adds your login to the `rig-motion` group. Start a new SSH session and check `id -nG`. Run `/opt/rig-motion/.venv/bin/rig-motion status` to read the shared service using the CLI installed with the systemd unit. This leaves the machine free for other operators.

Enrollment is arranged by the maintainer. The machine service handles reservations when an operator later needs a turn. See [deployment](../deploy/README.md) for service and device permissions.
