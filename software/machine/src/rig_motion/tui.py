"""Keyboard interface to one rig-motion service. All reads use its status snapshot."""
import curses
import os
import socket
import sys
import textwrap
import time
import unicodedata
from bisect import bisect_left
from datetime import datetime
from pathlib import Path

from .client import RigClient, RigError
from .file_picker import EXTENSIONS
from .tui_console import ConsoleSession
from .tui_run import FileRun, load_program
from .tui_tags import catalog_url, open_catalog_tag

VIEWS = ("Status", "Run file", "G-code", "Activity")
ENTER = (curses.KEY_ENTER, 10, 13)
ACTIVE = {"queued", "running", "finishing"}


def clean(value):
    return "".join(char if char.isprintable() else " " for char in str(value))


def status_lines(status, width, selected=None):
    holders = status.get("holders", [])
    if not holders and status.get("holder"):
        holders = [status["holder"]]
    held = {key: holder for holder in holders for key in holder.get("resources", ["motion"])}
    tags = status.get("resource_tags", {})
    cameras = status.get("cameras", {})
    lines = [("Resources", curses.A_BOLD)]
    header = "Reference tag" if status.get("simulated") else "Placement tag"
    wide = width >= 72
    if wide:
        lines.append((f"{'Resource':13} {'State':13} {header:16} Account / client", curses.A_DIM))
    for key in status.get("resources", ["motion", *cameras]):
        holder = held.get(key)
        external = cameras.get(key, {}).get("in_use_outside", False)
        state = "Reserved" if holder else "External use" if external else "Free"
        identity = "Unknown" if external else "—"
        if holder:
            identity = f"{holder.get('user') or 'unknown'} / {holder.get('owner') or 'unknown'}"
        tag = tags.get(key) or "—"
        marker = "› " if key == selected else "  "
        style = curses.A_REVERSE if key == selected else 0
        if wide:
            lines.append((f"{marker}{key:11} {state:13} {tag:16} {identity}", style))
        else:
            lines.append((f"{marker}{key}  ·  {state}", style | curses.A_BOLD))
            lines.append((f"  {header}: {tag}", 0))
            if holder or external:
                lines.append((f"  Account / client: {identity}", 0))
        if holder and holder.get("purpose"):
            lines.append((f"  Purpose: {holder['purpose']}", curses.A_DIM))
    waiting = status.get("waiting", [])
    lines.extend([("", 0), ("Waiting", curses.A_BOLD)])
    if not waiting:
        lines.append(("Queue empty", curses.A_DIM))
    for i, request in enumerate(waiting, 1):
        requested = " + ".join(request.get("resources", ["motion"]))
        lines.append((f"{i}. {requested}  ·  {request.get('user', 'unknown')} / "
                      f"{request.get('owner', 'unknown')}  ·  {request.get('purpose', '')}", 0))
        if request.get("waiting_for"):
            lines.append((f"   Waiting for {request['waiting_for']}", curses.A_DIM))
    c = status["controller"]
    controller = "Halted" if c.get("halted") else "Connected" if c.get("connected") else "Disconnected"
    lines.extend([("", 0), ("Controller", curses.A_BOLD)])
    homed = ", ".join(status.get("homed_axes", [])) or "none"
    limits = "on" if status.get("soft_limits_active") else "off"
    lines.append((f"{controller}  ·  Homed: {homed}  ·  Soft limits: {limits}", 0))
    position = status.get("position") or {}
    coordinates = [f"{letter} {position[letter]:g} {unit}" for letter, unit in
                   (("X", "mm"), ("Z", "mm"), ("A", "°")) if letter in position]
    if coordinates:
        lines.append(("Last position: " + "   ".join(coordinates), 0))
    return lines


def activity_cell(value, width):
    """Fit a cell to terminal columns, keeping a wide character on one row."""
    chars = []
    used = 0
    for char in clean(value):
        size = 2 if unicodedata.east_asian_width(char) in {"W", "F"} else 1
        if unicodedata.combining(char):
            size = 0
        if used + size > width:
            while chars and used >= width:
                used -= chars.pop()[1]
            if width > used:
                chars.append(("…", 1))
                used += 1
            break
        chars.append((char, size))
        used += size
    return "".join(char for char, size in chars) + " " * (width - used)


def activity_lines(status, width):
    if width >= 72:
        time_format, time_width, time_heading = "%Y-%m-%d %H:%M:%S", 19, "Timestamp"
    else:
        time_format, time_width, time_heading = "%H:%M:%S", 8, "Time"
    user_width = max(4, min(18, width // 4))
    event_width = max(0, width - time_width - user_width - 4)
    lines = [(f"{time_heading:{time_width}}  {'User':{user_width}}  Event", curses.A_BOLD)]
    for event in reversed(status.get("recent", [])):
        kind = event["kind"]
        when = datetime.fromtimestamp(event["t"]).strftime(time_format)
        if kind in {"stop", "controller.reset_requested", "reservation.force_release"}:
            user = event.get("actor_user")
        else:
            user = event.get("user")
            if not user and kind.startswith(("controller.", "service.")):
                user = "System"

        name = kind.replace(".", " ").replace("_", " ").capitalize()
        if kind.startswith("reservation."):
            details = [", ".join(event.get("resources", ["motion"])), event.get("purpose")]
        elif kind == "homing.done":
            details = [", ".join(event.get("axes", []))]
        else:
            details = [event.get("line") or event.get("detail") or event.get("identity")]
        if kind == "command" and event.get("error"):
            name = "Command failed"
        details.append(event.get("error") or event.get("reason"))
        description = " · ".join(filter(None, [name, *details]))
        lines.append((f"{when}  {activity_cell(user or '—', user_width)}  "
                      f"{activity_cell(description, event_width).rstrip()}", 0))
    if len(lines) == 1:
        lines.append(("No events yet", curses.A_DIM))
    return lines


def wrapped(lines, width):
    result = []
    for line, style in lines:
        result.extend((part, style) for part in textwrap.wrap(clean(line), max(1, width),
                      replace_whitespace=False, break_on_hyphens=False) or [""])
    return result


class Terminal:
    def __init__(self, screen, rig, directory):
        self.screen = screen
        self.rig = rig
        self.hostname = socket.gethostname()
        self.reader = RigClient(rig.socket_path, timeout=0.75)
        self.directory = directory
        self.view = 0
        self.offset = [0] * len(VIEWS)
        self.resource_index = 0
        self.follow_resource = False
        self.console = ConsoleSession(rig)
        self.command = ""
        self.history = []
        self.history_pos = 0
        self.draft = ""
        self.code_column = 0
        self.longest_command = 0
        self.status = None
        self.error = ""
        self.notice = ""
        self.entries = []
        self.selected = 0
        self.review = None
        self.job = None
        self.refresh_at = 0
        self.reload_files()

    def reload_files(self, directory=None):
        directory = self.directory if directory is None else directory
        previous = self.entries[self.selected] if self.entries else None
        folders = []
        programs = []
        try:
            for path in sorted(directory.iterdir(), key=lambda p: p.name.casefold()):
                if path.is_dir():
                    folders.append((path, True))
                elif path.suffix.lower() in EXTENSIONS and path.is_file():
                    programs.append((path, False))
        except OSError as exc:
            self.notice = str(exc)
            if directory != self.directory:
                return
            folders, programs = [], []
        parent = [(directory.parent, True)] if directory.parent != directory else []
        if directory != self.directory:
            previous = (self.directory, True) if directory == self.directory.parent else None
        self.directory = directory
        self.entries = parent + folders + programs
        if previous in self.entries:
            self.selected = self.entries.index(previous)
        else:
            self.selected = len(parent) if folders or programs else 0

    def poll(self):
        started = time.monotonic()
        if started < self.refresh_at:
            return
        try:
            self.status = self.reader.status()
            self.console.observe(self.status, started)
            self.error = ""
        except (RigError, OSError, ValueError) as exc:
            self.status = None
            self.error = str(exc)
        self.refresh_at = time.monotonic() + 0.6

    def write(self, y, x, text, style=0):
        h, w = self.screen.getmaxyx()
        if 0 <= y < h and 0 <= x < w-1:
            try:
                self.screen.addnstr(y, x, clean(text), w-x-1, style)
            except curses.error:
                pass  # A resize can happen between getmaxyx() and addnstr().

    def file_lines(self, room):
        if self.review is None:
            lines = [("Choose a G-code file", curses.A_BOLD), (str(self.directory), curses.A_DIM), ("", 0)]
            if not self.entries or self.entries == [(self.directory.parent, True)]:
                lines.append(("No subfolders or G-code files here.", curses.A_DIM))
            count = max(1, room - len(lines))
            start = max(0, self.selected - count + 1)
            for i, (path, folder) in enumerate(self.entries[start:start+count], start):
                marker = "> " if i == self.selected else "  "
                name = "../" if path == self.directory.parent else path.name + ("/" if folder else "")
                lines.append((marker + name, curses.A_REVERSE if i == self.selected else 0))
            return lines, "↑↓ Select   Enter Open / preview   Backspace Parent   r Refresh"
        path, commands = self.review
        state = self.job.snapshot() if self.job else None
        lines = [(path.name, curses.A_BOLD), (f"{len(commands)} commands  ·  Resource: motion", 0)]
        if state is None:
            holder = (self.status or {}).get("holder")
            if holder:
                lines.append((f"Motion held by {holder.get('user', 'unknown')} / {holder.get('owner', 'unknown')}. "
                              "This run will wait in the queue.", 0))
            hint = "Enter Confirm run   Esc Back   ↑↓ Scroll"
        else:
            lines.append((f"{state.phase.capitalize()}  ·  {state.message}", curses.A_BOLD))
            if state.phase == "queued":
                hint = "Esc Leave queue"
            elif state.phase in ACTIVE:
                hint = "1 Status   4 Activity"
            else:
                hint = "Enter Choose file   ↑↓ Scroll"
        lines.append(("", 0))
        count = max(1, room - len(lines))
        start = min(self.offset[1], max(0, len(commands)-count))
        if state and state.phase == "running" and state.line_number:
            index = bisect_left(commands, (state.line_number, ""))
            start = max(0, min(index, len(commands)-count))
        self.offset[1] = max(0, start)
        command_width = max(1, self.screen.getmaxyx()[1] - 9)
        self.code_column = min(self.code_column, max(0, self.longest_command - command_width))
        if self.longest_command > command_width:
            hint += "   [ ] Pan"
        for number, command in commands[self.offset[1]:self.offset[1]+count]:
            active = state and state.phase == "running" and number == state.line_number
            lines.append((f"{number:5}  {command[self.code_column:]}", curses.A_REVERSE if active else 0))
        return lines, hint

    def resources(self):
        if not self.status:
            return []
        return self.status.get("resources", ["motion", *self.status.get("cameras", {})])

    def selected_resource(self):
        resources = self.resources()
        if not resources:
            return None
        self.resource_index = min(self.resource_index, len(resources) - 1)
        return resources[self.resource_index]

    def console_lines(self, width, room):
        state = self.console.snapshot()
        lines = [("G-code terminal", curses.A_BOLD), (state.message, 0)]
        transcript = wrapped([(line, 0) for line in state.lines], width)
        count = max(0, room - len(lines) - 2)
        self.offset[2] = min(self.offset[2], max(0, len(transcript) - count))
        end = len(transcript) - self.offset[2]
        lines.extend(transcript[max(0, end - count):end])
        editing = state.phase in {"held", "sending"}
        if editing:
            lines.append(("", 0))
            lines.append(("> " + self.command[-max(1, width - 3):] + "▏", curses.A_BOLD))
            hint = "Enter Send   ↑↓ History   Esc Release"
        elif state.phase == "idle":
            hint = "Enter Reserve motion"
        elif state.phase == "queued":
            hint = "Esc Leave queue"
        else:
            hint = "Waiting for release"
        return lines, hint, editing

    def console_key(self, key):
        # Printable keys belong to the prompt, including digits and the letter q.
        phase = self.console.snapshot().phase
        if key in (27, 4) and phase != "idle":
            self.console.release()
            return True
        if phase == "idle" and key in ENTER:
            controller = (self.status or {}).get("controller", {})
            if self.job and self.job.snapshot().phase in ACTIVE:
                self.notice = "Finish or withdraw this TUI’s file run before reserving motion here."
            elif controller.get("connected") and not controller.get("halted"):
                self.console.acquire()
            else:
                self.notice = "Check the controller connection on Status before reserving motion."
            return True
        if phase not in {"held", "sending"}:
            return False
        if key in ENTER:
            if self.command.strip():
                try:
                    if self.console.send(self.command):
                        if not self.history or self.history[-1] != self.command:
                            self.history.append(self.command)
                            del self.history[:-100]
                        self.history_pos = len(self.history)
                        self.command = self.draft = ""
                        self.offset[2] = 0
                    else:
                        self.notice = "Waiting for the previous reply. Press Enter to send when ready."
                except ValueError as exc:
                    self.notice = str(exc)
        elif key in (curses.KEY_UP, curses.KEY_DOWN):
            if self.history_pos == len(self.history):
                self.draft = self.command
            delta = -1 if key == curses.KEY_UP else 1
            self.history_pos = max(0, min(len(self.history), self.history_pos + delta))
            self.command = self.history[self.history_pos] if self.history_pos < len(self.history) else self.draft
        elif key in (8, 127, curses.KEY_BACKSPACE):
            self.command = self.command[:-1]
        elif key == 21:  # Ctrl-U
            self.command = ""
        elif 32 <= key <= 126:
            self.command += chr(key)
        else:
            return False
        return True

    def draw(self):
        h, w = self.screen.getmaxyx()
        self.screen.erase()
        s = self.status
        if s is None:
            label = "Service unavailable"
        elif s.get("simulated") is True:
            label = "Local simulator"
            if os.environ.get("SSH_CONNECTION") or os.environ.get("SSH_TTY"):
                label = f"Simulator · {self.hostname}"
        elif s.get("simulated") is False:
            label = f"Physical machine · {self.hostname}"
        else:
            label = f"Machine service · {self.hostname}"
        self.write(0, 1, f"frikkbot   /   {label}", curses.A_BOLD)
        x = 1
        for i, name in enumerate(VIEWS):
            title = f" {i+1} {name} "
            self.write(1, x, title, curses.A_REVERSE if i == self.view else 0)
            x += len(title) + 1
        messages = wrapped([(self.notice or self.error or self.rig.socket_path, curses.A_DIM)], w-3)
        messages = messages[:max(1, h//3)]
        room = max(0, h-5-len(messages))
        editing = False
        hint = "↑↓ Scroll"
        if self.view == 1:
            lines, hint = self.file_lines(room)
        elif self.view == 2:
            lines, hint, editing = self.console_lines(max(1, w-3), room)
        else:
            headings = []
            if s is None:
                lines = wrapped([("Waiting for the service", curses.A_BOLD), (self.error, 0)], w-3)
            elif self.view == 0:
                resource = self.selected_resource()
                lines = wrapped(status_lines(s, w-3, resource), w-3)
                hint = "↑↓ Resource   PgUp/PgDn Scroll"
                if catalog_url(s.get("resource_tags", {}).get(resource)):
                    hint += "   Enter Open tag"
            else:
                header, *lines = activity_lines(s, w-3)
                headings = [header] if room else []
            if self.view == 0 and self.follow_resource:
                line = next((n for n, (_, style) in enumerate(lines) if style & curses.A_REVERSE), 0)
                self.offset[0] = max(line - room + 1, min(self.offset[0], line), 0)
                self.follow_resource = False
            body_room = room - len(headings)
            offset = min(self.offset[self.view], max(0, len(lines) - body_room))
            self.offset[self.view] = offset
            lines = headings + lines[offset:offset+body_room]
        for y, (line, style) in enumerate(lines[:room], start=3):
            self.write(y, 1, line, style)
        for y, (message, style) in enumerate(messages, start=h-2-len(messages)):
            self.write(y, 1, message, style)
        self.write(h-2, 1, hint)
        keys = "←→ Tabs   PgUp/PgDn Replies" if editing else "←→ or 1–4 Tabs   q Quit"
        self.write(h-1, 1, keys, curses.A_DIM)
        self.screen.refresh()

    def scroll(self, amount):
        if self.view == 1 and self.review is None:
            self.selected = max(0, min(len(self.entries) - 1, self.selected + amount))
        elif self.view == 2:
            self.offset[2] = max(0, self.offset[2] - amount)
        else:
            self.offset[self.view] = max(0,self.offset[self.view]+amount)

    def file_key(self, key):
        if self.review is None:
            if key in (ord("r"), ord("R")):
                self.reload_files()
            elif key in (curses.KEY_BACKSPACE, 8, 127):
                self.reload_files(self.directory.parent)
            elif key in ENTER and self.entries:
                path, folder = self.entries[self.selected]
                if folder:
                    self.reload_files(path)
                    return
                try:
                    commands = load_program(path)
                    self.review = (path, commands)
                    self.longest_command = max(len(line) for _, line in commands)
                    self.code_column = 0
                    self.offset[1] = 0
                except ValueError as exc:
                    self.notice = str(exc)
            return
        if self.job is None:
            if key == 27:
                self.review = None
            elif key in ENTER:
                controller = (self.status or {}).get("controller", {})
                if self.console.snapshot().phase != "idle":
                    self.notice = "Release motion with Esc on the G-code tab before running a file."
                    return
                if not controller.get("connected") or controller.get("halted"):
                    self.notice = "Cannot start. Check the controller on the Status screen."
                    return
                self.job = FileRun(self.rig, *self.review)
                self.job.start()
                self.refresh_at = 0
            return
        phase = self.job.snapshot().phase
        if phase == "queued" and key == 27:
            self.job.cancel_wait()
        elif phase not in ACTIVE and key in (*ENTER, 27):
            self.job.join()
            self.job = self.review = None
            self.reload_files()

    def handle_key(self, key):
        """Return False when the terminal should close."""
        self.notice = ""
        if key in (curses.KEY_LEFT, curses.KEY_RIGHT):
            step = 1 if key == curses.KEY_RIGHT else -1
            self.view = (self.view + step) % len(VIEWS)
        elif self.view == 2 and self.console_key(key):
            pass
        elif ord("1") <= key <= ord("4"):
            self.view = key - ord("1")
        elif key in (ord("q"), ord("Q")):
            if self.job and self.job.snapshot().phase in {"running", "finishing"}:
                self.notice = "File running. You can quit when motion has finished."
            else:
                return False
        elif self.view == 0 and key in (curses.KEY_UP, curses.KEY_DOWN):
            step = 1 if key == curses.KEY_DOWN else -1
            self.resource_index = max(0, min(len(self.resources()) - 1, self.resource_index + step))
            self.follow_resource = True
        elif self.view == 0 and key in ENTER and self.status:
            tags = self.status.get("resource_tags", {})
            self.notice = open_catalog_tag(tags.get(self.selected_resource()))
        elif self.view == 1 and self.review and key in (ord("["), ord("]")):
            step = max(1, self.screen.getmaxyx()[1] // 2)
            self.code_column = max(0, self.code_column + (step if key == ord("]") else -step))
        elif key in (curses.KEY_UP, curses.KEY_DOWN, curses.KEY_PPAGE, curses.KEY_NPAGE):
            page = max(1, self.screen.getmaxyx()[0] - 8)
            self.scroll({curses.KEY_UP: -1, curses.KEY_DOWN: 1,
                         curses.KEY_PPAGE: -page, curses.KEY_NPAGE: page}[key])
        elif self.view == 1:
            self.file_key(key)
        return True

    def loop(self):
        self.screen.keypad(True)
        self.screen.timeout(160)
        try:
            curses.curs_set(0)
        except curses.error:
            pass
        try:
            while True:
                self.poll()
                self.draw()
                key = self.screen.getch()
                if key != -1 and not self.handle_key(key):
                    break
        finally:
            self.console.close()
            if self.job:
                self.job.cancel_wait()
                self.job.join()


def run_tui(rig, directory):
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        raise SystemExit("The terminal interface needs an interactive terminal.")
    directory = Path(directory).resolve()
    if not directory.is_dir():
        raise SystemExit(f"Cannot find G-code directory: {directory}")
    try:
        curses.wrapper(lambda screen: Terminal(screen, rig, directory).loop())
    except curses.error as exc:
        raise SystemExit(f"Cannot open the terminal interface: {exc}") from exc
