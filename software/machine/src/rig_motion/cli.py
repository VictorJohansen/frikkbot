"""
cli.py
======

rig-motion's command line:

    rig-motion serve --config /etc/rig-motion/rig-motion.toml     # the service itself
    rig-motion serve --simulate --socket-path /tmp/rig.sock --state /tmp/rig.json   # simulated board

    rig-motion status                  # who holds the rig, the queue, position, homing
    rig-motion query M114              # report-only commands, any time
    rig-motion send "G91" "G1 A30 F600"     # reserve, send, M400, release
    rig-motion console                 # interactive G-code with a reservation
    rig-motion watch                   # follow events live
    rig-motion stop                    # emergency stop (M112) for everyone
    rig-motion reset                   # restart the board after a stop
    rig-motion release --force         # take the rig from a hung client

The socket defaults to $RIG_MOTION_SOCKET or /run/rig-motion/rig.sock.
"""
import argparse
import asyncio
import json
import logging
import sys
import time
from datetime import datetime
from pathlib import Path

from . import gcode
from .client import CommandRejected, RigClient, RigError, default_socket


def _ago(t):
    if not t:
        return "-"
    seconds = time.time() - t
    if seconds < 90:
        return f"{seconds:.0f} s ago"
    if seconds < 5400:
        return f"{seconds / 60:.0f} min ago"
    return datetime.fromtimestamp(t).strftime("%Y-%m-%d %H:%M")


def print_status(status):
    c = status["controller"]
    state = "HALTED" if c["halted"] else ("connected" if c["connected"] else "not connected")
    print(f"controller: {state} - {c['detail']}")
    if c.get("identity"):
        print(f"firmware:   {c['identity'][:110]}")
    homed = ", ".join(status["homed_axes"]) or "nothing"
    print(f"homed:      {homed}  (soft limits {'active' if status['soft_limits_active'] else 'NOT active'})")
    pos = status.get("position") or {}
    if pos:
        coords = "  ".join(f"{k}:{v:.2f}" for k, v in pos.items())
        print(f"position:   {coords}  ({status['position_note']}, {_ago(status['position_at'])})")
    h = status["holder"]
    if h:
        print(f"holder:     {h['owner']} [{h['user']}] - {h['purpose'] or 'no purpose given'} "
              f"({h['mode']}, since {_ago(h['granted_at'])}, last command {_ago(h['last_activity'])})")
    else:
        print("holder:     nobody - the rig is free")
    for i, w in enumerate(status["waiting"], 1):
        print(f"waiting {i}:  {w['owner']} [{w['user']}] - {w['purpose']} (since {_ago(w['requested_at'])})")


def print_event(event):
    t = datetime.fromtimestamp(event["t"]).strftime("%H:%M:%S")
    data = {k: v for k, v in event.items() if k not in ("seq", "t", "kind")}
    if event["kind"] == "command":
        tail = f"  -> {data['error']}" if data.get("error") else ""
        print(f"{t} {data['owner']}: {data['line']}{tail}")
    else:
        print(f"{t} {event['kind']} {json.dumps(data)}")


def cmd_serve(args):
    from .server import Config, RigService

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    config = Config.load(args.config) if args.config else Config()
    for name in ("device", "socket_path", "state_file", "expect_identity"):
        value = getattr(args, name)
        if value is not None:
            setattr(config, name, value)

    async def main():
        link = fake = None
        if args.fake:
            from .marlin_simulator import FakeMarlin
            fake = FakeMarlin(homing=args.fake_homing, time_scale=args.fake_time_scale).start(banner=False)
            config.device = fake.path
            link = fake.make_link(config.baud)
        service = RigService(config, link)
        server = await service.start()
        print(f"rig-motion serving {config.socket_path} for {config.device}", flush=True)
        try:
            async with server:
                await server.serve_forever()
        finally:
            await service.close()
            if fake:
                fake.close()

    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass


def cmd_status(args, rig):
    status = rig.status()
    if args.json:
        print(json.dumps(status, indent=1))
    else:
        print_status(status)


def cmd_query(args, rig):
    for line in args.lines:
        for reply in rig.query(line):
            print(reply)


def _say_if_queued(rig):
    holder = rig.status()["holder"]
    if holder:
        print(f"waiting for {holder['owner']} ({holder['purpose']}) to finish...", flush=True)


def cmd_send(args, rig):
    if args.wait:
        _say_if_queued(rig)
    with rig.reserve(args.purpose, wait=args.wait, timeout=args.timeout) as job:
        for line in args.lines:
            print(f">> {line}")
            for reply in job.send(line):
                print(reply)
        if not args.no_wait:
            job.wait()


def cmd_run(args, rig):
    path = args.file
    if path is None:
        from .file_picker import choose_file
        path = choose_file(rig.socket_path)
        if path is None:
            return
    try:
        source = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        raise SystemExit(f"Cannot read {path}: {exc}") from exc

    commands = []
    for number, raw in enumerate(source.splitlines(), 1):
        line = gcode.strip_comment(raw)
        if not line:
            continue
        if not line.isascii() or not gcode.command_word(line):
            raise SystemExit(f"{path}:{number}: expected an ASCII G-code command")
        commands.append((number, line))
    if not commands:
        raise SystemExit(f"{path}: file contains no commands")

    with rig.reserve(f"run {path.name}") as job:
        for number, line in commands:
            try:
                for reply in job.send(line):
                    print(reply)
            except RigError as exc:
                raise SystemExit(f"{path}:{number}: {exc}") from exc
        job.wait()
    print(f"Completed {path}: {len(commands)} commands")


def cmd_console(args, rig):
    _say_if_queued(rig)
    with rig.reserve(args.purpose, mode="console") as job:
        print("You hold the rig. Type G-code, 'stop' for M112, Ctrl-D to release. "
              "Idle consoles are released automatically.")
        while True:
            try:
                line = input("gcode> ").strip()
            except EOFError:
                print()
                break
            if not line:
                continue
            if line.lower() == "stop":
                rig.stop()
                print("M112 sent: reset the board with 'rig-motion reset'")
                break
            try:
                for reply in job.send(line):
                    print(reply)
                print("ok")
            except CommandRejected as exc:
                print(exc)
            except RigError as exc:
                print(f"{exc.code}: {exc}")
                if exc.code == "not_holder":
                    break


def cmd_watch(args, rig):
    for event in list(rig.status()["recent"])[-args.history:]:
        print_event(event)
    for event in rig.events():
        print_event(event)


def cmd_stop(args, rig):
    rig.stop()
    print("M112 sent. The board is halted until 'rig-motion reset'.")


def cmd_reset(args, rig):
    print_status(rig.reset(force=args.force))


def cmd_release(args, rig):
    if not args.force:
        sys.exit("only --force is supported here: it takes the rig from its current holder")
    released = rig.force_release()
    print(f"released {released['owner']} ({released['purpose']})" if released else "nobody held the rig")


def cmd_connect(args, rig):
    print_status(rig.connect())


def main(argv=None):
    prog = "frikkbot" if Path(sys.argv[0]).name == "frikkbot" else "rig-motion"
    p = argparse.ArgumentParser(prog=prog, description="Shared access to the rig's Marlin board")
    p.add_argument("--socket", default=None, help=f"service socket (default {default_socket()})")
    p.add_argument("--owner", default=None, help="name shown in the queue (default: program and user)")
    sub = p.add_subparsers(dest="command", required=True)

    s = sub.add_parser("serve", help="run the service (owns the serial port)")
    s.add_argument("--config", help="TOML config file")
    s.add_argument("--device", help="serial device (overrides the config)")
    s.add_argument("--socket-path", dest="socket_path", help="socket to listen on (overrides the config)")
    s.add_argument("--state", dest="state_file", help="state file (overrides the config)")
    s.add_argument("--expect-identity", dest="expect_identity", help="required M115 FIRMWARE_NAME substring")
    s.add_argument("--simulate", "--fake", dest="fake", action="store_true", help="simulate the board instead of opening a device")
    s.add_argument("--fake-homing", action="store_true", help="enable G28 homing on the simulated board")
    s.add_argument("--fake-time-scale", type=float, default=0.05, help="simulated motion speed-up (default 0.05)")

    s = sub.add_parser("status", help="who holds the rig, queue, position")
    s.add_argument("--json", action="store_true")

    s = sub.add_parser("query", help="send report-only commands (M114, M119, ...)")
    s.add_argument("lines", nargs="+")

    s = sub.add_parser("send", help="reserve the rig, send lines, M400, release")
    s.add_argument("lines", nargs="+")
    s.add_argument("--purpose", default="rig-motion send")
    s.add_argument("--no-wait", action="store_true", help="don't send M400 before releasing")
    s.add_argument("--busy-fails", dest="wait", action="store_false", help="fail instead of queueing")
    s.add_argument("--timeout", type=float, help="give up after waiting this long in the queue")

    s = sub.add_parser("run", help="run a G-code file under one motion reservation")
    s.add_argument("file", type=Path, nargs="?", help="path to a local G-code file (default: pick in current directory)")

    s = sub.add_parser("check-settings", help="compare reported axis scales with a machine record")
    s.add_argument("--machine-record", type=Path, help="rig-frame/1 JSON (default: this checkout’s machine/frame-measurements.json)")

    s = sub.add_parser("console", help="interactive G-code with a reservation")
    s.add_argument("--purpose", default="console")

    s = sub.add_parser("watch", help="follow service events")
    s.add_argument("--history", type=int, default=10)

    sub.add_parser("stop", help="emergency stop (M112) for everyone")
    s = sub.add_parser("reset", help="restart the board (after a stop)")
    s.add_argument("--force", action="store_true", help="even if someone holds the rig")
    s = sub.add_parser("release", help="force-release the current holder")
    s.add_argument("--force", action="store_true")
    sub.add_parser("connect", help="(re)open the serial port after it was lost")

    args = p.parse_args(argv)
    if args.socket is not None and not args.socket.strip():
        p.error("--socket needs a nonempty local socket path")
    if args.command == "serve":
        if not args.socket_path and args.socket:
            args.socket_path = args.socket
        return cmd_serve(args)
    rig = RigClient(args.socket, owner=args.owner)
    if args.command == "check-settings":
        from .check_settings import cmd_check_settings
        handler = cmd_check_settings
    else:
        handler = globals()[f"cmd_{args.command}"]
    try:
        handler(args, rig)
    except CommandRejected as exc:
        sys.exit(str(exc))
    except RigError as exc:
        sys.exit(f"{exc.code}: {exc}")
    except KeyboardInterrupt:
        if args.command == "run":
            raise SystemExit(130)


if __name__ == "__main__":
    main()
