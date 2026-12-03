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

<details>
<summary>Setup details and troubleshooting</summary>

- Check `just --version` and `python3 --version` in the terminal where you will run setup. To choose another installed Python, run `export FRIKKBOT_PYTHON=python3.12` before `just setup`.
- Setup reads the machine service’s dependency lock and creates `software/machine/.venv/`. It uses `uv` from your PATH when available, or installs a pinned copy in the service’s ignored `.setup/` directory. The first install needs package-index access. Rerun `just setup` if the executable is missing.
- Each simulation uses its own temporary Unix socket, pseudo-terminal and state file. If a line of G-code is rejected, the CLI identifies it in the input file.
- The first run has also been exercised on Windows 11 with Ubuntu 22.04 under WSL. The test suite has run on Apple Silicon macOS and Debian Linux amd64.

</details>

[Use the Python client](../software/machine/README.md#use-the-python-client) · [Connect to the machine](../software/access/README.md) · [Look up measured travel](../machine/README.md)
