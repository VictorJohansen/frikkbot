"""
marlin_simulator.py
===================

A simulated Marlin board on a pseudo-terminal, for tests and for trying rig-motion
without the rig (`rig-motion serve --fake`). It answers like the frikkbot build where it
matters to rig-motion: axes X (R), Z (H), A (theta) and a dormant Y; M115 identity with
the emergency-parser capability; 'ok' after every line; M400 waits for queued moves;
switches at the top of Z and the outer end of X stop moves; M112 halts it until reset.

With homing disabled, simulated G28 commands are refused. With homing enabled,
G28 X Z sets the homed positions and activates the configured soft limits.
"""
import os
import queue
import select
import threading
import time
import tty

STEPS_PER_UNIT = {"X": 640 / 7, "Y": 1.0, "Z": 1280.0, "A": 640 / 9}


class FakeMarlin:
    def __init__(self, *, homing=False, home_pos=None, soft_min=None, time_scale=0.0,
                 identity_build="FrikkBot-General-fake", spindle=False, backoff_post_mm=2.0):
        """time_scale: seconds of simulated motion per second of real motion (0 = instant).
        spindle=True mimics the theta spindle build (M3/M4/M5, Cap:THETA_SPINDLE).
        backoff_post_mm: how far the homing build moves off each switch after G28."""
        self.homing = homing
        self.backoff_post_mm = backoff_post_mm
        self.spindle = spindle
        self.home_pos = home_pos or {"X": 200.0, "Z": 250.0}     # where the switches are
        self.soft_min = soft_min or {"X": 5.0, "Z": 3.0}
        self.time_scale = time_scale
        self.identity = (f"FIRMWARE_NAME:Marlin 2.1.2.8 {identity_build} (source-pinned) "
                         "SOURCE_CODE_URL:github.com/MarlinFirmware/Marlin PROTOCOL_VERSION:1.0 "
                         f"MACHINE_TYPE:FrikkBot {'HRT spindle' if spindle else 'general HRT'} "
                         "EXTRUDER_COUNT:0 AXIS_COUNT:4 "
                         "UUID:00000000-0000-0000-0000-000000000000")
        self.master, self._slave = os.openpty()
        tty.setraw(self._slave)        # no echo before the client configures the port
        self.path = os.ttyname(self._slave)
        self.received = []             # every line the "board" was sent, for tests
        self._lock = threading.Lock()
        self._commands = queue.Queue()
        self._abort = threading.Event()
        self._stop = threading.Event()
        self._power_on_state()
        self._reader = threading.Thread(target=self._read_loop, daemon=True)
        self._worker = threading.Thread(target=self._work_loop, daemon=True)

    def _power_on_state(self):
        self.position = {"X": 0.0, "Y": 0.0, "Z": 0.0, "A": 0.0}
        self.relative = False
        self.halted = False
        self.homed = set()
        self.busy_until = 0.0
        self.feed = 1000.0
        self.spindle_rpm = 0.0         # signed: + anticlockwise (M4), - clockwise (M3)

    # -- lifecycle -----------------------------------------------------------

    def start(self, banner=True):
        self._reader.start()
        self._worker.start()
        if banner:
            self.boot()
        return self

    def boot(self):
        """Power-on/reset: clear all state and print the boot banner."""
        with self._lock:
            self._abort.set()
            while not self._commands.empty():
                self._commands.get_nowait()
            self._power_on_state()
            self._abort.clear()
        self._send("start", "echo:Marlin 2.1.2.8", "echo: Last Updated: 2026-10-16",
                   "echo:Free Memory: 4321  PlannerBufferBytes: 1232")

    def make_link(self, baud=115200, reset_on_open=True, **kwargs):
        """A MarlinLink wired to this fake board. reset_on_open=True behaves like the real
        board on first open (DTR resets it, so it prints its banner); False like a reopen
        with HUPCL off (the board just keeps running)."""
        from .marlin import MarlinLink

        link = MarlinLink(self.path, baud, reset_fn=self.boot, **kwargs)
        open_serial = link._open_serial

        def factory():
            ser = open_serial()
            if reset_on_open:
                self.boot()
            return ser

        link._serial_factory = factory
        return link

    def close(self):
        if self._stop.is_set():
            return
        self._stop.set()
        self._abort.set()
        for thread in (self._reader, self._worker):
            if thread.is_alive():
                thread.join(timeout=1)
        for fd in (self.master, self._slave):
            try:
                os.close(fd)
            except OSError:
                pass

    # -- I/O -----------------------------------------------------------------

    def _send(self, *lines):
        data = "".join(line + "\n" for line in lines).encode("ascii")
        try:
            os.write(self.master, data)
        except OSError:
            pass

    def _read_loop(self):
        buffer = b""
        while not self._stop.is_set():
            try:
                # A blocking PTY read can keep close() waiting indefinitely on macOS.
                readable, _, _ = select.select([self.master], [], [], 0.1)
                if not readable:
                    continue
                chunk = os.read(self.master, 1024)
            except OSError:
                return
            buffer += chunk
            while b"\n" in buffer:
                raw, buffer = buffer.split(b"\n", 1)
                line = raw.decode("ascii", errors="replace").strip()
                if not line:
                    continue
                self.received.append(line)
                if line.split()[0].upper() == "M112":   # the emergency parser acts at once
                    self._halt()
                elif not self.halted:
                    self._commands.put(line)

    def _halt(self):
        self.halted = True
        self._abort.set()
        self._send("Error:Printer halted. kill() called!")

    def _work_loop(self):
        while not self._stop.is_set():
            try:
                line = self._commands.get(timeout=0.1)
            except queue.Empty:
                continue
            if self.halted:
                continue
            replies = self._execute(line)
            if not self.halted:
                self._send(*replies, "ok")

    # -- commands ------------------------------------------------------------

    def _params(self, line):
        out = {}
        for token in line.split()[1:]:
            letter, value = token[0].upper(), token[1:]
            out[letter] = float(value) if value else None
        return out

    def _execute(self, line):
        word = line.split()[0].upper()
        p = self._params(line)
        if word == "M115":
            caps = ["Cap:THETA_SPINDLE:1"] if self.spindle else []
            return caps + [self.identity, "Cap:EMERGENCY_PARSER:1", "Cap:AUTOREPORT_POS:0"]
        if word == "M114":
            pos = self.position
            counts = {k: round(v * STEPS_PER_UNIT[k]) for k, v in pos.items()}
            spindle = [f"Spindle RPM requested:{self.spindle_rpm:g} ramped:{self.spindle_rpm:g}"] \
                if self.spindle else []
            return spindle + [f"X:{pos['X']:.2f} Y:{pos['Y']:.2f} Z:{pos['Z']:.2f} A:{pos['A']:.2f} "
                              f"Count X:{counts['X']} Y:{counts['Y']} Z:{counts['Z']} A:{counts['A']}"]
        if word in ("M3", "M4") and self.spindle:
            if p.get("S") is None:
                return ["Error:S is required"]
            self.spindle_rpm = (-1 if word == "M3" else 1) * p["S"]
            return []
        if word == "M5" and self.spindle:
            self._wait_until(self.busy_until)
            self.spindle_rpm = 0.0
            return []
        if word in ("G0", "G1") and self.spindle_rpm and "A" in p:
            return ["Error:A is owned by the running spindle"]
        if word == "M119":
            return ["Reporting endstop status",
                    f"x_max: {'TRIGGERED' if self._at_switch('X') else 'open'}",
                    f"z_max: {'TRIGGERED' if self._at_switch('Z') else 'open'}"]
        if word == "M503":
            return ["echo:; Steps per unit:", "echo:  M92 X91.42858 Y1.00000 Z1280.00000 A71.11112"]
        if word == "M92" and not p:
            return ["echo:  M92 X91.42858 Y1.00000 Z1280.00000 A71.11112"]
        if word in ("G90", "G91"):
            self.relative = word == "G91"
            return []
        if word in ("G0", "G1"):
            return self._move(p)
        if word == "G92":
            for axis, value in p.items():
                if axis in self.position and value is not None:
                    self.position[axis] = value
            return []
        if word == "G28":
            if not self.homing:
                return ["Error:Homing is not configured"]
            if "A" in p or "Y" in p:
                return ["Error:FrikkBot G28 homes only X (R) and Z (H); A and Y have no switch"]
            axes = [a for a in p if a in "XZ"] or ["X", "Z"]
            for axis in sorted(axes, key=lambda a: a != "Z"):      # HOME_Z_FIRST
                if self._at_switch(axis):
                    # As on the deployed build (16-18 Oct): homing that starts on a pressed
                    # switch can leave it pressed after the bump back-off, which trips
                    # DETECT_BROKEN_ENDSTOP and halts the board.
                    self._send(f"echo:Bad {axis} Endstop?", "echo:Homing Failed")
                    self._halt()
                    return []
                self.position[axis] = self.home_pos[axis] - self.backoff_post_mm
                self.homed.add(axis)
            return []
        if word == "M400":
            return self._wait_until(self.busy_until)
        if word == "G4":
            seconds = (p.get("S") or 0) + (p.get("P") or 0) / 1000
            return self._wait_until(time.monotonic() + seconds * self.time_scale)
        if word in ("G21", "M17", "M18", "M84", "M92", "M120", "M121", "M201", "M203",
                    "M204", "M205", "M206", "M211", "M500"):
            return []
        return [f'echo:Unknown command: "{line}"']

    def _at_switch(self, axis):
        return self.position[axis] >= self.home_pos[axis] - 1e-6

    def _move(self, p):
        if p.get("F"):
            self.feed = p["F"]
        hits = []
        distance = 0.0
        for axis in ("X", "Y", "Z", "A"):
            if axis not in p or p[axis] is None:
                continue
            start = self.position[axis]
            target = start + p[axis] if self.relative else p[axis]
            if axis in self.homed:           # soft limits only apply to homed axes
                target = min(max(target, self.soft_min[axis]), self.home_pos[axis])
            if axis in self.home_pos and target > self.home_pos[axis] and target > start:
                target = self.home_pos[axis]  # the switch stops it
                hits.append(f"echo:endstops hit: {axis}:{target:.2f}")
            distance = max(distance, abs(target - start))
            self.position[axis] = target
        duration = distance / max(self.feed / 60.0, 1e-6) * self.time_scale
        self.busy_until = max(self.busy_until, time.monotonic()) + duration
        return hits

    def _wait_until(self, until):
        last_busy = time.monotonic()
        while time.monotonic() < until:
            if self._abort.wait(0.02):
                return []
            if time.monotonic() - last_busy > 1.0:
                self._send("echo:busy: processing")
                last_busy = time.monotonic()
        return []
