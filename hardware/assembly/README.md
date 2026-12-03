# Mechanical assembly overview

Open the [Fusion assembly](../cad/README.md) to see how the six modules fit together. Use the [parts catalog](../parts/catalog.md) for quantities and [print files](../parts/print-files/README.md) for printable models and recorded jobs. Search a full placement tag in Fusion’s Selection Sets to highlight that particular part.

| Module | Interface shown in the assembly | Parts and records |
| --- | --- | --- |
| Frame | Four continuous vertical posts carry the horizontal frame rails. The stationary plywood deck sits above the drive and electronics bay. | [Posts](../parts/catalog.md#str-ext-001) · [Rails](../parts/catalog.md#str-ext-002) |
| Platter | Under the deck, the belt drives the large printed pulley. The main bearing supports the platter and hub. | [Driven pulley](../parts/catalog.md#trn-pul-005) · [Bearing](../parts/catalog.md#trn-brg-002) · [Theta drive](../../machine/drives/theta.json) |
| Height axis | The carriage runs on the two salvaged guide rods. A belt and pulleys couple the stepper to the vertical lead screw. | [Lead screw](../parts/catalog.md#trn-scr-001) · [Guide carriage](../parts/catalog.md#trn-car-001) · [H drive](../../machine/drives/h.json) |
| Radial axis | The radial gantry mounts on the height carriage. The radial belt moves the rail and tool through the gantry. | [Gantry base](../parts/catalog.md#str-mnt-007) · [Belt](../parts/catalog.md#trn-blt-001) · [R drive](../../machine/drives/r.json) |
| Tool interface | The removable cartridge fits the receiver on the radial rail and clamps the tool handle. | [Receiver](../parts/catalog.md#tls-hld-003) · [Rounded cartridge](../parts/catalog.md#tls-hld-001) · [Fitted tool and offsets](../../machine/as-built.md) |
| Electronics | The motion controller and onboard computer mount on carriers. Use the wiring diagram to follow a motor, switch or camera connection. | [Motion controller](../parts/catalog.md#ele-ctl-001) · [Onboard computer](../parts/catalog.md#ele-cmp-001) · [Wiring diagram](../wiring/README.md) |
