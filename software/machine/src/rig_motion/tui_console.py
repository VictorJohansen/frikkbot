"""A direct G-code console holding one service reservation until released."""
import queue
import socket
import threading
import time
from collections import deque
from dataclasses import dataclass

from . import gcode
from .client import CommandRejected, Reservation, RigError


@dataclass(frozen=True)
class ConsoleState:
    phase: str
    message: str
    lines: tuple[str, ...]


class ConsoleSession:
    def __init__(self, rig):
        self.rig = rig
        self._lock = threading.Lock()
        self._phase = "idle"
        self._message = "Ready to reserve motion"
        self._lines = deque(maxlen=200)
        self._commands = queue.SimpleQueue()
        self._worker = None
        self._pending_socket = None
        self._granted_at = None
        self._held_since = 0.0
        self._release_message = ""

    def snapshot(self):
        with self._lock:
            return ConsoleState(self._phase, self._message, tuple(self._lines))

    def acquire(self):
        with self._lock:
            if self._phase != "idle":
                return False
            self._phase = "queued"
            self._message = "Waiting for motion"
            self._release_message = ""
            self._commands = queue.SimpleQueue()
            self._worker = threading.Thread(target=self._run, name="frikkbot-console")
            self._worker.start()
            return True

    def send(self, line):
        if "\r" in line or "\n" in line:
            raise ValueError("Enter one G-code command per line")
        command = gcode.strip_comment(line)
        if not command.isascii() or not command.isprintable() or not gcode.command_word(command):
            raise ValueError("Enter an ASCII G-code command, for example M114")
        with self._lock:
            if self._phase != "held":
                return False
            self._lines.append("> " + command)
            self._phase = "sending"
            self._message = "Waiting for the controller"
            self._commands.put(command)
            return True

    def release(self):
        with self._lock:
            if self._phase in ("idle", "releasing"):
                return False
            self._request_release("Request withdrawn" if self._phase == "queued" else "Motion released")
            return True

    def _request_release(self, message):
        """Called with the lock held. Only the worker reads and closes its connection."""
        self._phase = "releasing"
        self._message = "Closing the console reservation"
        self._release_message = message
        self._commands.put(None)
        if self._pending_socket is not None:
            try:
                self._pending_socket.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass  # Already closed during acquisition.

    def observe(self, status, poll_started):
        """Refresh idle/forced releases without sending commands that renew the lease."""
        with self._lock:
            if self._phase != "held" or poll_started < self._held_since:
                return
            holder = status.get("holder")
            if holder:
                if self._granted_at is not None and holder.get("granted_at") == self._granted_at:
                    return
                # Older services may only return the token when granting a request.
                if (self._granted_at is None and holder.get("owner") == self.rig.owner
                        and holder.get("mode") == "console" and holder.get("purpose") == "G-code terminal"):
                    return
            for event in reversed(status.get("recent", [])):
                if (self._granted_at is not None and event.get("granted_at") == self._granted_at
                        and event.get("kind") == "reservation.released"):
                    reason = event.get("reason")
                    self._request_release(f"Motion released: {reason}" if reason else "Motion released")
                    return
            self._request_release("Motion reservation ended")

    def close(self):
        self.release()
        if self._worker is not None:
            self._worker.join()

    def _connected(self, sock):
        with self._lock:
            if self._phase == "releasing":
                raise RigError("cancelled", "Request withdrawn")
            self._pending_socket = sock

    def _run(self):
        error = ""
        try:
            with Reservation(self.rig, "G-code terminal", wait=True, timeout=None,
                             mode="console", resources=("motion",), _on_connect=self._connected) as job:
                with self._lock:
                    self._pending_socket = None
                    if self._phase == "releasing":
                        return
                    self._granted_at = job.granted_at
                    self._held_since = time.monotonic()
                    self._phase = "held"
                    self._message = "Motion reserved"
                    self._lines.append(self._message)
                while (command := self._commands.get()) is not None:
                    try:
                        reply = [*job.send(command), "ok"]
                    except CommandRejected as exc:
                        reply = [str(exc)]
                    with self._lock:
                        self._lines.extend(reply)
                        if self._phase == "sending":
                            self._phase = "held"
                            self._message = "Motion reserved"
        except Exception as exc:
            error = str(exc) or type(exc).__name__
        finally:
            with self._lock:
                self._pending_socket = None
                self._granted_at = None
                self._phase = "idle"
                # Withdrawing a pending socket also wakes the worker with a read error.
                if self._release_message == "Request withdrawn":
                    error = ""
                self._message = error or self._release_message or "Motion reservation ended"
                self._lines.append(self._message)
