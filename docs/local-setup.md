# Run a G-code file locally

From the repository root, use a POSIX environment with Python 3.11 or later, Python's `venv` module and [just](https://just.systems/man/en/). The simulator uses a Unix socket and a pseudo-terminal. On Windows, open a WSL Linux terminal and use the Linux build of `just`. Check `just --version` and `python3 --version` there. If your default Python is older and Python 3.12 is installed, use `export FRIKKBOT_PYTHON=python3.12` before setup.

Setup and the sample below have run on Windows 11 with Ubuntu 22.04 under WSL. The test suite has also run on Apple Silicon macOS and Debian Linux amd64.

## Set up the checkout

```sh
just setup
```

Setup uses the machine service’s dependency lock. If `uv` is on your PATH, setup uses it. Otherwise setup installs a pinned copy into an ignored `.setup/` folder inside the machine service. The service and CLI live in `software/machine/.venv/`. Setup can be rerun. Initial dependency downloads require package-index access. Set `FRIKKBOT_PYTHON` to the Python executable you want to use if `python3` points elsewhere.

## Run the first file

```sh
just simulate
```

This starts a fresh simulated board, runs the [sample G-code file](../software/machine/examples/first-move.gcode) under one motion reservation and asks for its final position. Look for `X=5` and `Motion reservation released.` The socket and state live in a private temporary directory for this invocation. The simulator exits when the command finishes.

To try your own text file, pass its path (absolute or relative to the repository root). For example:

```sh
just simulate 'software/machine/examples/first-move.gcode'
```

To use the terminal picker against the same isolated simulator, give a directory instead. From an interactive terminal, try:

```sh
just simulate software/machine/examples/
```

Use the arrows to highlight a file, Enter to run it or Esc to leave. A script can pass a filename directly.

To test the shared service, drive-scale calculator and firmware recipe:

```sh
just test
```

If the executable is missing, run `just setup` in this checkout. A rejected G-code line is reported against the input file. A simulated position shows what this software interpreted. Verification of physical travel calls for the corresponding [machine record](../machine/README.md) and a measurement on that build.

See the [machine service](../software/machine/README.md) for client and CLI details. The [firmware build guide](../firmware/README.md) lists the hosts used to reproduce the controller image.
