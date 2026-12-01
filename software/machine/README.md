# Shared machine service

Start with [local setup](../../docs/local-setup.md) to run a G-code file or choose one with the terminal picker. The service grants reservations and keeps one connection to the Marlin controller.

| I want to… | Read |
| --- | --- |
| Reserve hardware or send a command from Python | [Client](src/rig_motion/client.py) |
| See how requests are queued and dispatched | [Server](src/rig_motion/server.py) |
| Inspect the serial connection or try a simulated board | [Marlin connection](src/rig_motion/marlin.py) and [simulator](src/rig_motion/marlin_simulator.py) |
| See how file selection works, or how settings are compared | [CLI](src/rig_motion/cli.py), [file picker](src/rig_motion/file_picker.py) and [settings check](src/rig_motion/check_settings.py) |

The service and client originate in Jokubas’s [rig-motion source](https://github.com/NinjaV2/rig-motion/tree/89b92cc17c4880a725284ba978b7f26db7af708b). The [upstream guide](https://github.com/NinjaV2/rig-motion/blob/89b92cc17c4880a725284ba978b7f26db7af708b/README.md) documents the socket protocol. The scanner-facing import `rig_motion` and client class `RigClient` retain their existing names during review. The CLI supports both `frikkbot` and `rig-motion`.
