# The physical machine

Start with the [as-built record](as-built.md) for this lab's frikkbot. It describes the installed configuration by assembly and identifies where a fitted detail is unknown.

The three [drive records](drives/README.md) describe mechanisms that can change independently. Replacing a platter pulley updates the theta record. The [frame measurements](frame-measurements.json) describe the shared geometry of the tool, platter and camera and the measured axis scales for that setup.

| Question | Record |
| --- | --- |
| Where does a part sit in the assembly? | [CAD and placement tags](../hardware/cad/README.md) |
| What connects to each terminal? | [Wiring diagram and connections](../hardware/wiring/README.md) |
| Where is zero, and which way is positive? | [Coordinate frames](../docs/coordinate-frames.md) |
| What scales and offsets apply to the documented setup? | [Machine frame](frame-measurements.json) |
| What would the installed parts predict? | [Axis drive records](drives/README.md) |
| Which installed details are uncertain? | [Assembly baseline](as-built.md), [drive inputs](drives/README.md) and [cable and terminal notes](../hardware/wiring/connections.md) |
| How do I record a change or find photos of a tagged part? | [Evidence commands and format](evidence/README.md) |

Another build can use the same coordinate convention and document its own fitted parts, wiring and measurements.
