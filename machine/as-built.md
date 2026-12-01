# As-built state

## Baseline

This is the documented configuration of the lab frikkbot. The [CAD assembly](../hardware/cad/README.md) locates the tagged parts, and the [wiring diagram](../hardware/wiring/diagram.svg) shows their connections. A value described as nominal comes from the design. An unknown identifies a detail of the fitted hardware that the records do not establish.

| Assembly | Configuration on this build |
| --- | --- |
| Frame | An aluminium extrusion frame carries the stationary plywood deck. Three 20 × 20 mm profiles beneath it support the platter drive. Some concealed corner joints and their fasteners are unidentified. |
| Height (H) | A FLSUN stepper on the controller’s Z motor socket drives the lead screw through two pulleys and a belt. The carriage runs on the salvaged MakerBot guides. Its upper home switch (`SEN-LIM-001-001`) connects to Z+. The installed pulley tooth counts, screw lead and gantry attachment revision are unknown. [H drive](drives/h.json) |
| Radial (R) | The belt-driven radial rail rides on the height carriage. Its motor plugs into X. The outward home switch (`SEN-LIM-001-002`) plugs into X−. The rail’s nominal finished length is 420 mm. Its measured cut length and the fitted motor pulley’s tooth count are unknown. [R drive](drives/r.json) |
| Platter (theta) | The motor on E0 turns the plywood platter through a belt and a printed 160-tooth pulley. CAD specifies 20 teeth on the motor pulley. Its fitted tooth count and the installed belt marking are unknown. [Theta drive](drives/theta.json) |
| Tool interface | The documented setup uses the rounded ribbon cutter (`TLS-CUT-001-001`), clamped by its wooden handle in a removable cartridge that fits the receiver. The recorded tool offsets apply to this rounded head and the paper target on the platter. [Tool model](../hardware/parts/catalog.md#tls-cut-001) |
| Electronics | The JGY-360-12 supplies 12 V to the MKS Gen L v1.0 motion controller. The Dell 9430J USB-C adapter (`PWR-SUP-001-001`) powers the Raspberry Pi 5. The three-position protective-earth rack (`ELE-TRM-001-001`) joins the inlet, PSU and bonded frame rail. The Pi connects over USB to the controller, MakerBot camera and OAK-D. The work light (`ELE-LGT-001-001`) has its own mains feed. The rocker contact markings and driver ICs remain unidentified. [Connection tables](../hardware/wiring/connections.md) |

The [frame measurements](frame-measurements.json) give the axis scales and offsets for this setup. The recorded theta zero is valid only for its original controller reference. Use the [machine evidence log](evidence/README.md) to find subsequent modifications and corrections.
