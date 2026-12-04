"""
server.py
=========

The rig-motion service: the one process that opens the Marlin board's serial port.
Clients connect over a local Unix socket and exchange newline-delimited JSON.
The service README documents the socket protocol.

What it guarantees:
    - one G-code line in flight at a time, each reply routed back to its sender
    - reservations name the resources they need: 'motion' (the board) and any configured
      cameras (e.g. 'oakd', 'usbcam'). A reservation gets all of them at once or waits,
      so nobody holds one resource while waiting for another. Reservations that don't
      share a resource can be held at the same time
    - first come, first served per resource: a later request never overtakes an earlier
      one that waits for the same resource; `status` shows holders and the queue
    - camera reservations take an exclusive lock on the configured camera lock file.
      A program holding the same lock outside the service keeps camera requests waiting
    - motion commands only from the holder of 'motion'
    - report-only queries (M114, M119, M115, M503, ...) from anyone at any time
    - stop (M112) from anyone at any time, written past the queue
    - when a reservation ends, an M400 so the next job starts from a still machine, then
      an M114 snapshot so the last known position survives in the state file
    - on spindle firmware, an M5 when motion passes to another account or client.
      The same account using the same client label can release and reacquire motion
      while the turntable keeps spinning
    - a reservation dies with its client's connection, and a 'console' reservation is
      also released after an idle period, so a crashed script or a forgotten terminal
      can't hold the rig forever
"""
import asyncio
import fcntl
import grp
import json
import logging
import os
import secrets
import socket
import struct
import sys
import time
import tomllib
from collections import deque
from dataclasses import dataclass, field, fields
from pathlib import Path

from . import gcode
from .marlin import ControllerReset, LinkError, LinkTimeout, MarlinLink

log = logging.getLogger("rig_motion")


class ServiceError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


@dataclass
class Config:
    device: str = "/dev/serial/by-id/usb-1a86_USB2.0-Serial-if00-port0"
    baud: int = 115200
    expect_identity: str = ""        # substring the M115 FIRMWARE_NAME must contain ("" = any)
    boot_wait_s: float = 3.0
    command_timeout_s: float = 10.0
    wait_timeout_s: float = 900.0    # M400, G28, G4: wait this long for motion to finish
    home_axes: str = "XZ"            # what a bare G28 homes (theta has no switch)
    socket_path: str = "/run/rig-motion/rig.sock"
    socket_group: str = ""           # chgrp the socket to this group ("" = leave it)
    socket_mode: int = 0o660
    state_file: str = "/var/lib/rig-motion/state.json"
    console_idle_release_s: float = 60.0
    recent_events: int = 200
    lock_dir: str = "/run/rig-motion/locks"
    # camera name -> lock file ("" = <lock_dir>/<name>.lock); [cameras] table in TOML
    cameras: dict = field(default_factory=dict)
    # Optional hardware placement tags for configured resources, for display in clients.
    resource_tags: dict = field(default_factory=dict)

    @classmethod
    def load(cls, path):
        """Read a TOML file with [serial], [socket], [state], [reservations] and
        [cameras] and [resource_tags] tables."""
        with open(path, "rb") as f:
            data = tomllib.load(f)
        flat = {}
        for name, section in data.items():
            if name in {"cameras", "resource_tags"}:
                flat[name] = dict(section)
            elif isinstance(section, dict):
                flat.update(section)
        names = {f.name for f in fields(cls)}
        unknown = set(flat) - names
        if unknown:
            raise ValueError(f"unknown settings in {path}: {', '.join(sorted(unknown))}")
        config = cls(**flat)
        for resource, tag in config.resource_tags.items():
            if resource != "motion" and resource not in config.cameras:
                raise ValueError(f"unknown resource in [resource_tags]: {resource}")
            if not isinstance(tag, str) or not tag.strip():
                raise ValueError(f"expected a placement tag for {resource}")
        return config

    def camera_locks(self):
        return {name: path or str(Path(self.lock_dir) / f"{name}.lock")
                for name, path in self.cameras.items()}


class CameraLock:
    """Hold an exclusive flock for a camera reservation. External camera programs
    can use the same lock. The kernel releases it when its file descriptor closes."""

    def __init__(self, name, path):
        self.name, self.path = name, path
        self.fd = None

    def prepare(self, group=""):
        """Create the lock file so that members of the socket group can lock it too."""
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(self.path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o660)
        try:
            os.fchmod(fd, 0o660)
            if group:
                os.fchown(fd, -1, grp.getgrnam(group).gr_gid)
        except OSError as exc:
            log.warning("can't set group/mode on %s: %s", self.path, exc)
        finally:
            os.close(fd)

    def try_acquire(self):
        if self.fd is not None:
            return True
        try:
            fd = os.open(self.path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o660)
        except OSError as exc:
            log.warning("can't open camera lock %s: %s", self.path, exc)
            return False
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            os.close(fd)
            return False
        self.fd = fd
        return True

    def release(self):
        if self.fd is not None:
            os.close(self.fd)            # closing drops the flock
            self.fd = None

    def held_outside(self):
        """True if someone outside rig-motion holds the lock right now."""
        if self.fd is not None:
            return False
        if not self.try_acquire():
            return True
        self.release()
        return False


@dataclass(eq=False)        # identity semantics: reservations live in sets and lists
class Reservation:
    token: str
    owner: str
    purpose: str
    mode: str                        # 'job' or 'console'
    user: str                        # OS user of the client process
    requested_at: float
    granted: asyncio.Future = field(repr=False)
    resources: frozenset = frozenset({"motion"})
    granted_at: float | None = None
    last_activity: float = 0.0
    busy: bool = False               # a command is in flight (never idle-released then)
    waiting_for: str = ""            # why a queued request isn't granted yet
    claims: bool = True              # a waiting request keeps later ones off its resources,
                                     # unless only a lock held outside rig-motion blocks it

    @property
    def has_motion(self):
        return "motion" in self.resources

    def summary(self):
        return {"owner": self.owner, "purpose": self.purpose, "mode": self.mode,
                "user": self.user, "resources": sorted(self.resources),
                "requested_at": self.requested_at, "granted_at": self.granted_at,
                "last_activity": self.last_activity,
                **({"waiting_for": self.waiting_for} if self.granted_at is None and self.waiting_for else {})}


def _peer_user(writer):
    """OS user name of the process on the other end of a Unix socket."""
    sock = writer.get_extra_info("socket")
    try:
        if hasattr(sock, "getpeereid"):
            uid, _ = sock.getpeereid()
        elif sys.platform == "darwin":
            # Darwin's SOL_LOCAL is 0. The first two fields of struct xucred
            # are the layout version and the peer's effective UID (sys/ucred.h).
            creds = sock.getsockopt(0, socket.LOCAL_PEERCRED, struct.calcsize("=II"))
            version, uid = struct.unpack("=II", creds)
            if version != 0:
                return "unknown"
        else:
            creds = sock.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("iII"))
            _, uid, _ = struct.unpack("iII", creds)
        import pwd
        return pwd.getpwuid(uid).pw_name
    except (OSError, KeyError, AttributeError, struct.error):
        return "unknown"


class RigService:
    def __init__(self, config, link=None, *, simulated=False):
        self.config = config
        self.simulated = simulated
        self.link = link or MarlinLink(config.device, config.baud, on_line=self._from_reader)
        if link is not None:
            link.on_line = self._from_reader
        self.loop = None
        self.holders = []                # granted reservations (disjoint resources)
        self.waiting = []                # queued reservations, oldest first
        self.cameras = {name: CameraLock(name, path) for name, path in config.camera_locks().items()}
        self.last_motion_owner: tuple[str, str] | None = None  # (socket peer account, client label)
        self.events = deque(maxlen=config.recent_events)
        self.subscribers = set()
        self._seq = 0
        self._cmd_lock = None
        self._tasks = []
        self.controller = {"connected": False, "identity": None, "identity_ok": None,
                           "capabilities": {}, "halted": False, "detail": "not connected yet",
                           "reset_count": 0, "last_reset_at": None}
        self.state = self._load_state()

    # -- persistent state ----------------------------------------------------

    def _load_state(self):
        try:
            with open(self.config.state_file) as f:
                state = json.load(f)
        except (OSError, ValueError):
            state = {}
        return {"homed_axes": state.get("homed_axes", []),
                "position": state.get("position"),
                "position_at": state.get("position_at"),
                "position_note": state.get("position_note", "")}

    def _save_state(self):
        path = Path(self.config.state_file)
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.state, indent=1))
            tmp.replace(path)
        except OSError as exc:
            log.warning("can't write state file %s: %s", path, exc)

    def _set_position(self, position, note=""):
        if position:
            self.state["position"] = position
            self.state["position_at"] = time.time()
            self.state["position_note"] = note
            self._save_state()

    def _forget_homing(self, why):
        if self.state["homed_axes"]:
            self._event("homing.lost", reason=why)
        self.state["homed_axes"] = []
        self._save_state()

    # -- events --------------------------------------------------------------

    def _event(self, kind, **data):
        self._seq += 1
        event = {"seq": self._seq, "t": time.time(), "kind": kind, **data}
        self.events.append(event)
        for q in list(self.subscribers):
            try:
                q.put_nowait(event)
            except asyncio.QueueFull:
                pass
        log.info("%s %s", kind, data)
        return event

    def _from_reader(self, kind, line):
        """Called from the serial reader thread."""
        if self.loop is not None:
            self.loop.call_soon_threadsafe(self._on_controller_line, kind, line)

    def _on_controller_line(self, kind, line):
        if kind == "reset":
            self.controller["reset_count"] += 1
            self.controller["last_reset_at"] = time.time()
            self.controller["halted"] = False
            self._forget_homing("controller reset")
            self.state["position_note"] = "unknown since the controller reset"
            self._save_state()
            self._event("controller.reset")
        elif kind == "halted":
            self.controller["halted"] = True
            self.controller["detail"] = "halted (M112/kill): reset needed"
            self._forget_homing("controller halted")
            self._event("controller.halted", line=line)
        elif kind == "disconnected":
            self.controller["connected"] = False
            self.controller["detail"] = "serial connection lost"
            self._event("controller.disconnected")
        else:
            self._event("controller.line", line=line)

    # -- controller ----------------------------------------------------------

    async def _command(self, line, *, user=None):
        """Send one line to the board, one at a time. Returns a marlin.Reply."""
        async with self._cmd_lock:
            try:
                return await asyncio.to_thread(self.link.command, line,
                                               self.config.command_timeout_s,
                                               self.config.wait_timeout_s)
            except LinkTimeout as exc:
                self._event("command.timeout", line=line, user=user)
                raise ServiceError("timeout", str(exc)) from exc
            except ControllerReset as exc:
                raise ServiceError("controller_reset", str(exc)) from exc
            except LinkError as exc:
                raise ServiceError("controller_unavailable", str(exc)) from exc

    async def connect(self):
        """Open the serial port (if it isn't) and check identity and position."""
        if self.link.is_open:
            return
        try:
            reset = await asyncio.to_thread(self.link.open, self.config.boot_wait_s)
        except Exception as exc:
            self.controller.update(connected=False, detail=f"can't open {self.config.device}: {exc}")
            self._event("controller.unavailable", error=str(exc))
            return
        self.controller.update(connected=True, halted=False, detail="connected")
        try:
            m115 = (await self._command("M115")).lines
            identity = gcode.firmware_name(m115)
            self.controller["capabilities"] = gcode.capabilities(m115)
            position = gcode.parse_position((await self._command("M114")).lines)
        except ServiceError as exc:
            self.controller["detail"] = f"connected, but the board doesn't answer: {exc}"
            self._event("controller.unresponsive", error=str(exc))
            return
        expected = self.config.expect_identity
        self.controller["identity"] = identity
        self.controller["identity_ok"] = (not expected) or bool(identity and expected in identity)
        if not self.controller["identity_ok"]:
            self.controller["detail"] = f"unexpected firmware (expected {expected!r}): motion refused"
        if not reset:
            # The board kept running while we were away (HUPCL off). Trust the saved homing
            # only if the board still reports the position we last saw.
            saved = self.state["position"]
            same = bool(saved) and all(abs(position.get(k, 0) - v) < 1e-3 for k, v in saved.items())
            if not same:
                self._forget_homing("position changed while rig-motion wasn't connected")
        self._set_position(position, "at connect")
        self._event("controller.connected", identity=identity, reset=reset,
                    identity_ok=self.controller["identity_ok"])

    def _require_motion_allowed(self):
        if not self.link.is_open:
            raise ServiceError("controller_unavailable", self.controller["detail"])
        if self.controller["halted"] or self.link.halted:
            raise ServiceError("halted", "controller halted after M112/kill: run 'rig-motion reset'")
        if self.controller["identity_ok"] is False:
            raise ServiceError("wrong_firmware", self.controller["detail"])

    # -- reservations --------------------------------------------------------

    @property
    def holder(self):
        """The reservation holding 'motion' (None if motion is free)."""
        return next((r for r in self.holders if r.has_motion), None)

    def _held_by(self, resource):
        return next((r for r in self.holders if resource in r.resources), None)

    def _try_grant(self, res, claimed):
        """Grant res if none of its resources is held or claimed by an earlier waiter and
        all its camera locks can be taken now. Returns True if granted.

        A request blocked only by an external camera lock leaves its other resources
        free. An operator can still jog while a camera preview holds that lock."""
        res.claims = True
        for resource in sorted(res.resources):
            holder = self._held_by(resource)
            if holder is not None:
                res.waiting_for = f"{resource} (held by {holder.owner}: {holder.purpose})"
                return False
            if resource in claimed:
                res.waiting_for = f"{resource} (an earlier request is waiting for it)"
                return False
        taken = []
        for resource in sorted(res.resources - {"motion"}):
            lock = self.cameras[resource]
            if not lock.try_acquire():
                for other in taken:
                    other.release()
                res.waiting_for = f"{resource} (in use outside rig-motion, e.g. a camera preview)"
                res.claims = False
                return False
            taken.append(lock)
        self._grant(res)
        return True

    def _grant(self, res):
        self.holders.append(res)
        res.granted_at = res.last_activity = time.time()
        res.waiting_for = ""
        if not res.granted.done():
            res.granted.set_result(True)
        self._event("reservation.granted", **res.summary())

    def _grant_next(self):
        claimed = set()
        for res in list(self.waiting):
            if res.granted.done():                 # cancelled meanwhile
                self.waiting.remove(res)
                continue
            if self._try_grant(res, claimed):
                self.waiting.remove(res)
            elif res.claims:
                claimed |= res.resources

    async def _retry_waiting(self):
        """Camera locks can be released by programs outside rig-motion at any time."""
        while True:
            await asyncio.sleep(0.5)
            if self.waiting:
                self._grant_next()

    def _check_resources(self, resources):
        resources = frozenset(resources or ["motion"])
        unknown = resources - {"motion"} - set(self.cameras)
        if unknown:
            known = ", ".join(["motion", *sorted(self.cameras)])
            raise ServiceError("bad_request", f"unknown resource(s) {', '.join(sorted(unknown))}; "
                                              f"this rig has: {known}")
        return resources

    async def acquire(self, owner, purpose, mode="job", wait=True, timeout=None, user="unknown",
                      resources=None):
        if mode not in ("job", "console"):
            raise ServiceError("bad_request", "mode must be 'job' or 'console'")
        res = Reservation(token=secrets.token_hex(8), owner=owner or "unknown",
                          purpose=purpose or "", mode=mode, user=user,
                          requested_at=time.time(), granted=self.loop.create_future(),
                          resources=self._check_resources(resources))
        claimed = set().union(*(r.resources for r in self.waiting if r.claims)) if self.waiting else set()
        try:
            if not self._try_grant(res, claimed):
                if not wait:
                    raise ServiceError("busy", f"not available now: {res.waiting_for}")
                self.waiting.append(res)
                self._event("reservation.queued", position=len(self.waiting), **res.summary())
                await asyncio.wait_for(asyncio.shield(res.granted), timeout)
            # A client can also withdraw after the grant while the spindle stops.
            await self._handover(res)
        except asyncio.TimeoutError as exc:
            await self.release(res, "gave up waiting")
            raise ServiceError("timeout", f"still queued after {timeout} s, waiting for "
                                          f"{res.waiting_for}") from exc
        except asyncio.CancelledError:
            await self.release(res, "client disconnected during acquisition")
            raise
        except ServiceError:
            if res in self.holders:
                await self.release(res, "handover failed")
            raise
        return res

    async def _handover(self, res):
        """Before a new owner gets motion: stop a turntable the previous owner left
        spinning (M400 alone doesn't stop the theta spindle)."""
        if not res.has_motion:
            return
        previous = self.last_motion_owner
        current = (res.user, res.owner)
        owner_changed = previous is not None and (previous != current or res.user == "unknown")
        if owner_changed and self.controller.get("capabilities", {}).get("THETA_SPINDLE"):
            try:
                self._require_motion_allowed()
                reply = await self._command("M5", user=res.user)
                if reply.error is not None:
                    raise ServiceError("handover_failed", f"Controller rejected spindle stop: {reply.error}")
            except ServiceError as exc:
                self._event("handover.spindle_stop_failed", error=str(exc), user=res.user)
                raise
            previous_user, previous_owner = previous
            self._event("spindle.stopped_for_handover", previous=previous_owner, next=res.owner,
                        previous_user=previous_user, user=res.user)
            if res not in self.holders:
                raise ServiceError("not_holder", "Reservation ended during spindle handover")
        self.last_motion_owner = current

    def _drop(self, res):
        for resource in res.resources - {"motion"}:
            self.cameras[resource].release()
        if res in self.holders:
            self.holders.remove(res)

    async def release(self, res, reason):
        if res in self.holders:
            if res.has_motion and self.link.is_open and not self.link.halted:
                try:
                    await self._command("M400")
                    position = gcode.parse_position((await self._command("M114")).lines)
                    self._set_position(position, f"after {res.owner} ({res.purpose})")
                except ServiceError as exc:
                    self._event("release.drain_failed", error=str(exc))
            self._drop(res)
            self._event("reservation.released", reason=reason, **res.summary())
            self._grant_next()
        elif res in self.waiting:
            self.waiting.remove(res)
            if not res.granted.done():
                res.granted.cancel()
            self._event("reservation.withdrawn", reason=reason, **res.summary())
            self._grant_next()

    async def _release_idle_consoles(self):
        while True:
            await asyncio.sleep(1.0)
            for res in list(self.holders):
                if res.mode == "console" and not res.busy and \
                        time.time() - res.last_activity > self.config.console_idle_release_s:
                    await self.release(res, f"console idle for {self.config.console_idle_release_s:g} s")

    # -- operations ----------------------------------------------------------

    async def query(self, line, *, user=None):
        if not gcode.is_read_only(line):
            raise ServiceError("needs_reservation",
                               f"{line!r} isn't report-only; reserve the rig to send it")
        if not self.link.is_open:
            raise ServiceError("controller_unavailable", self.controller["detail"])
        reply = await self._command(line, user=user)
        return reply

    async def send(self, res, line):
        if res not in self.holders:
            raise ServiceError("not_holder", "this reservation doesn't hold the rig (released, "
                                             "expired or still queued)")
        if not res.has_motion:
            raise ServiceError("not_holder", "this reservation holds only cameras; reserve "
                                             "'motion' to send G-code")
        word = gcode.command_word(line)
        if word == "M112":
            await self.stop(res.owner, user=res.user)
            return None
        self._require_motion_allowed()
        res.last_activity = time.time()
        res.busy = True
        try:
            reply = await self._command(line, user=res.user)
        finally:
            res.busy = False
            res.last_activity = time.time()
        self._event("command", user=res.user, owner=res.owner, line=reply.line, error=reply.error,
                    lines=reply.lines[:8], seconds=round(reply.seconds, 3))
        if word == "G28" and reply.error is None:
            axes = gcode.homed_axes(line, self.config.home_axes)
            self.state["homed_axes"] = sorted(set(self.state["homed_axes"]) | axes)
            position = gcode.parse_position((await self._command("M114")).lines)
            self._set_position(position, "after homing")
            self._event("homing.done", user=res.user, axes=sorted(axes))
        elif word == "G92":
            self.state["position_note"] = "coordinates changed by G92"
            self._save_state()
        return reply

    async def stop(self, by, *, user=None):
        """M112 now, from anyone. The board then needs a reset."""
        try:
            self.link.emergency_stop()
        except LinkError as exc:
            raise ServiceError("controller_unavailable", str(exc)) from exc
        self.controller["halted"] = True
        self.controller["detail"] = f"halted by M112 from {by}: reset needed"
        self._forget_homing("emergency stop")
        self._event("stop", by=by, actor_user=user)
        holder = self.holder
        if holder is not None:
            self._drop(holder)   # no M400 drain: the board is halted; its cameras are freed too
            self._event("reservation.released", reason="emergency stop", **holder.summary())
            self._grant_next()

    async def reset(self, by, force=False, *, user=None):
        """Restart the board (DTR pulse). Needed after M112. Loses position and homing."""
        if self.holder is not None and not force:
            raise ServiceError("busy", f"the rig is reserved by {self.holder.owner}; use force")
        if not self.link.is_open:
            await self.connect()
            return
        came_back = await asyncio.to_thread(self.link.pulse_reset, self.config.boot_wait_s + 2)
        if not came_back:
            raise ServiceError("controller_unavailable", "the board didn't restart after the reset pulse")
        self.controller.update(halted=False, detail="connected")
        self._event("controller.reset_requested", by=by, actor_user=user)
        position = gcode.parse_position((await self._command("M114")).lines)
        self._set_position(position, "after reset")

    def status(self):
        cameras = {}
        for name, lock in self.cameras.items():
            holder = self._held_by(name)
            cameras[name] = {"lock_file": lock.path,
                             "held_by": holder.summary() if holder else None,
                             "in_use_outside": False if holder else lock.held_outside()}
        return {"controller": dict(self.controller), "simulated": self.simulated,
                "homed_axes": self.state["homed_axes"],
                "soft_limits_active": bool(self.state["homed_axes"]),
                "position": self.state["position"],
                "position_at": self.state["position_at"],
                "position_note": self.state["position_note"],
                "holder": self.holder.summary() if self.holder else None,
                "holders": [r.summary() for r in self.holders],
                "waiting": [r.summary() for r in self.waiting],
                "resources": ["motion", *sorted(self.cameras)],
                "resource_tags": dict(self.config.resource_tags),
                "cameras": cameras,
                "recent": list(self.events)[-30:]}

    # -- socket server -------------------------------------------------------

    async def start(self):
        self.loop = asyncio.get_running_loop()
        self._cmd_lock = asyncio.Lock()
        path = self.config.socket_path
        if os.path.exists(path) and await _socket_answers(path):
            raise RuntimeError(f"another rig-motion is already serving {path}")
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        server = await asyncio.start_unix_server(self._client, path=path)
        os.chmod(path, self.config.socket_mode)
        if self.config.socket_group:
            os.chown(path, -1, grp.getgrnam(self.config.socket_group).gr_gid)
        for lock in self.cameras.values():
            lock.prepare(self.config.socket_group)
        await self.connect()
        self._tasks.append(asyncio.create_task(self._release_idle_consoles()))
        self._tasks.append(asyncio.create_task(self._retry_waiting()))
        self._event("service.started", socket=path)
        return server

    async def close(self):
        for task in self._tasks:
            task.cancel()
        for lock in self.cameras.values():
            lock.release()
        await asyncio.to_thread(self.link.close)

    async def _client(self, reader, writer):
        user = _peer_user(writer)
        owned = set()
        try:
            while True:
                raw = await reader.readline()
                if not raw:
                    break
                request = {}
                try:
                    request = json.loads(raw)
                    if not isinstance(request, dict):
                        raise ValueError("a request must be a JSON object")
                    response = await self._dispatch(request, owned, user, reader, writer)
                except ServiceError as exc:
                    response = {"ok": False, "code": exc.code, "error": str(exc)}
                except (ValueError, KeyError, TypeError) as exc:
                    response = {"ok": False, "code": "bad_request", "error": str(exc)}
                except ConnectionError:
                    break
                if response is None:      # a subscription ended
                    break
                response["id"] = request.get("id")
                writer.write((json.dumps(response) + "\n").encode())
                await writer.drain()
        except (ConnectionError, asyncio.IncompleteReadError):
            pass
        finally:
            for res in list(owned):
                await self.release(res, "client disconnected")
            writer.close()

    async def _dispatch(self, req, owned, user, reader, writer):
        op = req["op"]
        if op == "status":
            return {"ok": True, "status": self.status()}
        if op == "query":
            return {"ok": True, "reply": (await self.query(req["line"], user=user)).as_dict()}
        if op == "acquire":
            res = await _unless_disconnected(
                self.acquire(req.get("owner"), req.get("purpose"), req.get("mode", "job"),
                             req.get("wait", True), req.get("timeout"), user,
                             req.get("resources")), reader)
            owned.add(res)
            return {"ok": True, "token": res.token, "holder": res.summary()}
        if op == "send":
            res = self._owned(owned, req["token"])
            reply = await self.send(res, req["line"])
            return {"ok": True, "reply": reply.as_dict() if reply else None}
        if op == "release":
            if req.get("force"):
                resource = req.get("resource", "motion")
                self._check_resources([resource])
                victim = self._held_by(resource)
                if victim is None:
                    return {"ok": True, "released": None}
                self._event("reservation.force_release", by=req.get("by", user),
                            actor_user=user, **victim.summary())
                await self.release(victim, f"force-released by {req.get('by', user)}")
                return {"ok": True, "released": victim.summary()}
            res = self._owned(owned, req["token"])
            owned.discard(res)
            await self.release(res, "released by client")
            return {"ok": True}
        if op == "stop":
            await self.stop(req.get("by", user), user=user)
            return {"ok": True}
        if op == "reset":
            await self.reset(req.get("by", user), bool(req.get("force")), user=user)
            return {"ok": True, "status": self.status()}
        if op == "connect":
            await self.connect()
            return {"ok": True, "status": self.status()}
        if op == "subscribe":
            return await self._subscribe(reader, writer, req.get("id"))
        raise ServiceError("bad_request", f"unknown op {op!r}")

    def _owned(self, owned, token):
        for res in owned:
            if res.token == token:
                return res
        raise ServiceError("not_holder", "unknown reservation token for this connection")

    async def _subscribe(self, reader, writer, request_id):
        q = asyncio.Queue(maxsize=1000)
        self.subscribers.add(q)
        try:
            writer.write((json.dumps({"ok": True, "id": request_id}) + "\n").encode())
            await writer.drain()
            while True:
                event = await _unless_disconnected(q.get(), reader)
                writer.write((json.dumps({"event": event}) + "\n").encode())
                await writer.drain()
        except ConnectionError:
            return None
        finally:
            self.subscribers.discard(q)


async def _unless_disconnected(coro, reader):
    """Await coro, but give up (ConnectionError) if the client hangs up meanwhile."""
    task = asyncio.ensure_future(coro)
    hangup = asyncio.ensure_future(reader.read(1))
    try:
        done, _ = await asyncio.wait({task, hangup}, return_when=asyncio.FIRST_COMPLETED)
    except asyncio.CancelledError:
        task.cancel()
        hangup.cancel()
        raise
    if task in done:
        # the watcher's read must be fully gone before anyone reads this stream again
        hangup.cancel()
        try:
            await hangup
        except asyncio.CancelledError:
            pass
        return task.result()
    task.cancel()
    try:
        await task
    except (asyncio.CancelledError, ServiceError):
        pass
    raise ConnectionError("client disconnected")


async def _socket_answers(path):
    try:
        reader, writer = await asyncio.wait_for(asyncio.open_unix_connection(path), 1.0)
    except (OSError, asyncio.TimeoutError):
        return False
    writer.close()
    return True
