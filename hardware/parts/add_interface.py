"""Add or edit the electrical interface of one catalog model."""
import argparse
import csv
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile

from catalog_io import atomic_write, catalog_lock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "hardware/wiring"))
from validate import csv_index, load_json, validate_repository

MISSING = object()


def json_bytes(value):
    return (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def read_register(path):
    register = load_json(path)
    if not isinstance(register, dict) or not isinstance(register.get("models"), dict):
        raise ValueError(f"{path} must contain a models object.")
    return register


def save_entry(root, path, tag, original, entry):
    with catalog_lock(path.parent):
        # Merge unrelated edits made while the editor was open.
        baseline = path.read_bytes()
        register = read_register(path)
        current = register["models"].get(tag, MISSING)
        if current != original and current != entry:
            raise ValueError(f"{tag} changed during editing. Review the latest entry and merge your changes.")
        register["models"][tag] = entry
        validate_repository(root, interfaces=register)
        if current == entry:
            return False
        if path.read_bytes() != baseline:
            raise ValueError(f"{path.name} changed during validation. Retry with the latest copy.")
        atomic_write(path, json_bytes(register))
        return True


def edit_entry(root, path, tag, original, template):
    editor = os.environ.get("VISUAL") or os.environ.get("EDITOR")
    if not editor and not sys.stdin.isatty():
        raise ValueError("Set VISUAL or EDITOR, or pass --no-edit or --from-file FILE.")
    command = shlex.split(editor or "vi")
    if not command:
        raise ValueError("The configured editor command is empty.")
    initial = json_bytes(template)
    with tempfile.NamedTemporaryFile(prefix=f"{tag}-", suffix=".json", delete=False) as stream:
        draft = Path(stream.name)
        stream.write(initial)
    keep_draft = False
    try:
        subprocess.run([*command, str(draft)], check=True)
        if not draft.exists() or draft.read_bytes() == initial:
            return False
        return save_entry(root, path, tag, original, load_json(draft))
    except (KeyboardInterrupt, ValueError, OSError, subprocess.CalledProcessError):
        if draft.exists() and draft.read_bytes() != initial:
            keep_draft = True
            print(f"Your edited draft is available at {draft}", file=sys.stderr)
        raise
    finally:
        if not keep_draft:
            draft.unlink(missing_ok=True)


def main(argv=None, *, root=ROOT):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", help="Existing model tag, e.g. SEN-LIM-001")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--no-edit", action="store_true", help="Create an empty starter entry if needed")
    mode.add_argument("--from-file", metavar="FILE", type=Path, help="Replace this model's entry with one JSON object")
    args = parser.parse_args(argv)
    tag = args.model.strip().upper()
    parts = root / "hardware/parts"
    path = parts / "interfaces.json"
    try:
        if tag not in csv_index(parts / "parts-list.csv", "model_tag"):
            raise ValueError(f"Unknown part model {tag!r}. Use a model tag from parts-list.csv.")
        original = read_register(path)["models"].get(tag, MISSING)
        template = {"ports": {}, "terminals": {}} if original is MISSING else original
        if args.no_edit or args.from_file is not None:
            entry = template if args.no_edit else load_json(args.from_file)
            changed = save_entry(root, path, tag, original, entry)
        else:
            changed = edit_entry(root, path, tag, original, template)
        action = "Saved" if changed else "No changes to"
        print(f"{action} {tag} in hardware/parts/interfaces.json.")
    except KeyboardInterrupt:
        print("Cancelled.", file=sys.stderr)
        return 130
    except (ValueError, OSError, csv.Error, subprocess.CalledProcessError) as exc:
        print(f"interface-add: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
