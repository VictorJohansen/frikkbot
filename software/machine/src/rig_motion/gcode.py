"""
gcode.py
========

Small, pure helpers for the G-code lines rig-motion passes through: which command a
line is, whether it can run without a reservation, how long to wait for its reply, and
parsers for the status replies (M114, M119, M115).
"""
import re

_WORD = re.compile(r"\s*([GMT])\s*(\d+)(?:\.(\d+))?", re.IGNORECASE)
_PARAM = re.compile(r"([A-Z])\s*(-?\d*\.?\d+)?", re.IGNORECASE)

# Report-only commands: safe to send at any time, even while someone else holds the rig.
READ_ONLY = {"M105", "M114", "M115", "M119", "M503", "M31", "M27", "M78"}
# Settings commands that only *report* when sent without parameters.
REPORT_WITHOUT_PARAMS = {"M92", "M201", "M203", "M204", "M205", "M206", "M211", "M220", "M221"}
# Commands whose 'ok' only comes after motion or a wait has finished. M3/M4/M5 are the
# theta spindle (frikkbot spindle build): starting from off and stopping both wait for
# queued positional moves, and M5 also ramps the turntable down.
WAITS = {"M400", "G28", "G4", "G29", "M109", "M190", "M226", "M3", "M4", "M5"}


def strip_comment(line):
    """The line without ';' comments and '(...)' comments, trimmed."""
    line = line.split(";", 1)[0]
    return re.sub(r"\([^)]*\)", "", line).strip()


def command_word(line):
    """'G1', 'M114', ... for a G-code line, or None for a blank/comment-only line.
    Leading line numbers ('N12 G1 ...') are skipped."""
    text = strip_comment(line)
    text = re.sub(r"^N\d+\s*", "", text, flags=re.IGNORECASE)
    m = _WORD.match(text)
    if not m:
        return None
    letter, number, sub = m[1].upper(), int(m[2]), m[3]
    return f"{letter}{number}" + (f".{sub}" if sub else "")


def params(line):
    """Parameter letters and values after the command word: 'G1 X10 F600' -> {'X': 10.0, 'F': 600.0}."""
    text = strip_comment(line)
    text = re.sub(r"^N\d+\s*", "", text, flags=re.IGNORECASE)
    m = _WORD.match(text)
    rest = text[m.end():] if m else text
    out = {}
    for letter, value in _PARAM.findall(rest):
        out[letter.upper()] = float(value) if value not in ("", None) else None
    return out


def is_read_only(line):
    word = command_word(line)
    if word in READ_ONLY:
        return True
    return word in REPORT_WITHOUT_PARAMS and not params(line)


def is_wait(line):
    return command_word(line) in WAITS


def homed_axes(line, default_axes):
    """Axes a successful G28 line homes: the letters given, or default_axes for bare G28."""
    letters = {k for k in params(line) if k in "XYZABC"}
    return letters or set(default_axes)


def parse_position(lines):
    """M114 reply -> {'X': .., 'Z': .., 'A': ..} (logical position, before 'Count')."""
    for line in lines:
        if "X:" in line and not line.startswith("echo:"):
            logical = line.split("Count", 1)[0]
            return {k: float(v) for k, v in re.findall(r"([A-Z]):\s*(-?\d+\.?\d*)", logical)}
    return {}


def parse_counts(lines):
    """M114 reply -> stepper counts {'X': .., ...} (the 'Count' part), or {}."""
    for line in lines:
        if "Count" in line:
            counts = line.split("Count", 1)[1]
            return {k: int(float(v)) for k, v in re.findall(r"([A-Z]):\s*(-?\d+\.?\d*)", counts)}
    return {}


def parse_endstops(lines):
    """M119 reply -> {'x_max': 'open', 'z_max': 'TRIGGERED', ...}."""
    out = {}
    for line in lines:
        m = re.match(r"\s*([a-z0-9_]+):\s*(open|TRIGGERED)\s*$", line)
        if m:
            out[m[1]] = m[2]
    return out


def firmware_name(lines):
    """The 'FIRMWARE_NAME:...' line of an M115 reply, or None."""
    for line in lines:
        if line.startswith("FIRMWARE_NAME:"):
            return line
    return None


def capabilities(lines):
    """M115 reply -> {'EMERGENCY_PARSER': True, 'THETA_SPINDLE': True, ...}."""
    out = {}
    for line in lines:
        m = re.match(r"Cap:([A-Z0-9_]+):([01])$", line.strip())
        if m:
            out[m[1]] = m[2] == "1"
    return out


def error_in(lines):
    """The first line that marks a rejected command, or None."""
    for line in lines:
        lowered = line.lower().removeprefix("echo:").strip()
        if line.startswith("Error:") or lowered.startswith("unknown command") or \
                line.startswith(("Resend:", "rs ", "!!")):
            return line
    return None
