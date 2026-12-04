# Shared machine service

The `rig-motion` service runs on the onboard computer and keeps a single USB connection open to the motion controller. Operators can read status at any time. When a program requests motion, it queues for a turn and gives it back when it releases the reservation or disconnects. [Operator access](../access/README.md) · [Try a file on the simulator](../../docs/local-setup.md)

## Use the Python client

After [local setup](../../docs/local-setup.md), run this example from the repository root, in one terminal. It starts a simulator on a private socket. Leave it running while you try the client.

```sh
sim_dir=$(mktemp -d /tmp/frikkbot-demo.XXXXXX)
echo "$sim_dir"
software/machine/.venv/bin/frikkbot serve --simulate --socket-path "$sim_dir/rig.sock" --state "$sim_dir/state.json"
```

In a second terminal in the repository root, replace `/tmp/frikkbot-demo.XXXXXX` with the directory printed above. The client reads the simulated position, then reserves motion for a short move. Leaving the block releases the reservation.

```sh
RIG_MOTION_SOCKET=/tmp/frikkbot-demo.XXXXXX/rig.sock software/machine/.venv/bin/python - <<'PY'
from rig_motion.client import RigClient

machine = RigClient(owner="example")
print("Start", machine.position())
with machine.reserve("radial travel example") as job:
    job.send("G90")
    job.move(R=5, feed=300)
    job.wait()
print("Finish", machine.position())
PY
```

The final position has `X` at 5 mm. Press Ctrl+C in the service terminal to stop the simulator. [Coordinate frames](../../docs/coordinate-frames.md) · [Client API and errors](src/rig_motion/client.py)

## Socket protocol

Clients exchange one UTF-8 JSON object per line over a local Unix socket. Send one request and read its reply before sending the next. This line requests the current status.

```json
{"id":1,"op":"status"}
```

The reply echoes `id` and includes `ok`. On success, `status.resources` lists the configured resource names, `status.holders` lists current reservations, and `status.waiting` lists queued requests. Each reservation identifies the operating-system account (`user`), the client label (`owner`), the `purpose` and the `resources`. A failed request returns `ok: false`, a machine-readable `code` and an `error` message.

To reserve resources, send `acquire` with `owner`, `purpose` and a list of `resources`. The service grants the requested resources together and returns a `token`. Use that token on the same connection for `send` and `release`. Closing the connection releases its reservations. [Request handlers](src/rig_motion/server.py)

## Work on the service

- [Client](src/rig_motion/client.py) and [server](src/rig_motion/server.py) handle reservations and requests.
- [Marlin connection](src/rig_motion/marlin.py) and [simulator](src/rig_motion/marlin_simulator.py) implement controller communication.
- [CLI](src/rig_motion/cli.py), [TUI](src/rig_motion/tui.py), [file picker](src/rig_motion/file_picker.py) and [settings comparison](src/rig_motion/check_settings.py) implement the terminal commands.

Run `just test` at the repository root after changing the service. The Python entry point is `rig_motion.client.RigClient`. The CLI accepts `frikkbot` and `rig-motion`.
