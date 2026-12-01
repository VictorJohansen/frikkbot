# frikkbot

frikkbot is a research machine with a radial tool axis, a vertical carriage and a rotating work platter. This checkout contains the shared base. A scanning or cutting project can use it from a separate repository.

| I want to… | Open |
| --- | --- |
| Find parts, CAD, assembly or wiring information | [Hardware](hardware/README.md) |
| Look up a part by tag, open its model or see where to get it | [Parts catalog](hardware/parts/catalog.md) |
| Read a part tag, find its Fusion placement or add a category | [Part tags and available types](docs/part-tags.md) |
| Find the documented machine baseline | [Machine](machine/README.md) |
| Record or look up a machine change | [Machine evidence](machine/evidence/README.md) |
| Inspect the firmware configuration and build | [Firmware](firmware/README.md) |
| Reserve hardware or run a G-code file | [Software](software/README.md) |
| Browse setup and contributor guides | [Documentation](docs/README.md) |

To try the software, run `just setup` and then `just simulate` from this directory. The example runs on a private simulated controller. [Local setup guide](docs/local-setup.md)
