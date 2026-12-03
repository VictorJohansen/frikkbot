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

## Work on the service

- [Client](src/rig_motion/client.py) and [server](src/rig_motion/server.py) handle reservations and requests.
- [Marlin connection](src/rig_motion/marlin.py) and [simulator](src/rig_motion/marlin_simulator.py) implement controller communication.
- [CLI](src/rig_motion/cli.py), [file picker](src/rig_motion/file_picker.py) and [settings comparison](src/rig_motion/check_settings.py) implement the terminal commands.

Run `just test` at the repository root after changing the service. The Python entry point is `rig_motion.client.RigClient`. The CLI accepts `frikkbot` and `rig-motion`.

The service and client originate in Jokubas’s [rig-motion source](https://github.com/NinjaV2/rig-motion/tree/89b92cc17c4880a725284ba978b7f26db7af708b). See the [upstream socket protocol](https://github.com/NinjaV2/rig-motion/blob/89b92cc17c4880a725284ba978b7f26db7af708b/README.md).
