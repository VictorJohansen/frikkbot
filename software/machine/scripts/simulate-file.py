"""Run a G-code file or the terminal interface on a private Marlin simulator."""
import argparse
from contextlib import contextmanager
import json
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import tomllib

from rig_motion.client import RigClient, RigError
from rig_motion.gcode import parse_position


CLI = Path(sys.executable).with_name("frikkbot")


def wait_for_board(client, service):
    deadline = time.monotonic() + 12
    while time.monotonic() < deadline:
        if service.poll() is not None:
            raise RuntimeError(f"Simulator exited during startup (code {service.returncode}).")
        try:
            if client.status()["controller"]["connected"]:
                return
        except RigError as error:
            if error.code not in {"not_running", "timeout"}:
                raise
        time.sleep(0.1)
    raise RuntimeError("Simulator did not report a connected board within 12 seconds.")


def exit_on_termination(signum, frame):
    raise SystemExit(128 + signum)


def camera_config(directory):
    """Use the build's resource names and tags, with new, private camera locks."""
    example = Path(__file__).resolve().parents[2] / "deploy" / "rig-motion.toml.example"
    with example.open("rb") as stream:
        build = tomllib.load(stream)
    lines = ["[reservations]", f"lock_dir = {json.dumps(str(directory / 'locks'))}", "[cameras]"]
    lines.extend(f'{json.dumps(name)} = ""' for name in build["cameras"])
    lines.append("[resource_tags]")
    lines.extend(f"{json.dumps(name)} = {json.dumps(tag)}" for name, tag in build["resource_tags"].items())
    config = directory / "simulator.toml"
    config.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return config


@contextmanager
def local_simulator(*, cameras=False):
    # A short path also fits the Unix socket name limit on macOS.
    with tempfile.TemporaryDirectory(prefix="frikkbot-", dir="/tmp") as directory:
        directory = Path(directory)
        socket = str(directory / "rig.sock")
        state = str(directory / "state.json")
        client = RigClient(socket_path=socket, owner="local simulation", timeout=1)
        args = [CLI, "serve", "--simulate", "--socket-path", socket, "--state", state]
        if cameras:
            args.extend(["--config", camera_config(directory)])
        log_path = directory / "simulator.log"
        with log_path.open("w+") as log, subprocess.Popen(
            args, stdout=log, stderr=subprocess.STDOUT,
        ) as service:
            try:
                try:
                    wait_for_board(client, service)
                except RuntimeError:
                    log.seek(0)
                    sys.stderr.write(log.read())
                    raise
                yield client
            finally:
                if service.poll() is None:
                    service.send_signal(signal.SIGINT)
                    try:
                        service.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        service.kill()


def simulate(program):
    if program.is_dir():
        if not (sys.stdin.isatty() and sys.stdout.isatty()):
            raise ValueError("Choosing from a directory needs a terminal. Pass a file path instead.")
        arguments, working_directory = [], program
    elif program.is_file():
        arguments, working_directory = ["--", program], None
    else:
        raise ValueError(f"Cannot find a G-code file or directory at {program}")
    with local_simulator() as client:
        subprocess.run([CLI, "--socket", client.socket_path, "run", *arguments],
                       cwd=working_directory, check=True)
        position = parse_position(client.query("M114"))
        if not position:
            raise RuntimeError("Simulator returned no readable position.")
        if client.status()["holder"] is not None:
            raise RuntimeError("The file finished with motion still reserved.")
        coordinates = "  ".join(f"{axis}={value:g}" for axis, value in position.items())
        print(f"Simulated position: {coordinates}\nMotion reservation released.")


def terminal(directory):
    if not directory.is_dir():
        raise ValueError(f"Cannot find a G-code directory at {directory}")
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        raise ValueError("Open an interactive terminal to use the TUI.")
    with local_simulator(cameras=True) as client:
        subprocess.run([CLI, "--socket", client.socket_path, "tui", "--", directory], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tui", action="store_true", help="open the terminal interface")
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    signal.signal(signal.SIGTERM, exit_on_termination)
    try:
        if args.tui:
            terminal(args.path)
        else:
            simulate(args.path)
    except KeyboardInterrupt:
        sys.exit(130)
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
