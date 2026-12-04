set positional-arguments

# List local workflows.
default:
    @just --list

# Prepare the shared service and CLI in this checkout.
setup:
    @sh software/machine/scripts/setup-local.sh

# Run a file on a fresh simulator, or give a directory to choose a file interactively.
simulate program="software/machine/examples/first-move.gcode":
    @software/machine/.venv/bin/python software/machine/scripts/simulate-file.py -- "$1"

# Open the terminal interface on a private simulator with reservable cameras.
tui directory="software/machine/examples":
    @software/machine/.venv/bin/python software/machine/scripts/simulate-file.py --tui -- "$1"

# Open the onboard computer's installed TUI over SSH with your operator account.
tui-machine destination="frikkbot-machine":
    @ssh -t -- "$1" /opt/rig-motion/.venv/bin/rig-motion tui

# Exercise the shared service, drive calculations, firmware and hardware authoring tools.
test:
    @software/machine/.venv/bin/python -m pytest -q software/machine/tests
    @software/machine/.venv/bin/python firmware/build.py check
    @software/machine/.venv/bin/python -m unittest discover -s firmware/tests
    @python3 -m unittest discover -s machine/tests
    @python3 -m unittest discover -s hardware/parts/tests
    @python3 -m unittest discover -s hardware/wiring/tests

# Refresh the hardware catalog after editing the parts list.
parts:
    @python3 hardware/parts/render_catalog.py
    @python3 hardware/parts/render_prints.py

# Check generated indexes and the README assembly image in a fresh clone.
parts-check:
    @python3 hardware/parts/render_catalog.py --check
    @python3 hardware/parts/render_prints.py --check
    @python3 hardware/cad/readme_render.py

# Verify checksums of the local CAD and manufacturing files.
parts-files-check:
    @python3 hardware/cad/verify_files.py

# List or register a part model in a family, e.g. just part-add SEN-LIM.
part-add *args:
    @python3 hardware/parts/add_part.py "$@"

# Edit the electrical interface of a part model, e.g. just interface-add SEN-LIM-001.
interface-add *args:
    @python3 hardware/parts/add_interface.py "$@"

# Validate device, port, terminal, wire and cable references in this checkout.
wiring-check:
    @python3 hardware/wiring/validate.py

# Generate the wiring views and refresh their links in the parts catalog.
wiring:
    @uv run --locked --project hardware/wiring python hardware/wiring/render.py
    @python3 hardware/parts/render_catalog.py

# Check the wiring views and their catalog links against a fresh render.
wiring-render-check:
    @uv run --locked --project hardware/wiring python hardware/wiring/render.py --check
    @python3 hardware/parts/render_catalog.py --check

# Start a dated machine evidence entry with its affected tags.
evidence-add *args:
    @python3 -m machine.evidence_tools add "$@"

# Attach a photo to an entry and tag the items visible in it.
evidence-photo *args:
    @python3 -m machine.evidence_tools photo "$@"

# Find entries and individual photos by tag. Use --photos for photos only.
evidence-find *args:
    @python3 -m machine.evidence_tools find "$@"
