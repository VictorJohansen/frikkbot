"""Choose an existing frikkbot part model or register a distinct candidate."""
import argparse
import csv
import io
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import urlsplit

from catalog_io import atomic_write, catalog_lock

ROOT = Path(__file__).resolve().parents[2]
CATALOG = Path("hardware/parts/parts-list.csv")
TAG_REGISTER = Path("docs/part-tags.md")
TAG_SOURCES = (CATALOG, Path("hardware/cad/placements.csv"), Path("machine/as-built.md"),
               Path("hardware/cad/tag-migration.md"))


def registered_families(root):
    text = (root / TAG_REGISTER).read_text(encoding="utf-8")
    section = text.split("## Category and type register\n", 1)[-1].split("\n## ", 1)[0]
    families = set()
    for line in section.splitlines():
        match = re.match(r"^\| `([A-Z]{3})`[^|]*\|([^|]+)\|", line)
        if match:
            families.update(f"{match[1]}-{code}" for code in re.findall(r"`([A-Z]{3})`", match[2]))
    return families


def catalog_rows(raw):
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8"), newline=""), strict=True)
    rows = list(reader)
    tags = [row["model_tag"] for row in rows]
    valid = all(re.fullmatch(r"[A-Z]{3}-[A-Z]{3}-[0-9]{3}", tag or "") for tag in tags)
    if not valid or len(tags) != len(set(tags)):
        raise ValueError("Repair the duplicate or invalid model tags in parts-list.csv first.")
    return reader.fieldnames, rows


def next_tag(root, family):
    """Keep all previously recorded numbers, including retired rows in Git history."""
    expression = re.compile(rf"\b{family}-([0-9]{{3}})(?![a-zA-Z0-9])")
    texts = [(root / path).read_text(encoding="utf-8") for path in TAG_SOURCES if (root / path).is_file()]
    if (root / ".git").exists():
        history = subprocess.run(
            ["git", "log", "--all", "--no-color", "--no-ext-diff", "--unified=0", "--format=", "-p",
             "-G", family + "-[0-9]{3}", "--", *map(str, TAG_SOURCES)],
            cwd=root, capture_output=True, text=True, check=True,
        )
        texts.append(history.stdout)
    number = max((int(n) for text in texts for n in expression.findall(text)), default=0) + 1
    if number > 999:
        raise ValueError(f"The three-digit model numbers for {family} are exhausted.")
    return f"{family}-{number:03d}"


def validate_source(root, source):
    if not source:
        return
    url = urlsplit(source)
    if url.scheme == "https" and url.netloc:
        return
    if url.scheme or url.netloc or Path(url.path).is_absolute() or ".." in Path(url.path).parts:
        raise ValueError("--source must be an HTTPS URL or a file path relative to the repository.")
    if not (root / url.path).is_file():
        raise ValueError(f"Source file does not exist: {url.path}")


def create_model(root, family, name, details):
    path = root / CATALOG
    with catalog_lock(path.parent):
        raw = path.read_bytes()
        columns, rows = catalog_rows(raw)
        for row in rows:
            same_name = row["part"].strip().casefold() == name.casefold()
            same_spec = row["specification"].strip().casefold() == details["specification"].casefold()
            if row["model_tag"].startswith(family + "-") and same_name and (same_spec or not details["specification"]):
                raise ValueError(f"A model with that description exists: {row['model_tag']}. "
                                 "Use --reuse or supply a distinguishing --spec.")
        tag = next_tag(root, family)
        new_row = dict(details, part=name, model_tag=tag, scope="Candidate", basis="")
        newline = "\r\n" if raw.partition(b"\n")[0].endswith(b"\r") else "\n"
        addition = io.StringIO(newline="")
        csv.DictWriter(addition, columns, lineterminator=newline).writerow(new_row)
        separator = b"" if raw.endswith((b"\n", b"\r")) else newline.encode()
        atomic_write(path, raw + separator + addition.getvalue().encode("utf-8"))
        return tag


def main(argv=None, root=ROOT):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("family", help="Registered three-letter category and type, e.g. SEN-LIM")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--list", action="store_true", help="Only list this family's model tags")
    action.add_argument("--reuse", metavar="TAG", help="Select an existing model without recording a placement")
    action.add_argument("--new", metavar="NAME", help="Register a distinct model with this name")
    parser.add_argument("--spec", default="", help="Dimensions, product number or other distinguishing details")
    parser.add_argument("--source", default="", help="Manufacturer URL or repository-relative reference file")
    parser.add_argument("--assembly", default="", help="Intended assembly, if known")
    parser.add_argument("--how-to-obtain", default="", help="E.g. Buy, Print, Salvage or Existing stock")
    args = parser.parse_args(argv)
    family = args.family.strip().upper()
    try:
        if family not in registered_families(root):
            raise ValueError(f"Unknown family {family!r}. Register its category and type in {TAG_REGISTER} first.")
        _, rows = catalog_rows((root / CATALOG).read_bytes())
        matches = {row["model_tag"]: row for row in rows if row["model_tag"].startswith(family + "-")}
        print(f"{family} models:")
        for tag, row in sorted(matches.items()):
            print(f"  {tag}  {row['part']}")
        if not matches:
            print("  No models yet.")
        if args.new is None and any((args.spec, args.source, args.assembly, args.how_to_obtain)):
            raise ValueError("Model details require --new NAME.")
        if args.list:
            return 0
        if args.new is None and args.reuse is None:
            if not sys.stdin.isatty():
                print("To choose, pass --reuse TAG or --new NAME.")
                return 0
            choice = input("Select a full model tag, type new, or press Enter to cancel: ").strip()
            if not choice:
                return 0
            if choice.casefold() == "new":
                args.new = input("Distinct model name (Enter to cancel): ").strip()
                if not args.new:
                    return 0
            else:
                args.reuse = choice
        if args.reuse:
            tag = args.reuse.strip().upper()
            if tag not in matches:
                raise ValueError(f"{tag!r} is not a recorded {family} model.")
            print(f"Using {tag}. Record a new placement separately when its position is known.")
            return 0
        if not args.new or not args.new.strip():
            raise ValueError("Supply a nonempty part name.")
        source = args.source.strip()
        validate_source(root, source)
        tag = create_model(root, family, args.new.strip(), {
            "assembly": args.assembly.strip() or "Unassigned",
            "specification": args.spec.strip(),
            "source_record": source,
            "how_to_obtain": args.how_to_obtain.strip() or "To determine",
        })
        print(f"Added {tag} to {CATALOG}. Run just parts to refresh the catalog.")
        return 0
    except (KeyboardInterrupt, EOFError):
        print("\nCancelled.")
        return 1
    except (OSError, ValueError, csv.Error, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"part-add: {exc}\n")


if __name__ == "__main__":
    sys.exit(main())
