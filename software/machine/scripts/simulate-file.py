"""Run a G-code file with a private, temporary Marlin simulator."""
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time

from rig_motion.client import RigClient, RigError
from rig_motion.gcode import parse_position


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


def simulate(program):
    if program.is_dir():
        if not (sys.stdin.isatty() and sys.stdout.isatty()):
            raise ValueError("Choosing from a directory needs a terminal. Pass a file path instead.")
        arguments, working_directory = [], program
    elif program.is_file():
        arguments, working_directory = ["--", program], None
    else:
        raise ValueError(f"Cannot find a G-code file or directory at {program}")
    cli = Path(sys.executable).with_name("frikkbot")
    # A short path also fits the Unix socket name limit on macOS.
    with tempfile.TemporaryDirectory(prefix="frikkbot-", dir="/tmp") as directory:
        socket = str(Path(directory, "rig.sock"))
        state = str(Path(directory, "state.json"))
        client = RigClient(socket_path=socket, owner="local simulation", timeout=1)
        log_path = Path(directory, "simulator.log")
        with log_path.open("w+") as log, subprocess.Popen(
            [cli, "serve", "--simulate", "--socket-path", socket, "--state", state],
            stdout=log, stderr=subprocess.STDOUT,
        ) as service:
            try:
                try:
                    wait_for_board(client, service)
                except RuntimeError:
                    log.seek(0)
                    sys.stderr.write(log.read())
                    raise
                subprocess.run([cli, "--socket", socket, "run", *arguments],
                               cwd=working_directory, check=True)
                position = parse_position(client.query("M114"))
                if not position:
                    raise RuntimeError("Simulator returned no readable position.")
                if client.status()["holder"] is not None:
                    raise RuntimeError("The file finished with motion still reserved.")
                coordinates = "  ".join(f"{axis}={value:g}" for axis, value in position.items())
                print(f"Simulated position: {coordinates}\nMotion reservation released.")
            finally:
                if service.poll() is None:
                    service.send_signal(signal.SIGINT)
                    try:
                        service.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        service.kill()


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, exit_on_termination)
    try:
        simulate(Path(sys.argv[1]))
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
