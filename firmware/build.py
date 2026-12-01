"""Check the recorded FrikkBot inputs or reproduce the reference Marlin HEX."""

import argparse
import hashlib
from importlib import metadata
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile


ROOT = Path(__file__).resolve().parent
HEADERS = {"Configuration.h", "Configuration_adv.h"}


def read_json(path):
    return json.loads(path.read_text())


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_inputs(lock):
    for name, digest in lock["reference"]["inputs_sha256"].items():
        if sha256(ROOT / name) != digest:
            raise ValueError(f"Reference input changed: {name}")
    config = read_json(ROOT / "configuration.json")
    if set(config) != HEADERS:
        raise ValueError("Expected the two Marlin configuration headers")
    return config


def configure(text, settings):
    for name, value in settings.items():
        if not re.fullmatch(r"[A-Z][A-Z0-9_]*", name):
            raise ValueError(f"Invalid Marlin define: {name}")
        if value is not None and (not isinstance(value, str) or "\n" in value or "\r" in value):
            raise ValueError(f"Expected a single line for {name}")
        pattern = rf"^[ \t]*(?://[ \t]*)?#define[ \t]+{name}(?:[ \t]+[^\n]*)?$"
        line = f"// #define {name}" if value is None else f"#define {name} {value}".rstrip()
        text, count = re.subn(pattern, lambda _: line, text, flags=re.MULTILINE)
        if count != 1:
            raise ValueError(f"Expected one definition of {name}, found {count}")
    return text


def verify_toolchain(core):
    if sys.version_info[:2] != (3, 12):
        raise ValueError("The recorded compiler environment requires Python 3.12")
    for pin in (ROOT / "toolchain/requirements.lock.txt").read_text().splitlines():
        if not pin or pin.startswith("#"):
            continue
        name, expected = pin.split("==")
        try:
            installed = metadata.version(name)
        except metadata.PackageNotFoundError as exc:
            raise ValueError(f"Missing build dependency: {pin}") from exc
        if installed != expected:
            raise ValueError(f"Expected {pin}, found {installed}")

    host = f"{platform.system()}-{platform.machine()}"
    packages = read_json(ROOT / "toolchain/package-trees.lock.json")
    if host not in packages:
        raise ValueError(f"No pinned AVR toolchain for {host}")
    for name, digest in packages[host].items():
        folder = core / name
        files = {p.relative_to(folder).as_posix(): sha256(p) for p in folder.rglob("*")
                 if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"}
        manifest = json.dumps(files, sort_keys=True, separators=(",", ":")) + "\n"
        if hashlib.sha256(manifest.encode()).hexdigest() != digest:
            raise ValueError(f"Missing or different pinned package at {folder}")


def prepare(work, archive, core, config, lock):
    upstream = lock["marlin"]
    if sha256(archive) != upstream["sha256"]:
        raise ValueError("Marlin archive checksum differs from the lock")
    with tarfile.open(archive, "r:gz") as bundle:
        bundle.extractall(work, filter="data")
    source = work / upstream["archive_root"]
    subprocess.run(["patch", "-f", "-s", "-p1", "-i", ROOT / "patches/marlin.patch"],
                   cwd=source, check=True)
    marlin = source / "Marlin"
    for name, settings in config.items():
        path = marlin / name
        path.write_text(configure(path.read_text(), settings))

    features = marlin / "src/feature"
    for name in ("theta_spindle.cpp", "theta_spindle.h"):
        shutil.copyfile(ROOT / "src" / name, features / name)
    shutil.copyfile(ROOT / "src/speed_control.hpp", features / "theta_speed_control.hpp")

    # Marlin includes .cpp in its AVR build. Preprocess the startup assembly for that unit.
    compiler = core / "packages/toolchain-atmelavr/bin/avr-g++"
    output = subprocess.check_output([compiler, "-mmcu=atmega2560", "-DF_CPU=16000000UL",
                                      "-x", "assembler-with-cpp", "-E", ROOT / "src/startup.S"], text=True)
    assembly = "\n".join(line for line in output.splitlines() if not line.startswith("#"))
    (marlin / "src/HAL/AVR/frikkbot_startup.cpp").write_text(
        '__asm__(R"STARTUP(\n' + assembly + '\n.text\n)STARTUP");\n')
    header = marlin / "src/gcode/frikkbot_build.hpp"
    header.write_text(header.read_text().replace("@FRIKKBOT_BUILD_ID@", lock["reference"]["source_build_id"]))
    return source


def build(args, config, lock):
    core = args.core.resolve()
    verify_toolchain(core)
    # Use the caller's explicitly supplied cache. PlatformIO settings from unrelated builds
    # could otherwise override the location or add build targets.
    env = {k: v for k, v in os.environ.items()
           if not k.startswith("PLATFORMIO_") and k not in {"PYTHONPATH", "PYTHONHOME", "SCONSFLAGS"}}
    env.update(PLATFORMIO_CORE_DIR=str(core), PLATFORMIO_SETTING_ENABLE_TELEMETRY="No",
               PLATFORMIO_SETTING_CHECK_PLATFORMIO_INTERVAL="0", SOURCE_DATE_EPOCH=lock["source_date_epoch"],
               PYTHONDONTWRITEBYTECODE="1")
    with tempfile.TemporaryDirectory(prefix="frikkbot-marlin-") as directory:
        source = prepare(Path(directory), args.archive, core, config, lock)
        target = lock["platformio_environment"]
        subprocess.run([sys.executable, "-m", "platformio", "run", "--environment", target,
                        "--target", "buildprog", "--project-dir", source], env=env, check=True)
        hex_file = source / ".pio" / "build" / target / "firmware.hex"
        if sha256(hex_file) != lock["reference"]["hex_sha256"]:
            raise ValueError("Built HEX differs from the recorded lab release")
        # Keep partial output private if a write fails and preserve any existing release.
        with tempfile.NamedTemporaryFile(dir=args.output.parent) as staged:
            with hex_file.open("rb") as verified:
                shutil.copyfileobj(verified, staged)
            staged.flush()
            os.link(staged.name, args.output)
    print(f"Verified reference HEX: {args.output}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subcommands = parser.add_subparsers(dest="command", required=True)
    subcommands.add_parser("check", help="verify the recorded recipe without the AVR toolchain")
    compile_parser = subcommands.add_parser("build", help="build and compare with the lab reference HEX")
    compile_parser.add_argument("--archive", type=Path, required=True, help="pinned upstream Marlin tar.gz")
    compile_parser.add_argument("--core", type=Path, required=True, help="pinned PlatformIO package cache")
    compile_parser.add_argument("--output", type=Path, required=True, help="new output HEX path")
    args = parser.parse_args()
    lock = read_json(ROOT / "upstream.lock.json")
    try:
        config = check_inputs(lock)
        if args.command == "check":
            print(f"Verified {len(lock['reference']['inputs_sha256'])} reference inputs for Marlin {lock['marlin']['tag']}")
        else:
            build(args, config, lock)
    except (OSError, ValueError, subprocess.CalledProcessError, tarfile.TarError) as exc:
        parser.exit(1, f"Firmware {args.command} failed: {exc}\n")


if __name__ == "__main__":
    main()
