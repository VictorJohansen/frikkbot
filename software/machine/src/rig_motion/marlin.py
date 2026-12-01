"""
marlin.py
=========

MarlinLink owns the serial connection to the Marlin board and speaks its line protocol:
send one line, collect every reply line until Marlin's 'ok', then the next line. It is
deliberately synchronous (a reader thread plus a lock); the asyncio service calls it
through a worker thread.

Two Marlin/Arduino facts drive the design:
    - Opening the port normally resets the Mega (DTR), which loses position and homing.
      We clear HUPCL on the tty so DTR stays asserted when the port closes; reopening it
      later (e.g. a service restart) then doesn't reset the board. Only the first open
      after the USB device appears still resets it.
    - Marlin's 'ok' carries no command identity, so exactly one line may be in flight.
      M112 is the exception: it is written immediately, past any pending command, and
      Marlin's emergency parser acts on it at once.
"""
import termios
import threading
import time
from dataclasses import dataclass, field

import serial

from . import gcode


class LinkError(RuntimeError):
    """The link can't carry the command (not open, halted, or the transport failed)."""


class LinkTimeout(LinkError):
    """No 'ok' arrived in time: the command may or may not have been executed."""


class ControllerReset(LinkError):
    """The board restarted while a command was pending."""


@dataclass
class Reply:
    line: str
    lines: list = field(default_factory=list)    # every line Marlin sent, without the final 'ok'
    error: str | None = None                      # the rejecting line, if Marlin refused it
    seconds: float = 0.0

    def as_dict(self):
        return {"line": self.line, "lines": self.lines, "error": self.error,
                "seconds": round(self.seconds, 3)}


class _Pending:
    def __init__(self, line):
        self.line = line
        self.lines = []
        self.done = threading.Event()
        self.reset = False
        self.halted = False
        self.failed = False
        self.last_activity = time.monotonic()


class MarlinLink:
    def __init__(self, device, baud=115200, *, on_line=None, serial_factory=None, reset_fn=None):
        """on_line(kind, line) is called from the reader thread for lines that aren't a
        reply to a pending command. kind is 'unsolicited', 'reset', 'halted' or
        'disconnected'. reset_fn replaces the DTR pulse (for the simulated board)."""
        self.device = device
        self.baud = baud
        self.on_line = on_line or (lambda kind, line: None)
        self._serial_factory = serial_factory or self._open_serial
        self._reset_fn = reset_fn
        self.ser = None
        self.halted = False
        self._broken = False
        self._reader = None
        self._closing = False
        self._command_lock = threading.Lock()   # one line in flight
        self._write_lock = threading.Lock()     # M112 may write while a command is pending
        self._pending = None
        self._boot_lines = []
        self._reset_event = threading.Event()

    # -- connection ----------------------------------------------------------

    def _open_serial(self):
        ser = serial.Serial(self.device, self.baud, timeout=0.05, exclusive=True)
        try:
            attrs = termios.tcgetattr(ser.fileno())
            attrs[2] &= ~termios.HUPCL          # keep DTR up on close: no reset on the next open
            termios.tcsetattr(ser.fileno(), termios.TCSANOW, attrs)
        except termios.error:
            pass
        return ser

    def open(self, boot_wait=3.0):
        """Open the port and wait for a boot banner. Returns True if the board reset
        (it printed 'start'), False if it was already running."""
        self._closing = False
        self._broken = False
        self.halted = False
        self._reset_event.clear()
        self.ser = self._serial_factory()
        self._reader = threading.Thread(target=self._read_loop, name="marlin-reader", daemon=True)
        self._reader.start()
        reset = self._reset_event.wait(boot_wait)
        if reset:
            self._wait_quiet(0.5, boot_wait)    # let the rest of the boot banner arrive
        return reset

    def _wait_quiet(self, quiet, limit):
        """Wait until no unsolicited line has arrived for `quiet` seconds (max `limit`)."""
        deadline = time.monotonic() + limit
        count = len(self._boot_lines)
        last = time.monotonic()
        while time.monotonic() < deadline:
            time.sleep(0.05)
            if len(self._boot_lines) != count:
                count, last = len(self._boot_lines), time.monotonic()
            elif time.monotonic() - last >= quiet:
                return

    def close(self):
        self._closing = True
        if self.ser is not None:
            try:
                self.ser.close()
            finally:
                self.ser = None
        if self._reader is not None:
            self._reader.join(timeout=1.0)
            self._reader = None

    @property
    def is_open(self):
        return self.ser is not None and not self._broken

    def pulse_reset(self, boot_wait=5.0):
        """Reset the board by toggling DTR (needed after M112). True if it came back."""
        if self.ser is None:
            raise LinkError("not connected")
        self._reset_event.clear()
        if self._reset_fn is not None:
            self._reset_fn()
        else:
            try:
                self.ser.dtr = False
                time.sleep(0.2)
                self.ser.dtr = True
            except OSError as exc:
                raise LinkError(f"can't pulse DTR on {self.device}: {exc}") from exc
        came_back = self._reset_event.wait(boot_wait)
        if came_back:
            self.halted = False
            self._wait_quiet(0.5, boot_wait)
        return came_back

    # -- reading -------------------------------------------------------------

    def _read_loop(self):
        buffer = b""
        while not self._closing and self.ser is not None:
            try:
                chunk = self.ser.read(self.ser.in_waiting or 1)
            except (serial.SerialException, OSError, TypeError, AttributeError):
                if not self._closing:
                    self._broken = True
                    self._fail_pending()
                    self.on_line("disconnected", "")
                return
            if not chunk:
                continue
            buffer += chunk
            while b"\n" in buffer:
                raw, buffer = buffer.split(b"\n", 1)
                line = raw.decode("ascii", errors="replace").strip()
                if line:
                    self._handle(line)

    def _handle(self, line):
        pending = self._pending
        if line == "start":
            self.halted = False
            self._boot_lines = [line]
            self._reset_event.set()
            if pending is not None:
                pending.reset = True
                pending.done.set()
            self.on_line("reset", line)
            return
        if "kill() called" in line or "Printer halted" in line:
            self.halted = True
            if pending is not None:
                pending.lines.append(line)
                pending.halted = True
                pending.done.set()
            self.on_line("halted", line)
            return
        if pending is not None and not pending.done.is_set():
            pending.last_activity = time.monotonic()
            if line == "ok" or line.startswith("ok "):
                pending.done.set()
            elif line.startswith("echo:busy:"):
                pass                             # Marlin's keep-alive: still working, extend the wait
            else:
                pending.lines.append(line)
                if "endstops hit" in line.lower():
                    self.on_line("unsolicited", line)
            return
        if line == "ok" or line.startswith("ok "):
            return                               # stray acknowledgement, e.g. after a reset
        self._boot_lines.append(line)
        self.on_line("unsolicited", line)

    def _fail_pending(self):
        pending = self._pending
        if pending is not None:
            pending.failed = True
            pending.done.set()

    # -- writing -------------------------------------------------------------

    def _write(self, text):
        if self.ser is None:
            raise LinkError("not connected")
        with self._write_lock:
            try:
                self.ser.write((text + "\n").encode("ascii"))
                self.ser.flush()
            except (serial.SerialException, OSError) as exc:
                raise LinkError(f"write failed: {exc}") from exc

    def command(self, line, timeout=10.0, wait_timeout=900.0):
        """Send one line and return its Reply once Marlin says 'ok'.

        `timeout` is the silence allowed for an ordinary command; commands that wait for
        motion (M400, G28, G4, ...) get `wait_timeout`. Marlin's 'busy' keep-alives restart
        the clock. A rejection (Error:/Unknown command) comes back in Reply.error.
        """
        text = line.strip()
        if not text.isascii():
            raise ValueError("G-code must be ASCII")
        if gcode.command_word(text) == "M112":
            self.emergency_stop()
            return Reply(text, [], None)
        with self._command_lock:
            if not self.is_open:
                raise LinkError("not connected")
            if self.halted:
                raise LinkError("controller halted (M112 or kill); reset it first")
            pending = self._pending = _Pending(text)
            started = time.monotonic()
            limit = wait_timeout if gcode.is_wait(text) else timeout
            try:
                self._write(text)
                while not pending.done.wait(0.05):
                    if not self.is_open:
                        raise LinkError("connection lost")
                    if time.monotonic() - pending.last_activity > limit:
                        raise LinkTimeout(f"no 'ok' for {text!r} within {limit:g} s; outcome unknown")
                if pending.reset:
                    raise ControllerReset(f"the board restarted while running {text!r}")
                if pending.failed or not self.is_open:
                    raise LinkError("connection lost; outcome unknown")
                error = gcode.error_in(pending.lines)
                if pending.halted:
                    error = error or "controller halted"
                return Reply(text, pending.lines, error, time.monotonic() - started)
            finally:
                self._pending = None

    def emergency_stop(self):
        """Write M112 now, even while another command is waiting for its 'ok'."""
        self._write("M112")
