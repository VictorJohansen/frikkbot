"""Compare bare M92 output with the measured scales in a rig-frame/1 record."""

import json
import re
import sys
from decimal import Decimal
from pathlib import Path

from .client import AXES, RigError


def _default_record():
    package = Path(__file__).resolve().parent
    if package.parts[-4:] != ("software", "machine", "src", "rig_motion"):
        raise ValueError("Choose a machine record with --machine-record PATH.")
    return package.parents[3] / "machine" / "frame-measurements.json"


def _recorded_scales(path):
    record = json.loads(path.read_text(encoding="utf-8"), parse_float=Decimal)
    if not isinstance(record, dict) or record.get("schema") != "rig-frame/1":
        raise ValueError("Expected a machine record with schema rig-frame/1.")
    values = record.get("values")
    scales = values.get("steps_per_unit") if isinstance(values, dict) else None
    if not isinstance(scales, dict) or not scales:
        raise ValueError("The record is missing its axis scales at values.steps_per_unit.")
    return scales


def _reported_scales(lines):
    """Retain the printed precision. Mark invalid or repeated axis tokens as ambiguous."""
    reported = {}
    for line in lines:
        match = re.fullmatch(r"\s*(?:echo:\s*)?M92\b(.*)", line, re.IGNORECASE)
        if match:
            for token in match[1].split():
                axis = token[0].upper()
                if axis in AXES.values():
                    digits = token[1:]
                    if axis in reported or not re.fullmatch(r"\d+(?:\.\d+)?", digits):
                        reported[axis] = None
                    else:
                        reported[axis] = Decimal(digits)
    return reported


def _compare(key, entry, reported):
    letter, _, axis = key.partition("_")
    if AXES.get(axis) != letter or not letter:
        return "unverified", "unsupported axis in machine record"
    if not isinstance(entry, dict) or entry.get("status") != "measured":
        return "unverified", "missing or unsupported measurement status"
    expected = entry.get("value")
    if type(expected) not in (int, Decimal) or not Decimal(expected).is_finite() or expected <= 0:
        return "unverified", "invalid or missing recorded scale"
    if letter not in reported:
        return "unverified", f"M92 did not report {letter}"
    active = reported[letter]
    if active is None or active <= 0:
        return "unverified", f"invalid or ambiguous M92 value for {letter}"
    half_unit = Decimal(5).scaleb(active.as_tuple().exponent - 1)
    outcome = "match" if active - half_unit <= expected <= active + half_unit else "differs"
    units = "steps/degree" if axis == "theta" else "steps/mm"
    return outcome, f"recorded {expected}, active {active} {units}"


def cmd_check_settings(args, rig):
    """Check settings without a reservation, movement or controller writes."""
    try:
        path = args.machine_record or _default_record()
        scales = _recorded_scales(path)
    except (OSError, ValueError) as exc:
        print(f"unverified: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
    print(f"Machine record: {path}")
    try:
        reported = _reported_scales(rig.query("M92"))
    except (OSError, RigError, ValueError) as exc:
        print(f"unverified: could not read M92: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
    matched = True
    for key, entry in scales.items():
        outcome, detail = _compare(key, entry, reported)
        print(f"{key}: {outcome} ({detail})")
        if outcome != "match":
            matched = False
    if not matched:
        raise SystemExit(1)
