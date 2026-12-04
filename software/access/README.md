# Join an existing machine

Use Tailscale to reach the machine’s onboard computer, then sign in over SSH with your personal key. Windows users can do this from PowerShell. To try the simulator on your own computer, follow [local setup](../../docs/local-setup.md).

1. Sign in to Tailscale on your computer. If the maintainer sends a device-sharing invitation, accept it with that account.
2. Give the maintainer your SSH **public** key (the `.pub` file). The maintainer adds it to your personal account on the onboard computer and gives you its Tailscale name or address, your username and the SSH host-key fingerprint.
3. On your own computer, run `tailscale status` to find the named device, then `ssh YOUR_LOGIN@MACHINE_ADDRESS` using the values from the maintainer. On first connection, compare the fingerprint with the maintainer's copy before accepting it.
4. In the SSH session, run `id -un` to check your login and `systemctl is-active rig-motion` to check the service. For operator access, the maintainer adds your login to the `rig-motion` group. Start a new SSH session and check `id -nG`. Run `/opt/rig-motion/.venv/bin/rig-motion status` to read the shared service using the CLI installed with the systemd unit. This leaves the machine free for other operators.

Enrollment is arranged by the maintainer. The machine service handles reservations when an operator later needs a turn. See [deployment](../deploy/README.md) for service and device permissions.

## Open the machine TUI

Once your account has access and the onboard installation includes the `tui` command, open your local checkout and run

```sh
just tui-machine YOUR_LOGIN@MACHINE_ADDRESS
```

SSH opens the TUI on the onboard computer. The header shows **Physical machine · hostname** when the service is configured for hardware. The file picker browses files on that computer, and reservations use your SSH account. Opening **Status** leaves motion free. Press **q** to return to your local shell. If you are entering G-code, press **Esc** to release motion first.

For a shorter command, add this host entry to your own `~/.ssh/config`. Replace the placeholders with the address and login from enrollment.

```sshconfig
Host frikkbot-machine
    HostName MACHINE_ADDRESS
    User YOUR_LOGIN
```

Then run `just tui-machine`. An existing SSH alias also works as the argument. The shortcut needs `just` and OpenSSH on your computer. `just setup` prepares the local simulator.
