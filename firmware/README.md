# Controller firmware

This folder reproduces the Marlin image recorded for the MKS Gen L controller on 18 October 2026. Start with the [configuration](configuration.json) for compiled defaults. For this particular machine’s measured axis scales and offsets, see the [machine record](../machine/README.md).

| File | Purpose |
| --- | --- |
| [configuration.json](configuration.json) | Overrides for the two Marlin configuration headers. A string supplies a value, an empty string enables a flag, and null disables it. |
| [upstream.lock.json](upstream.lock.json) | Marlin source revision and archive checksum, expected build identity and reference HEX checksum. |
| [src/](src/) | The spindle driver, speed ramp and AVR startup assembly. |
| [patches/marlin.patch](patches/marlin.patch) | Integrates the drivers, axis routing, homing and build-time checks into Marlin. |
| [toolchain/](toolchain/) | Pinned Python packages and AVR toolchain checksums for each recorded host. |
| [build.py](build.py) and [tests/](tests/) | Check the recipe, prepare the sources and compare the compiled image with the reference. |

## Check the checkout

Run these commands from the repository root with Python 3.11 or later. They use the standard library.

```sh
python3 firmware/build.py check
python3 -m unittest discover -s firmware/tests
```

## Reproduce the controller image

Start at the repository root with Python 3.12, `curl` and `patch` available. The Apple Silicon compiler package contains an Intel Mac executable, so that host also needs Rosetta. Create a temporary build directory and install the [Python dependencies](toolchain/requirements.lock.txt) and [AVR tools](toolchain/package-trees.lock.json) there.

```sh
build_dir=$(mktemp -d)
python3.12 -m venv "$build_dir/venv"
build_python="$build_dir/venv/bin/python"
"$build_python" -m pip install -r firmware/toolchain/requirements.lock.txt
PLATFORMIO_CORE_DIR="$build_dir/core" "$build_python" -m platformio pkg install --global \
    --platform platformio/atmelavr@4.0.1 \
    --tool platformio/framework-arduino-avr@5.1.0 \
    --tool platformio/toolchain-atmelavr@1.70300.191015 \
    --tool platformio/tool-scons@4.41101.0
```

Fetch the pinned Marlin source and compile it in the same shell.

```sh
marlin_url=$("$build_python" -c 'import json; print(json.load(open("firmware/upstream.lock.json"))["marlin"]["url"])')
curl -fL "$marlin_url" -o "$build_dir/marlin.tar.gz"
"$build_python" firmware/build.py build --archive "$build_dir/marlin.tar.gz" \
    --core "$build_dir/core" --output "$build_dir/firmware.hex"
```

The builder checks the source archive and installed tool files before compiling. It writes `firmware.hex` at the printed path only when the SHA-256 matches the [reference checksum](upstream.lock.json) recorded for the 18 October 2026 lab installation.

### Verified hosts

Both builds were exercised on 29 November 2026 with Python 3.12.13 and an empty PlatformIO cache.

| Build host | Result |
| --- | --- |
| macOS on Apple Silicon | The output matched the recorded HEX byte for byte. Use this host to reproduce the reference release. |
| Debian Bookworm on ARM64 | Compilation succeeded. One of the 54,436 program bytes differed, at flash address `0x31F2` in a jump inside `GCodeParser::parse(char*)` (reference `0x0B`, Linux `0x0D`). The checksum check rejected the output. |

The jump handles parameters following a quoted G-code argument. The macOS-built image sets an already-true flag to true again. The Linux-built image skips those two instructions. In an ATmega2560 simulator, six commands produced identical parser results. For example, `M0 "Inspect" S5` produced the same text and parameter in both images. The Mac build took 950 simulated parser cycles and the Linux build took 948. The test ended at parser return, before command dispatch. Use macOS to reproduce this release byte for byte.

## Reviewing an intentional firmware change

The current `build.py build` command reproduces the recorded release. It rejects changed inputs and writes output only when the image matches the expected checksum. Preparing a changed image needs a separate candidate build.

1. Identify the previous release by its source revision, build ID and HEX checksum. Preserve that revision and a retrievable copy of the matching HEX so the existing installation can be reproduced.
2. Prepare the change on a separate branch. Give the candidate its own build identity, compile it on the reference host and record the exact inputs, toolchain, HEX checksum and tests for the changed behavior. Candidate generation is the next tooling addition when a change is needed.
3. Review the source change and test results. Rebuild the proposed release from a clean checkout using its proposed lock and require the same HEX checksum. Once accepted, retain the reviewed revision, lock and matching image together as the new reference.
4. Record installation when it actually occurs. Verify the controller’s `M115` build identity against the new release and align the machine service’s expected identity with the installation. Record the former and new identities in the machine’s [modification record](../machine/evidence/README.md). [Service configuration example](../software/deploy/rig-motion.toml.example)

The frikkbot source and patch came from the original repository's `software/firmware` at commit `2fe29d49151d4a2b4dde2c6e5366586ab3244822`. The [build lock](upstream.lock.json) identifies the upstream Marlin revision and the inputs used here. The [Marlin license](patches/LICENSE.Marlin) accompanies the upstream patch.
