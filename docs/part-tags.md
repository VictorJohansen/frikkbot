# Part and placement tags

In the parts catalog, the model tag identifies the part design. **Used in** lists the full tag for each registered position in the machine. Open a position to find its Fusion Selection Set or, for a wired device awaiting an assembly placement, its row in the wiring table. [Parts catalog](../hardware/parts/catalog.md)

A standalone 3D model describes a part’s shape. A placement in the Fusion assembly shows where it fits. The installed MakerBot camera illustrates the distinction. Its model `SEN-CAM-001` has a standalone STEP file. Its position `SEN-CAM-001-001` is currently documented in wiring. [Camera model](../hardware/parts/catalog.md#sen-cam-001) · [Installed camera](../hardware/wiring/connections.md#sen-cam-001-001)

## Read a tag

| Tag | What it selects |
| --- | --- |
| `SEN` | The sensor category, which includes switches and cameras. |
| `SEN-LIM` | Every limit-switch model. |
| `SEN-LIM-001` | The lever switch used on frikkbot. Both positions share one [model record](../hardware/parts/catalog.md#sen-lim-001). |
| `SEN-LIM-001-001` | Height-axis home switch. The original CAD role is `H-HOME`. |
| `SEN-LIM-001-002` | Radial-axis home switch. The original CAD role is `R-HOME`. The H module owns its CAD geometry. |
| `PWR-SUP-001-001` | Installed Dell USB-C adapter that powers the onboard computer. The same tag identifies its [electrical connections](../hardware/wiring/connections.md#pwr-sup-001-001) and its [placement in the assembly](../hardware/cad/placement-index.md#pwr-sup-001-001). |

A tag has **three uppercase letters for category, three for type, three digits for model and three digits for placement**. The model number starts at `001` within a category and type. Placement numbers start at `001` within a model. A different switch model could be `SEN-LIM-002`, with its own first placement `SEN-LIM-002-001`. Geometry and the placement index supply the assembly location. Manufacturer part numbers, supplier SKUs and dimensions have their own fields.

The electronics examples are `ELE-CMP-001` for the Raspberry Pi 5 model and `ELE-CTL-001` for the Makerbase controller. The original CAD roles are `CTRL-HOST` and `CTRL-MOTION`, respectively. The parts list retains the mapping alongside the older model identifiers where available.

## Category and type register

The full prefix matters. For example, `FST-NUT` identifies a fastening nut and `TRN-NUT` a nut that drives a carriage along a lead screw.

| Category | Registered types |
| --- | --- |
| `ACT` · Actuator | `STP` stepper motor |
| `ELE` · Electronics | `ADP` interface adapter, `CMP` computer, `CTL` controller, `DRV` driver module, `JMP` jumper shunt, `LGT` light, `RFD` RFID inlay, `SWI` switch, `TRM` termination rack |
| `FST` · Fastener | `NUT` nut, `SCR` screw or bolt, `SPC` spacing hardware, `WSH` washer |
| `PWR` · Power | `CNV` converter, `INL` inlet, `PSU` power supply unit, `SUP` external power adapter |
| `SEN` · Sensor and sensing reference | `CAM` camera, `HAL` Hall sensor, `LIM` limit switch, `MAG` index magnet, `NFC` NFC reader, `TGT` sensor target |
| `STR` · Structure | `BRK` angle bracket, `CAP` end cap, `EXT` extrusion, `GRD` guard or skirt, `MNT` mount or support, `PAD` levelling pad, `PLT` plate, `PNL` panel |
| `TLS` · Tooling | `CUT` cutting tool, `HLD` tool holder or receiver |
| `TRN` · Transmission | `BLT` belt, `BRG` bearing, `CAR` carriage, `HOU` housing, `HUB` hub, `IDL` idler, `NUT` lead-screw nut, `PLT` driven platter, `PUL` timing pulley or driven gear, `RET` bearing retainer, `ROD` guide rod, `SCR` lead screw, `SPC` drive spacer, `SUP` drive support |
| `WIR` · Wiring and cable management | `CHN` cable carrier chain, `HAR` harness, `PWR` power cord, `USB` USB cable |

The `CAD-REF` prefix covers hidden bodies, clearance envelopes and illustrative routes in the [reference index](../hardware/cad/reference-geometry.csv). For example, a clearance envelope can have a selection set in Fusion without adding to a builder’s purchase quantity.

## Add a part

Run `just part-add SEN-LIM` to see the existing models in that family and choose whether to reuse one or register another. Run `just parts` after adding a model to refresh the catalog. For a part with electrical connections, use `just interface-add MODEL-TAG` to define its ports and terminals. [Editing an electrical interface](../hardware/wiring/README.md#add-an-interface-or-connection)

1. Find the closest category and type in the table. Compare the manufacturer part number, dimensions, interfaces and CAD with the existing rows. An identical switch used at a third position uses the existing model number. A new geometry such as a different lever length or a rail cut to a different finished length gets a separate model.
2. If a category or type is missing, add a three-letter code and a plain-language definition to this register. Check for collisions within the category and choose the shortest familiar term that distinguishes the new type.
3. For a distinct model, allocate the next unused model number within its type. Check existing and retired entries, add one parts-list row, and link its CAD and sourcing evidence. When the exact product is unknown, describe the identification gap in the row. Keep spares and design options distinguishable from the assembly.
4. Look for an existing tag for the position before allocating the next unused placement number within its model. Check the CAD and wiring registers, along with retired tags in the machine record and repository history. [CAD placements](../hardware/cad/placements.csv) · [Wiring devices](../hardware/wiring/wiring.json) · [Machine record](../machine/as-built.md)
5. For a position in the Fusion assembly, register its placement tag, map its member bodies and use that tag as the Selection Set name. If the device is wired, reference the tag as a string in `devices`. For an installed wiring device awaiting a Fusion placement, enter a device object with the full tag as `id` and the model tag as `model`. The wiring diagram takes the component name from the parts catalog. When that position is later added to the assembly, register the same tag in CAD and replace the wiring device object with its tag string. Existing connections keep their endpoints. [Body map](../hardware/cad/body-map.csv) · [Fusion lookup](../hardware/cad/tag-migration.md)
6. Run `just parts` and follow **Used in** from the catalog. Verify a CAD placement by highlighting its Selection Set. For a wiring-only placement, check the connection table against the documented device and its socket or leads. Link any standalone geometry to the model row.

## Replace a physical unit

An identical replacement at the same position keeps its placement tag. When an individual unit’s service history matters, keep the currently fitted serial number or local asset ID with its placement in the [as-built record](../machine/as-built.md). Record the installation date and the change from the old unit to the new one in a [dated modification](../machine/evidence/README.md). For a different model, include both placement tags.
