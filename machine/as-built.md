# As-built state

## Baseline

This is the documented configuration of the lab frikkbot. The [CAD assembly](../hardware/cad/README.md) locates the tagged parts, and the [wiring diagram](../hardware/wiring/diagram.svg) shows their connections. A value described as nominal comes from the design. An unknown identifies a detail of the fitted hardware that the records do not establish.

| Assembly | Configuration on this build |
| --- | --- |
| Frame | An aluminium extrusion frame carries the stationary plywood deck. Three 20 × 20 mm profiles beneath it support the platter drive. Four 90° brackets secure a horizontal 20 × 20 mm camera rail between the upper left and right frame members. Some concealed corner joints and their fasteners are unidentified. |
| Height (H) | A FLSUN stepper on the controller’s Z motor socket drives the lead screw through two pulleys and a belt. The carriage runs on the salvaged MakerBot guides. Its upper home switch (`SEN-LIM-001-001`) connects to Z+. Two long bolts pass through the radial gantry into the carriage assembly. The fitted bolt lengths, pulley tooth counts and screw lead are unknown. [H drive](drives/h.json) |
| Radial (R) | The belt-driven radial rail rides on the height carriage. Its motor plugs into X. The outward home switch (`SEN-LIM-001-002`) plugs into X−. The rail’s nominal finished length is 420 mm. Its measured cut length and the fitted motor pulley’s tooth count are unknown. [R drive](drives/r.json) |
| Platter (theta) | The motor on E0 turns the plywood platter through a belt and a printed 160-tooth pulley. CAD specifies 20 teeth on the motor pulley. Its fitted tooth count and the installed belt marking are unknown. [Theta drive](drives/theta.json) |
| Tool interface | The documented setup uses the rounded ribbon cutter (`TLS-CUT-001-001`), clamped by its wooden handle in a removable cartridge that fits the receiver. The recorded tool offsets apply to this rounded head and the paper target on the platter. [Tool model](../hardware/parts/catalog.md#tls-cut-001) |
| Electronics | The JGY-360-12 supplies 12 V to the MKS Gen L v1.0 motion controller. The Dell 9430J USB-C adapter (`PWR-SUP-001-001`) powers the onboard computer (Raspberry Pi 5). The three-position protective-earth rack (`ELE-TRM-001-001`) joins the inlet, PSU and bonded frame rail. The Pi connects over USB to the controller and both cameras. The temporary microscope ring light (`ELE-LGT-001-001`) has its own mains feed. The rocker contact markings and driver ICs remain unidentified. [Connection tables](../hardware/wiring/connections.md) |

The MakerBot camera (`SEN-CAM-001-001`) points down from the CAM-M02 mount at the center of the upper camera rail (`STR-EXT-005-004`). The ring light is strapped to that rail around the camera, facing down. The OAK-D Pro corner mount (`STR-MNT-017-001`) has a drilled opening for its USB-C splitter. The 4 December trace identified the data branch at the Pi and the auxiliary branch at a white adapter plugged into the mains socket strip. A detachable USB-C to USB-C cable connects the adapter’s output to the splitter’s lightning-marked port. The white adapter’s model and output rating remain unread. [Camera connections](../hardware/wiring/connections.md#cables)

The [frame measurements](frame-measurements.json) give the axis scales and offsets for this setup. The recorded theta zero is valid only for its original controller reference. Use the [machine evidence log](evidence/README.md) to find subsequent modifications and corrections.

## Line laser

The laser projects a vertical line toward the tool head from the left side of the frame, viewed from the power-button panel. The 4 December inspection found a 500 mm rail with one end angle at each end (`STR-BRK-001-048` and `-050`). A bolt and washer on the side angle (`STR-BRK-001-052`) retain the brass barrel. The barrel measures Ø9 × 20 mm, with another 2 mm at the wire exit.

The [v43 CAD assembly](../hardware/cad/assembly-v43.json) represents the same rail (`STR-EXT-005-005`) at a nominal 420 mm with four end angles. It represents the [laser](../hardware/cad/placement-index.md#ele-lgt-002-001) with an approximate Ø12 × 35 mm cylinder. Its modeled aim is illustrative.

The onboard computer feeds the [Laser Power Switch](../hardware/wiring/connections.md#ele-swi-002-001), a Keyes MOS Module marked 140C07. The 4 December photos show two inline jumper connections and two heat-shrink splices between the computer and the switch. The switch connects to the laser through a white two-position plug. Its SIG/VCC/GND header is empty. The voltage at the laser and its rated output remain unverified. [Wire colors and terminal assignments](../hardware/wiring/README.md#connector-views)
