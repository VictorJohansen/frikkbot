# Try the simulator

Run a sample movement on your own computer. The simulator starts with a fresh controller and exits when the file finishes.

**You need** Python 3.11 or newer with `venv`, and [just](https://just.systems/man/en/). Use a terminal on macOS or Linux. On Windows, open a WSL Linux terminal with the Linux version of `just` installed.

## First run

From the repository root, run

```sh
just setup
just simulate
```

The [sample program](../software/machine/examples/first-move.gcode) moves the simulated radial axis to 5 mm. Look for these last two lines

```text
Simulated position: X=5  Y=0  Z=0  A=0
Motion reservation released.
```

## Try your own file

Pass an absolute path or one relative to the repository root. For example, to run the sample by name

```sh
just simulate software/machine/examples/first-move.gcode
```

To pick a file interactively, pass a directory such as `just simulate software/machine/examples/`. Use the arrow keys to select a file, Enter to run it, or Esc to leave.

## Try the terminal interface

After `just setup`, run `just tui`. Each launch starts a local simulator with its own camera locks. Use **← / →** or **1–4** to switch tabs. While typing G-code, number keys enter digits and the arrows still switch tabs.

| Tab | What you can do |
| --- | --- |
| **1 Status** | See who holds motion or a camera, the client, purpose and placement tag. Use ↑ / ↓ to select a resource and Enter to open its model profile in the GitHub parts catalog. Over SSH, the URL appears in the terminal. |
| **2 Run file** | Select a folder and press Enter to open it, or Backspace to go to its parent. Press Enter on a file to preview its commands, then Enter again to confirm the run. To start in another folder, use `just tui ~/my-gcode`. |
| **3 G-code** | Press Enter to request motion. Once granted, type `M114` and press Enter to read the position. You keep the reservation when switching tabs. Press Esc in G-code to release it. |
| **4 Activity** | See when a reservation changed, who sent a command, or when the controller reported an error. Each event has one row with the time, user and event. The latest 30 appear newest first and clear when the service restarts. |

To see a reservation arrive, open a second terminal in the same checkout. Copy the socket path from Status and run `software/machine/.venv/bin/frikkbot --socket <path> console` with that path. Your account now holds motion. Press Ctrl-D in the second terminal to release it. Use `tui` in place of `console` to open a second view of the same simulator.

To operate a shared machine, use [`just tui-machine` over SSH](../software/access/README.md#open-the-machine-tui).

<details>
<summary>Setup details and troubleshooting</summary>

- Check `just --version` and `python3 --version` in the terminal where you will run setup. To choose another installed Python, run `export FRIKKBOT_PYTHON=python3.12` before `just setup`.
- Setup reads the machine service’s dependency lock and creates `software/machine/.venv/`. It uses `uv` from your PATH when available, or installs a pinned copy in the service’s ignored `.setup/` directory. The first install needs package-index access. Rerun `just setup` if the executable is missing.
- Each simulation uses its own temporary Unix socket, pseudo-terminal and state file. If a line of G-code is rejected, the CLI identifies it in the input file.
- The first run has also been exercised on Windows 11 with Ubuntu 22.04 under WSL. The test suite has run on Apple Silicon macOS and Debian Linux amd64.

</details>

[Use the Python client](../software/machine/README.md#use-the-python-client) · [Connect to the machine](../software/access/README.md) · [Look up measured travel](../machine/README.md)
