# frikkbot

frikkbot is a research machine with a rotating platter. The tool moves up and down and toward or away from the centre of the platter. Experiments control these movements using G-code.

[Try the simulator](docs/local-setup.md) · [Connect to the machine](software/access/README.md) · [Write an experiment](software/machine/README.md#use-the-python-client) · [Contribute](docs/README.md#contribute)

<p align="center">
  <a href="hardware/assembly/README.md"><img src="docs/images/frikkbot.png" width="360" alt="frikkbot with a black platter, a camera and ring light overhead, and a line laser on the left upright aimed toward the tool head"></a>
</p>

## How the repository fits together

- [Hardware](hardware/README.md) shows how the machine is built. Find a part in the [catalog](hardware/parts/catalog.md), see where it fits in the [assembly](hardware/assembly/README.md), or trace its connections in the [wiring diagram](hardware/wiring/connections.md). Open the [CAD index](hardware/cad/README.md) for the full model or the [builder files](hardware/parts/downloads/README.md) for individual parts.
- [Machine](machine/README.md) describes this lab’s build. The [as-built record](machine/as-built.md) lists what is fitted and links to measurements for that setup.
- [Software](software/README.md) lets experiments reserve the machine. The onboard computer runs the machine service and sends G-code to the motion controller over USB. You can run the same service on your own computer with a simulated controller.
- [Firmware](firmware/README.md) runs on the controller board. It reads those commands and drives the motors.
- [Guides](docs/README.md) in the `docs` folder walk you through using the machine and contributing changes.
