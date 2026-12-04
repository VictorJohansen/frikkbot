"""
client.py
=========

Talk to the rig-motion service from Python. No dependencies beyond the standard library,
so any project can vendor or install it.

    from rig_motion.client import RigClient

    rig = RigClient(owner="platter-test")
    print(rig.status()["holder"])        # current motion reservation
    print(rig.position())                # {'X': .., 'Y': .., 'Z': .., 'A': ..}

    with rig.reserve("rotate platter by 10 degrees") as job:
        job.send("G91")
        job.move(theta=10, feed=600)                # G1 A10 F600
        job.wait()                                  # M400 waits for motion to finish
    # leaving the block releases the rig (after an M400) for the next job in the queue

Errors: RigError (with .code) for anything the service refuses; CommandRejected when
Marlin itself rejected a line (unknown command, error); RigTimeout when no 'ok' came
back in time, in which case the command may or may not have run.
"""
import getpass
import json
import os
import socket
import sys

DEFAULT_SOCKET = "/run/rig-motion/rig.sock"

# Machine axis names (frikkbot's) -> G-code letters on the current firmware
AXES = {"H": "Z", "R": "X", "theta": "A"}


class RigError(RuntimeError):
    def __init__(self, code, message, reply=None):
        super().__init__(message)
        self.code = code
        self.reply = reply


class RigTimeout(RigError):
    pass


class CommandRejected(RigError):
    pass


def default_owner():
    prog = os.path.basename(sys.argv[0]) if sys.argv and sys.argv[0] else "python"
    return f"{prog} ({getpass.getuser()})"


def default_socket():
    return os.environ.get("RIG_MOTION_SOCKET", DEFAULT_SOCKET)


class _Connection:
    def __init__(self, socket_path, timeout):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(timeout)
        try:
            self.sock.connect(socket_path)
        except (FileNotFoundError, ConnectionRefusedError) as exc:
            self.sock.close()
            raise RigError("not_running", f"rig-motion isn't running at {socket_path} ({exc})") from exc
        except PermissionError as exc:
            self.sock.close()
            raise RigError("permission", f"no permission for {socket_path}: is your user in the "
                                         f"socket's group?") from exc
        self.file = self.sock.makefile("rwb")
        self._next_id = 0

    def call(self, request, timeout="keep"):
        if timeout != "keep":
            self.sock.settimeout(timeout)
        self._next_id += 1
        request = {**request, "id": self._next_id}
        try:
            self.file.write((json.dumps(request) + "\n").encode())
            self.file.flush()
            raw = self.file.readline()
        except socket.timeout as exc:
            raise RigTimeout("timeout", f"no answer from rig-motion to {request['op']}") from exc
        if not raw:
            raise RigError("disconnected", "rig-motion closed the connection")
        response = json.loads(raw)
        if not response.get("ok"):
            code = response.get("code", "error")
            cls = RigTimeout if code == "timeout" else RigError
            raise cls(code, response.get("error", "request failed"))
        return response

    def lines(self):
        """Yield further JSON lines (used by subscriptions)."""
        for raw in self.file:
            yield json.loads(raw)

    def close(self):
        try:
            self.file.close()
        finally:
            self.sock.close()


def _check(reply, line):
    if reply is None:
        return []
    if reply.get("error"):
        raise CommandRejected("rejected", f"Marlin rejected {line!r}: {reply['error']}", reply)
    return reply["lines"]


def move_line(feed=None, **axes):
    """A G1 line from axis names or letters: move_line(R=10, theta=30, feed=600)."""
    parts = ["G1"]
    for name, value in axes.items():
        letter = AXES.get(name, name).upper()
        if letter not in "XYZA" or len(letter) != 1:
            raise ValueError(f"unknown axis {name!r} (use H, R, theta or X, Z, A)")
        parts.append(f"{letter}{value:g}")
    if feed is not None:
        parts.append(f"F{feed:g}")
    return " ".join(parts)


class RigClient:
    def __init__(self, socket_path=None, owner=None, timeout=30.0):
        self.socket_path = socket_path or default_socket()
        self.owner = owner or default_owner()
        self.timeout = timeout

    def _call(self, request, timeout=None):
        conn = _Connection(self.socket_path, timeout or self.timeout)
        try:
            return conn.call(request)
        finally:
            conn.close()

    # -- anyone, any time --------------------------------------------------------

    def status(self):
        return self._call({"op": "status"})["status"]

    def query(self, line):
        """A report-only command (M114, M119, M115, M503, M92 without values, ...)."""
        return _check(self._call({"op": "query", "line": line})["reply"], line)

    def position(self):
        from .gcode import parse_position
        return parse_position(self.query("M114"))

    def endstops(self):
        from .gcode import parse_endstops
        return parse_endstops(self.query("M119"))

    def stop(self):
        """Emergency stop (M112) for everyone. The board then needs `reset()`."""
        self._call({"op": "stop", "by": self.owner})

    def reset(self, force=False):
        return self._call({"op": "reset", "by": self.owner, "force": force}, timeout=30)["status"]

    def connect(self):
        return self._call({"op": "connect"}, timeout=30)["status"]

    def force_release(self, resource="motion"):
        """Take a resource (and everything its reservation holds) away from whoever holds
        it, e.g. a hung script."""
        return self._call({"op": "release", "force": True, "by": self.owner,
                           "resource": resource})["released"]

    def cameras(self):
        """{name: {"held_by": ..., "in_use_outside": ..., "lock_file": ...}} per camera."""
        return self.status().get("cameras", {})

    def events(self):
        """Yield service events as they happen (blocks; for monitors and UIs)."""
        conn = _Connection(self.socket_path, None)
        try:
            conn.call({"op": "subscribe"})
            for message in conn.lines():
                yield message["event"]
        finally:
            conn.close()

    # -- reservations ----------------------------------------------------------

    def reserve(self, purpose, wait=True, timeout=None, mode="job", resources=("motion",)):
        """Hold rig resources for a job: 'motion' and/or camera names ('oakd', 'usbcam').
        All of them are granted together; until then the request waits in the queue
        (visible in `status`), unless wait=False, which raises RigError('busy') instead.
        Use as a context manager. A camera reservation means rig-motion holds that
        camera's lock for you: open the camera yourself once it's granted."""
        return Reservation(self, purpose, wait, timeout, mode, resources)


class Reservation:
    def __init__(self, client, purpose, wait, timeout, mode, resources=("motion",), *, _on_connect=None):
        self.client = client
        self.purpose = purpose
        self.resources = tuple(resources)
        self._conn = _Connection(client.socket_path, None)   # waiting in the queue may take long
        try:
            if _on_connect is not None:
                _on_connect(self._conn.sock)
            response = self._conn.call({"op": "acquire", "owner": client.owner, "purpose": purpose,
                                        "mode": mode, "wait": wait, "timeout": timeout,
                                        "resources": list(self.resources)})
        except BaseException:
            self._conn.close()
            raise
        self.token = response["token"]
        self.granted_at = response.get("holder", {}).get("granted_at")
        self.released = False

    def send(self, line, check=True):
        """Send one line; returns Marlin's reply lines (without the 'ok')."""
        if self.released:
            raise RigError("not_holder", "this reservation was released")
        reply = self._conn.call({"op": "send", "token": self.token, "line": line})["reply"]
        return _check(reply, line) if check else (reply or {}).get("lines", [])

    def run(self, *lines):
        return [self.send(line) for line in lines]

    def move(self, feed=None, **axes):
        """job.move(R=-5, feed=300) or job.move(theta=10). Uses the current G90/G91 mode."""
        return self.send(move_line(feed, **axes))

    def wait(self):
        """Block until all queued motion has finished (M400)."""
        return self.send("M400")

    def home(self, axes="Z X", backoff_mm=10.0, feed=300):
        """G28 for the axes with switches (H/Z and R/X), safely.

        Homing that starts on an already pressed switch can leave it pressed after
        Marlin's bump back-off; the deployed build then reports "Bad X Endstop?" and
        halts the board (seen 18 Oct). So any axis whose switch reads TRIGGERED is first
        moved backoff_mm away from it, and homing is refused if it stays pressed.
        Leaves the controller in absolute mode (G90).
        """
        from .gcode import parse_endstops

        letters = [a for a in axes.upper().split() if a in ("X", "Z")]
        if not letters:
            raise ValueError("only X (R) and Z (H) have home switches")
        pressed = [a for a in letters if parse_endstops(self.send("M119")).get(f"{a.lower()}_max") == "TRIGGERED"]
        if pressed:
            self.send("G91")
            for axis in pressed:                     # away from a max-side switch = negative
                self.send(f"G1 {axis}-{backoff_mm:g} F{feed:g}")
            self.send("M400")
            states = parse_endstops(self.send("M119"))
            stuck = [a for a in pressed if states.get(f"{a.lower()}_max") == "TRIGGERED"]
            if stuck:
                raise RigError("switch_stuck", f"{', '.join(stuck)} switch still pressed after moving "
                                               f"{backoff_mm:g} mm away; check it before homing")
        self.send("G90")
        return self.send("G28 " + " ".join(letters))

    def release(self):
        if self.released:
            return
        self.released = True
        try:
            self._conn.call({"op": "release", "token": self.token})
        except RigError:
            pass                  # closing the connection releases it anyway
        finally:
            self._conn.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.release()
