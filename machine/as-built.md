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

The MakerBot camera (`SEN-CAM-001-001`) points down from the CAM-M02 mount at the center of the upper camera rail (`STR-EXT-005-004`). The ring light is strapped to that rail around the camera, facing down. The OAK-D Pro corner mount (`STR-MNT-017-001`) has a drilled opening for its USB-C splitter. The splitter takes data from the Pi and additional power from a lead whose source is unidentified. [Camera connections](../hardware/wiring/connections.md#cables)

The [frame measurements](frame-measurements.json) give the axis scales and offsets for this setup. The recorded theta zero is valid only for its original controller reference. Use the [machine evidence log](evidence/README.md) to find subsequent modifications and corrections.

## Line laser

Viewed from the power-button panel, the vertical 20 × 20 mm extrusion is centered on the left side of the frame. It spans the upper and lower horizontal members and uses four 90° end brackets arranged like those on the MakerBot camera rail. A fifth 90° bracket holds the laser near the middle of the rail. The laser points toward the tool head and projects a vertical line on the workpiece. Its power source and connector are unknown.

The [v43 CAD assembly](../hardware/cad/assembly-v43.json) locates the rail as `STR-EXT-005-005`, the four end angles as `STR-BRK-001-048` through `STR-BRK-001-051`, the side angle as `STR-BRK-001-052`, and the installed laser as [`ELE-LGT-002-001`](../hardware/cad/placement-index.md#ele-lgt-002-001). The 420 mm rail length follows the nominal frame gap, not a measurement of the fitted rail. The angles use representative A1001 geometry. The laser is an explicitly approximate Ø12 × 35 mm envelope, aimed toward the rounded cutting loop in its saved pose. Its actual size, mounting height, bracket pose, retention and optical aim still require a lab check. The [catalog](../hardware/parts/catalog.md#ele-lgt-002) records these limits; no supply connection has been inferred.
