"""Create and search frikkbot machine records and their tagged photos."""

import argparse
from datetime import date
import html
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
from urllib.parse import quote, unquote

from hardware.parts.catalog_io import atomic_write, catalog_lock


ROOT = Path(__file__).resolve().parents[1]
LOG = Path("machine/evidence")
RECORD_ID = re.compile(r"([0-9]{4}-[0-9]{2}-[0-9]{2})-(0[1-9]|[1-9][0-9])")
TAG = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]*")
PHOTOS = "## Photos"
PHOTO_ROW = re.compile(r"^- \[.*\]\(<([^>]+)>\) · tags: (.+)$")
PHOTO_TYPES = {".avif", ".bmp", ".dng", ".gif", ".heic", ".heif", ".jpeg", ".jpg",
               ".png", ".tif", ".tiff", ".webp"}


def tags(values):
    result = []
    seen = set()
    for value in values:
        if not TAG.fullmatch(value):
            raise ValueError(f"Invalid tag {value!r}. Use one identifier per tag.")
        if value.casefold() not in seen:
            seen.add(value.casefold())
            result.append(value)
    if not result:
        raise ValueError("Supply at least one tag.")
    return result


def one_line(value):
    value = value.strip()
    if not value or not value.isprintable():
        raise ValueError("Use nonempty, single-line text.")
    return value


def valid_day(day):
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", day):
        raise ValueError("Use YYYY-MM-DD for the date.")
    return date.fromisoformat(day)


def records(folder):
    return sorted(p for p in folder.glob("*.md") if RECORD_ID.fullmatch(p.stem))


def create_record(folder, day, kind, title, record_tags):
    valid_day(day)
    if kind not in ("correction", "modification"):
        raise ValueError("Choose correction or modification.")
    title = one_line(title)
    record_tags = tags(record_tags)
    template = (folder / "template.md").read_text(encoding="utf-8")
    header, separator, body = template.removeprefix("---\n").partition("\n---\n")
    if not template.startswith("---\n") or not separator or "# <Short description>" not in body:
        raise ValueError("The evidence template needs front matter and a short-description heading.")
    for field, value in (("type", kind), ("tags", json.dumps(record_tags))):
        header, count = re.subn(rf"^{field}:.*$", f"{field}: {value}", header, flags=re.MULTILINE)
        if count != 1:
            raise ValueError(f"The evidence template needs one {field} field.")
    body = body.replace("# <Short description>", "# " + title, 1)
    content = f"---\n{header}\n---\n{body}"
    with catalog_lock(folder):
        numbers = [int(p.stem[-2:]) for p in records(folder) if p.stem.startswith(day + "-")]
        sequence = max(numbers, default=0) + 1
        if sequence > 99:
            raise ValueError("All two-digit record IDs have been allocated for that day.")
        path = folder / f"{day}-{sequence:02d}.md"
        # Publish a complete file without replacing an independently created record.
        with tempfile.NamedTemporaryFile(dir=folder) as stage:
            stage.write(content.encode("utf-8"))
            stage.flush()
            os.link(stage.name, path)
    return path


def photo_section(content):
    headings = list(re.finditer(r"^## Photos[ \t]*$", content, re.MULTILINE))
    if len(headings) > 1:
        raise ValueError("Keep a single Photos section in the record.")
    if not headings:
        return None
    return headings[0].end()


def attach_photo(folder, record_id, source, photo_tags, caption=None, name=None):
    match = RECORD_ID.fullmatch(record_id)
    if not match:
        raise ValueError("Use a dated record ID such as 2026-11-29-01.")
    valid_day(match[1])
    photo_tags = tags(photo_tags)
    filename = source.name if name is None else name
    if Path(filename).name != filename or not filename.isprintable() or "\\" in filename:
        raise ValueError("Use a plain filename for the photo.")
    if not source.is_file():
        raise FileNotFoundError(f"Photo file not found: {source}")
    if source.suffix.lower() not in PHOTO_TYPES or Path(filename).suffix.lower() != source.suffix.lower():
        raise ValueError("Use a photo file and preserve its extension when choosing a name.")
    label = one_line(filename if caption is None else caption)
    # Protect Markdown label delimiters and all inline formatting, including raw HTML.
    label = re.sub(r"([\\\[\]`*_~])", r"\\\1", html.escape(label, quote=False))
    relative = Path("attachments") / record_id / filename
    link = quote(relative.as_posix(), safe="/")
    row = f"- [{label}](<{link}>) · tags: " + ", ".join(f"`{tag}`" for tag in photo_tags)
    record = folder / (record_id + ".md")
    target = folder / relative
    with catalog_lock(folder):
        content = record.read_text(encoding="utf-8")
        start = photo_section(content)
        if start is None:  # Also support manually drafted records without photos.
            content = content.rstrip() + "\n\n" + PHOTOS + "\n"
            start = len(content)
        # Leave subsequent sections in manually edited records in place.
        following = re.search(r"^#{1,2} ", content[start:], re.MULTILINE)
        end = start + following.start() if following else len(content)
        updated = content[:end].rstrip() + "\n\n" + row + "\n"
        if end < len(content):
            updated += "\n" + content[end:]
        if target.parent.resolve() != folder.resolve() / relative.parent:
            raise ValueError("Photo attachments must be stored inside the evidence folder.")
        if target.exists():
            raise ValueError(f"{relative} already exists. Choose a different --name.")
        with source.open("rb") as original:
            target.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=target.parent) as stage:
                shutil.copyfileobj(original, stage)
                stage.flush()
                os.link(stage.name, target)
        try:
            atomic_write(record, updated.encode("utf-8"))
        except BaseException:
            target.unlink()
            raise
    return target


def entry_tags(content):
    header = content.split("\n---\n", 1)[0]
    match = re.search(r"^tags:[ \t]*\[([^\]\n]*)\][ \t]*(?:#.*)?$", header, re.MULTILINE)
    if not content.startswith("---\n") or not match:
        raise ValueError("Expected an inline tags list in the record front matter.")
    return tags([v.strip().strip("\"'") for v in match[1].split(",")])


def find_matches(folder, requested, photos_only):
    wanted = {tag.casefold() for tag in tags(requested)}
    for record in records(folder):
        try:
            content = record.read_text(encoding="utf-8")
            if not photos_only and wanted.issubset(t.casefold() for t in entry_tags(content)):
                yield record
            start = photo_section(content)
            if start is None:
                continue
            for line in content[start:].splitlines():
                if line.startswith(("# ", "## ")):
                    break
                if not line.startswith("- "):
                    continue
                match = PHOTO_ROW.fullmatch(line)
                if not match:
                    raise ValueError(f"Unrecognized photo row: {line}")
                relative = Path(unquote(match[1]))
                if relative.parent != Path("attachments") / record.stem:
                    raise ValueError(f"Unexpected photo path {relative}.")
                photo_tags = tags([v.strip().strip("`") for v in match[2].split(",")])
                if wanted.issubset(t.casefold() for t in photo_tags):
                    yield folder / relative
        except ValueError as exc:
            raise ValueError(f"{record.name}: {exc}") from exc


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help=argparse.SUPPRESS)
    commands = parser.add_subparsers(dest="command", required=True)
    add = commands.add_parser("add", help="start a dated modification or correction")
    add.add_argument("--type", choices=("modification", "correction"), required=True)
    add.add_argument("--title", required=True)
    add.add_argument("--tag", action="append", required=True)
    add.add_argument("--date", default=date.today().isoformat(), help="event date, YYYY-MM-DD")
    photo = commands.add_parser("photo", help="attach one independently tagged photo")
    photo.add_argument("record_id")
    photo.add_argument("source", type=Path)
    photo.add_argument("--tag", action="append", required=True)
    photo.add_argument("--caption")
    photo.add_argument("--name", help="choose a unique filename with the original extension")
    find = commands.add_parser("find", help="find records and photos with all given tags")
    find.add_argument("tags", nargs="+")
    find.add_argument("--photos", action="store_true", help="list matching photos only")
    args = parser.parse_args(argv)
    folder = args.root / LOG
    try:
        if args.command == "add":
            paths = [create_record(folder, args.date, args.type, args.title, args.tag)]
        elif args.command == "photo":
            paths = [attach_photo(folder, args.record_id, args.source, args.tag,
                                  args.caption, args.name)]
        else:
            paths = find_matches(folder, args.tags, args.photos)
        for path in paths:
            print(path.relative_to(args.root))
    except (OSError, ValueError) as exc:
        parser.exit(1, f"evidence-{args.command}: {exc}\n")


if __name__ == "__main__":
    main()
