"""Preview a G-code program and run the reviewed commands off the terminal UI thread."""
import socket
import threading
from dataclasses import dataclass

from . import gcode
from .client import Reservation, RigError


def load_program(path):
    """Read once so the confirmed preview is exactly the program that runs."""
    try:
        source = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        raise ValueError(f"Cannot read {path}: {exc}") from exc
    commands = []
    for number, raw in enumerate(source.splitlines(), 1):
        line = gcode.strip_comment(raw)
        if not line:
            continue
        if not line.isascii() or not gcode.command_word(line):
            raise ValueError(f"{path}:{number}: expected an ASCII G-code command")
        commands.append((number, line))
    if not commands:
        raise ValueError(f"{path}: file contains no commands")
    return tuple(commands)


def send_program(job, path, commands, *, on_line=None, on_reply=None):
    """Send the reviewed commands, preserving the original line number on failure."""
    for number, line in commands:
        if on_line is not None:
            on_line(number, line)
        try:
            replies = job.send(line)
        except RigError as exc:
            raise ValueError(f"{path}:{number}: {exc}") from exc
        if on_reply is not None:
            for reply in replies:
                on_reply(reply)


@dataclass(frozen=True)
class RunState:
    phase: str
    message: str
    line_number: int | None = None


class FileRun:
    """One confirmed run. A pending acquisition can be withdrawn without sending motion."""
    def __init__(self, rig, path, commands):
        self.rig = rig
        self.path = path
        self.commands = commands
        self._lock = threading.Lock()
        self._state = RunState("ready", f"{len(commands)} commands")
        self._pending = None
        self._worker = threading.Thread(target=self._run, name="frikkbot-file-run")

    def start(self):
        with self._lock:
            if self._state.phase != "ready":
                raise RuntimeError("File run already started")
            self._state = RunState("queued", "Waiting for motion")
            self._worker.start()

    def snapshot(self):
        with self._lock:
            return self._state

    def join(self, timeout=None):
        if self._worker.ident is not None:
            self._worker.join(timeout)

    def cancel_wait(self):
        with self._lock:
            if self._state.phase != "queued":
                return False
            self._state = RunState("cancelled", "Request withdrawn")
            if self._pending is not None:
                # Wake the worker's blocking acquire and let the server withdraw this
                # request. Closing its makefile here instead can block the UI thread.
                try:
                    self._pending.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass  # The service or the worker already closed the connection.
            return True

    def _connected(self, sock):
        with self._lock:
            if self._state.phase == "cancelled":
                raise RigError("cancelled", "Request withdrawn")
            self._pending = sock

    def _line_started(self, number, line):
        with self._lock:
            self._state = RunState("running", f"Line {number}: {line}", number)

    def _run(self):
        try:
            with Reservation(self.rig, f"run {self.path.name}", wait=True, timeout=None,
                             mode="job", resources=("motion",), _on_connect=self._connected) as job:
                with self._lock:
                    self._pending = None
                    if self._state.phase == "cancelled":
                        return
                    self._state = RunState("running", "Motion reserved")
                send_program(job, self.path, self.commands, on_line=self._line_started)
                with self._lock:
                    self._state = RunState("finishing", "Waiting for motion to finish")
                job.wait()
            with self._lock:
                self._state = RunState("done", f"Completed {len(self.commands)} commands. Motion released.")
        except Exception as exc:
            # The worker cannot propagate an exception through the curses event loop.
            with self._lock:
                if self._state.phase != "cancelled":
                    self._state = RunState("failed", str(exc) or type(exc).__name__,
                                           self._state.line_number)
        finally:
            with self._lock:
                self._pending = None
