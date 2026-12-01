#!/bin/sh
set -eu
cd "$(dirname "$0")/.."

python_bin=${FRIKKBOT_PYTHON:-python3}
if ! "$python_bin" -c 'import sys; sys.exit(sys.version_info < (3, 11))'; then
    echo "Local setup needs Python 3.11 or later with venv. Set FRIKKBOT_PYTHON to its executable." >&2
    exit 1
fi

if command -v uv >/dev/null 2>&1; then
    uv_bin=uv
else
    # Keep the bootstrap tool private to this checkout.
    uv_version=0.12.7
    tools_dir=".setup/uv-$uv_version"
    uv_bin="$tools_dir/bin/uv"
    if [ ! -x "$uv_bin" ]; then
        "$python_bin" -m venv "$tools_dir"
        "$tools_dir/bin/python" -m pip install --disable-pip-version-check "uv==$uv_version"
    fi
fi

UV_PROJECT_ENVIRONMENT="$PWD/.venv" \
    "$uv_bin" sync --locked --project . --python "$python_bin"
echo "Local setup complete. Run 'just simulate' to try the example."
