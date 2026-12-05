# frikkbot wiring architecture

The wiring record defines the configured endpoints for this build. The diagram and the endpoint columns in the connection tables show those assignments. Inspection status is recorded separately from the terminal labels. [Wiring record](../hardware/wiring/wiring.json) · [Diagram and connection tables](../hardware/wiring/connections.md)

| File | What belongs here |
| --- | --- |
| [Parts catalog source](../hardware/parts/parts-list.csv) | The `part` field identifies the exact product or part model. Click a device tag in the diagram to open its catalog entry. |
| [Model interfaces](../hardware/parts/interfaces.json) | Reusable terminal IDs, printed contact labels, ports, viewing direction and supplier pinouts. |
| [Wiring record](../hardware/wiring/wiring.json) | Installed device IDs and their short functional names in `device_labels`, plug-in modules, power boundaries, cable jackets, conductors, splices and their configured endpoints. |
| [Connection tables](../hardware/wiring/connections.md) and [diagram](../hardware/wiring/diagram.svg) | Generated views of the wiring and device interfaces. |
| [Machine evidence](../machine/evidence/README.md) | Dated records for modifications or corrections after the baseline is established. Each record identifies the affected tags or connection IDs. |

## Example · radial home switch

`R-HOME-LEAD` joins the controller’s X− header to the radial switch, `SEN-LIM-001-002`. The black wire joins GND to the switch’s C lug. The red wire joins D3 to NC. The switch's three lug IDs and their markings are defined once for the model. Each installed lead has its own endpoints and notes. The [Marlin patch](../firmware/patches/marlin.patch) assigns this physical header to the logical X-max input.

## Cable endpoints

The Dell cord connects the PSU screws to the charger’s C6 inlet through a C5 plug. The conductor records specify brown from T9 to L, blue from T8 to N, and green/yellow from T7 to PE.

When only a connector is specified, the drawing shows the cable jacket ending at that connector. A direct attachment, such as the light’s integral cord, names the component alone. For a loose wire reaching one of several screws, `possible_terminals` lists the candidates and the drawing marks the unresolved landing. [Wiring Atlas cable endings](https://github.com/VictorJohansen/wiring-atlas-python/blob/v0.6.4/docs/layout.md#cable-endings)

A wire with an assigned screw goes directly to that screw in both views. For example, the black controller return is assigned to T4 (−V). The same wire appears at T4 in the conductor table.

## Diagram labels

Each cable has a stable record ID. Its optional `type` describes the physical lead using its known connectors or construction, such as `USB Type-A to Type-B` or `4-core lead`. The same type can appear on several cables. Include a USB version only when documented for that cable. A cable with no recorded type is labeled `Cable`. The endpoints show what the cable connects. [USB-IF connector terminology](https://www.usb.org/usb-type-cr-cable-and-connector-specification)

Wire labels show only recorded insulation colors in order, such as `green/yellow`. A wire with no recorded color is drawn without a text label. A splice is drawn as a sleeve without a text label. Use the connection tables to look up individual records by ID.

The [wiring guide](../hardware/wiring/README.md#add-an-interface-or-connection) explains how to register a new part, change a connection and regenerate the outputs. Firmware configuration is maintained separately. When a controller input changes, review the matching firmware pin assignment.
