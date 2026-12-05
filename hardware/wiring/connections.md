# frikkbot wiring connections

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagram-dark.svg">
  <img src="diagram.svg" alt="frikkbot wiring diagram showing devices, cables and terminal connections">
</picture>

Open the full-size SVG in [light](diagram.svg?raw=true) or [dark](diagram-dark.svg?raw=true).

Click a device tag or an underlined cable name to open its parts catalog entry. To copy a tag, drag from its first character to its last and copy the selection. The [cable table](#cables) and [component interface table](#component-interfaces) carry the same links.

The diagram shows the configured wiring. Individual conductors run to their assigned terminals. Where only a plug is identified, the cable jacket ends at the plug.

[Schematic IDs for rear blade terminals](README.md#rear-terminal-labels) · [Connector views and wiring baseline](README.md#connector-views)

## Cables

Each row identifies a cable or a jacketed section. Individual conductor landings appear in the wire table.

| Cable ID | Type | Endpoints | Jacket color | Part model | Notes |
| --- | --- | --- | --- | --- | --- |
| CAM-PIGTAIL | 5-pin pigtail | See individual wire segments below | — | [WIR-HAR-001](../parts/catalog.md#wir-har-001) | U1–U4 connect to the USB plug. The outermost black wire at U5 is isolated. Its function is unknown. |
| CAM-USB-CABLE | USB 2.0 Type-A pigtail | See individual wire segments below | — | [WIR-HAR-001](../parts/catalog.md#wir-har-001) | USB-A host plug, shielded jacket marked 28AWG/2C+24AWG/2C. The host port is usb0 port 2 (Linux 1-2). |
| DELL-MAINS | IEC C5 cord | Power Supply (PWR-PSU-001-001)<br>Direct entry<br>↔<br>USB-C Power Adapter (PWR-SUP-001-001)<br>AC (C6 inlet) | — | [WIR-PWR-002](../parts/catalog.md#wir-pwr-002) | Three-core cord with an IEC 60320 C5 connector at the charger’s C6 inlet. |
| H-HOME-LEAD | 2-core lead | Motion Controller (ELE-CTL-001-001)<br>Z_PLUS (Z+ endstop header)<br>↔<br>Limit Switch H (SEN-LIM-001-001)<br>Direct entry | — | [WIR-HAR-003](../parts/catalog.md#wir-har-003) | — |
| H-MOTOR-LEAD | 4-core lead | Motion Controller (ELE-CTL-001-001)<br>Z (Z motor · JM1_M5)<br>↔<br>Stepper Motor H (ACT-STP-001-001)<br>lead (Motor plug) | — | [WIR-HAR-002](../parts/catalog.md#wir-har-002) | — |
| LIGHT-MAINS | Integral mains cord | 230 V AC wall supply (WALL)<br>B (AC outlet)<br>↔<br>Lights (ELE-LGT-001-001)<br>Direct entry | — | — | — |
| MACHINE-MAINS | IEC C13 cord | 230 V AC wall supply (WALL)<br>A (AC outlet)<br>↔<br>Mains Inlet (PWR-INL-001-001)<br>mains (Panel inlet) | — | [WIR-PWR-001](../parts/catalog.md#wir-pwr-001) | — |
| OAK-AUX-LEAD | USB Type-C to Type-C | Camera USB-C Power Adapter (PWR-SUP-002-001)<br>USB_C (USB-C output)<br>↔<br>USB-C Splitter (ELE-ADP-001-001)<br>AUX (Power · lightning symbol) | — | [WIR-USB-003](../parts/catalog.md#wir-usb-003) | Detachable USB-C to USB-C cable from the white mains adapter to the lightning-marked auxiliary input on the OAK splitter. |
| OAK-CAMERA-LEAD | Captive USB Type-C lead | USB-C Splitter (ELE-ADP-001-001)<br>Direct entry<br>↔<br>Depth Camera (SEN-CAM-002-001)<br>USB (USB-C data and power) | — | — | The splitter’s fixed lead carries power and data to the camera through its USB-C plug. |
| PI-USB-C | USB Type-C lead | USB-C Power Adapter (PWR-SUP-001-001)<br>out (USB-C output)<br>↔<br>Onboard Computer (ELE-CMP-001-001)<br>USB_C (USB-C power) | — | — | — |
| R-HOME-LEAD | 2-core lead | Motion Controller (ELE-CTL-001-001)<br>X_MINUS (X− endstop header)<br>↔<br>Limit Switch R (SEN-LIM-001-002)<br>Direct entry | — | [WIR-HAR-003](../parts/catalog.md#wir-har-003) | — |
| R-MOTOR-LEAD | 4-core lead | Motion Controller (ELE-CTL-001-001)<br>X (X motor · JM1_M3)<br>↔<br>Stepper Motor R (ACT-STP-001-002)<br>lead (Motor plug) | — | [WIR-HAR-002](../parts/catalog.md#wir-har-002) | — |
| THETA-MOTOR-LEAD | 4-core lead | Motion Controller (ELE-CTL-001-001)<br>E0 (E0 motor · JM1_M1)<br>↔<br>Stepper Motor Theta (ACT-STP-001-003)<br>lead (Motor plug) | — | [WIR-HAR-002](../parts/catalog.md#wir-har-002) | — |
| USB-OAK | USB Type-A to Type-C | Onboard Computer (ELE-CMP-001-001)<br>USB1_P1 (usb1 port 1 · blue USB-A (USB 3))<br>↔<br>USB-C Splitter (ELE-ADP-001-001)<br>DATA (Data · USB symbol) | — | [WIR-USB-001](../parts/catalog.md#wir-usb-001) | Pi usb1 port 1 (Linux 3-1) to the data input on the camera’s Y adapter. |
| USB-serial | USB Type-A to Type-B | Onboard Computer (ELE-CMP-001-001)<br>USB0_P1 (usb0 port 1 · blue USB-A (USB 3))<br>↔<br>Motion Controller (ELE-CTL-001-001)<br>USB (USB serial data) | — | [WIR-USB-002](../parts/catalog.md#wir-usb-002) | usb0 port 1 (Linux 1-1) to the controller USB-B receptacle. |

## Individual wire segments

| Wire | End A | End B | Cable | Core | Color | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| CAM-PIGTAIL-DM | Adapter splice · USB D− (J-DM) | Overhead Camera (SEN-CAM-001-001)<br>U2 (USB D−) | CAM-PIGTAIL | — | white | — |
| CAM-PIGTAIL-DP | Adapter splice · USB D+ (J-DP) | Overhead Camera (SEN-CAM-001-001)<br>U3 (USB D+) | CAM-PIGTAIL | — | yellow | — |
| CAM-PIGTAIL-GND | Adapter splice · ground (J-GND) | Overhead Camera (SEN-CAM-001-001)<br>U4 (GND) | CAM-PIGTAIL | — | black | — |
| CAM-PIGTAIL-VBUS | Adapter splice · nominal +5 V (J-VBUS) | Overhead Camera (SEN-CAM-001-001)<br>U1 (nominal +5 V) | CAM-PIGTAIL | — | red | — |
| CAM-USB-DM | Onboard Computer (ELE-CMP-001-001)<br>USB0_P2_2 (Pin 2 · D−) | Adapter splice · USB D− (J-DM) | CAM-USB-CABLE | — | white | — |
| CAM-USB-DP | Onboard Computer (ELE-CMP-001-001)<br>USB0_P2_3 (Pin 3 · D+) | Adapter splice · USB D+ (J-DP) | CAM-USB-CABLE | — | green | — |
| CAM-USB-GND | Onboard Computer (ELE-CMP-001-001)<br>USB0_P2_4 (Pin 4 · GND) | Adapter splice · ground (J-GND) | CAM-USB-CABLE | — | black | — |
| CAM-USB-VBUS | Onboard Computer (ELE-CMP-001-001)<br>USB0_P2_1 (Pin 1 · VBUS) | Adapter splice · nominal +5 V (J-VBUS) | CAM-USB-CABLE | — | orange | — |
| DELL-L | Power Supply (PWR-PSU-001-001)<br>T9 (L) | USB-C Power Adapter (PWR-SUP-001-001)<br>L (Line) | DELL-MAINS | — | brown | — |
| DELL-N | Power Supply (PWR-PSU-001-001)<br>T8 (N) | USB-C Power Adapter (PWR-SUP-001-001)<br>N (Neutral) | DELL-MAINS | — | blue | — |
| DELL-PE | Power Supply (PWR-PSU-001-001)<br>T7 (Earth) | USB-C Power Adapter (PWR-SUP-001-001)<br>PE (Protective earth) | DELL-MAINS | — | green/yellow | — |
| H-HOME-GND | Motion Controller (ELE-CTL-001-001)<br>Z_PLUS_GND (Middle · GND) | Limit Switch H (SEN-LIM-001-001)<br>hinge_end (C · common) | H-HOME-LEAD | — | black | — |
| H-HOME-SIGNAL | Motion Controller (ELE-CTL-001-001)<br>Z_PLUS_SIGNAL (Bottom · signal D19) | Limit Switch H (SEN-LIM-001-001)<br>free_end (NC · normally closed) | H-HOME-LEAD | — | red | — |
| H-MOTOR-BLACK | Motion Controller (ELE-CTL-001-001)<br>Z_1B (Pin 1 · 1B) | Stepper Motor H (ACT-STP-001-001)<br>P6 | H-MOTOR-LEAD | — | black | — |
| H-MOTOR-BLUE | Motion Controller (ELE-CTL-001-001)<br>Z_2B (Pin 4 · 2B) | Stepper Motor H (ACT-STP-001-001)<br>P1 | H-MOTOR-LEAD | — | blue | — |
| H-MOTOR-GREEN | Motion Controller (ELE-CTL-001-001)<br>Z_1A (Pin 2 · 1A) | Stepper Motor H (ACT-STP-001-001)<br>P4 | H-MOTOR-LEAD | — | green | — |
| H-MOTOR-RED | Motion Controller (ELE-CTL-001-001)<br>Z_2A (Pin 3 · 2A) | Stepper Motor H (ACT-STP-001-001)<br>P3 | H-MOTOR-LEAD | — | red | — |
| INLET-SW-BLUE | Mains Inlet (PWR-INL-001-001)<br>?1 | Power Switch (ELE-SWI-001-001)<br>?1 | — | — | blue | — |
| INLET-SW-BROWN | Mains Inlet (PWR-INL-001-001)<br>?2 | Power Switch (ELE-SWI-001-001)<br>?2 | — | — | brown | — |
| LASER-5V-EXTENSION | Inline jumper connection (JUMPER-5V) | Heat-shrink splice (SLEEVE-5V) | — | — | red | — |
| LASER-GND-EXTENSION | Inline jumper connection (JUMPER-GND) | Heat-shrink splice (SLEEVE-GND) | — | — | brown | — |
| LASER-MOS-T1 | Heat-shrink splice (SLEEVE-5V) | Laser Power Switch (ELE-SWI-002-001)<br>T1 | — | — | red | — |
| LASER-MOS-T2 | Heat-shrink splice (SLEEVE-GND) | Laser Power Switch (ELE-SWI-002-001)<br>T2 | — | — | black | — |
| LASER-MOS-T3 | Laser Power Switch (ELE-SWI-002-001)<br>T3 | Line Laser (ELE-LGT-002-001)<br>RED (Red lead to barrel) | — | — | orange | — |
| LASER-MOS-T4 | Laser Power Switch (ELE-SWI-002-001)<br>T4 | Line Laser (ELE-LGT-002-001)<br>BLACK (Black lead to barrel) | — | — | white | — |
| LASER-PI-5V | Onboard Computer (ELE-CMP-001-001)<br>J8_2 (Physical pin 2 · 5 V rail) | Inline jumper connection (JUMPER-5V) | — | — | teal | — |
| LASER-PI-GND | Onboard Computer (ELE-CMP-001-001)<br>J8_6 (Physical pin 6 · ground) | Inline jumper connection (JUMPER-GND) | — | — | brown | — |
| PE-FRAME | Earth Terminal Strip (ELE-TRM-001-001)<br>A3 | Bonded Frame Rail (STR-EXT-005-001)<br>PE (Bonding bolt) | — | — | green/yellow | Ring lug bolted to the horizontal 20 × 20 mm extrusion behind the power-button panel, on the deck side of the switch. |
| PE-INLET | Mains Inlet (PWR-INL-001-001)<br>?3 | Earth Terminal Strip (ELE-TRM-001-001)<br>A1 | — | — | green/yellow | — |
| PE-LINK-1 | Earth Terminal Strip (ELE-TRM-001-001)<br>B1 | Earth Terminal Strip (ELE-TRM-001-001)<br>B2 | — | — | green/yellow | Rear wire jumper. |
| PE-LINK-2 | Earth Terminal Strip (ELE-TRM-001-001)<br>B2 | Earth Terminal Strip (ELE-TRM-001-001)<br>B3 | — | — | green/yellow | Rear wire jumper. |
| PE-PSU | Earth Terminal Strip (ELE-TRM-001-001)<br>A2 | Power Supply (PWR-PSU-001-001)<br>T7 (Earth) | — | — | green/yellow | — |
| PSU-J12-BLACK | Power Supply (PWR-PSU-001-001)<br>T4 (−V) | Motion Controller (ELE-CTL-001-001)<br>J12_NEG (J12 −) | — | — | black | — |
| PSU-J12-RED | Power Supply (PWR-PSU-001-001)<br>T1 (+V) | Motion Controller (ELE-CTL-001-001)<br>J12_POS (J12 +) | — | — | red | — |
| R-HOME-GND | Motion Controller (ELE-CTL-001-001)<br>X_MINUS_GND (Middle · GND) | Limit Switch R (SEN-LIM-001-002)<br>hinge_end (C · common) | R-HOME-LEAD | — | black | — |
| R-HOME-SIGNAL | Motion Controller (ELE-CTL-001-001)<br>X_MINUS_SIGNAL (Bottom · signal D3) | Limit Switch R (SEN-LIM-001-002)<br>free_end (NC · normally closed) | R-HOME-LEAD | — | red | — |
| R-MOTOR-BLACK | Motion Controller (ELE-CTL-001-001)<br>X_1B (Pin 1 · 1B) | Stepper Motor R (ACT-STP-001-002)<br>P6 | R-MOTOR-LEAD | — | black | — |
| R-MOTOR-BLUE | Motion Controller (ELE-CTL-001-001)<br>X_2B (Pin 4 · 2B) | Stepper Motor R (ACT-STP-001-002)<br>P1 | R-MOTOR-LEAD | — | blue | — |
| R-MOTOR-GREEN | Motion Controller (ELE-CTL-001-001)<br>X_1A (Pin 2 · 1A) | Stepper Motor R (ACT-STP-001-002)<br>P4 | R-MOTOR-LEAD | — | green | — |
| R-MOTOR-RED | Motion Controller (ELE-CTL-001-001)<br>X_2A (Pin 3 · 2A) | Stepper Motor R (ACT-STP-001-002)<br>P3 | R-MOTOR-LEAD | — | red | — |
| SW-PSU-BLUE | Power Switch (ELE-SWI-001-001)<br>?3 | Power Supply (PWR-PSU-001-001)<br>T8 (N) | — | — | blue | — |
| SW-PSU-OTHER | Power Switch (ELE-SWI-001-001)<br>?4 | Power Supply (PWR-PSU-001-001)<br>T9 (L) | — | — | brown | — |
| THETA-MOTOR-BLACK | Motion Controller (ELE-CTL-001-001)<br>E0_1B (Pin 1 · 1B) | Stepper Motor Theta (ACT-STP-001-003)<br>P6 | THETA-MOTOR-LEAD | — | black | — |
| THETA-MOTOR-BLUE | Motion Controller (ELE-CTL-001-001)<br>E0_2B (Pin 4 · 2B) | Stepper Motor Theta (ACT-STP-001-003)<br>P1 | THETA-MOTOR-LEAD | — | blue | — |
| THETA-MOTOR-GREEN | Motion Controller (ELE-CTL-001-001)<br>E0_1A (Pin 2 · 1A) | Stepper Motor Theta (ACT-STP-001-003)<br>P4 | THETA-MOTOR-LEAD | — | green | — |
| THETA-MOTOR-RED | Motion Controller (ELE-CTL-001-001)<br>E0_2A (Pin 3 · 2A) | Stepper Motor Theta (ACT-STP-001-003)<br>P3 | THETA-MOTOR-LEAD | — | red | — |

## Plug-in modules

| Module and plug | Host socket | Notes |
| --- | --- | --- |
| Stepper Driver X (ELE-DRV-001-001)<br>pins (Carrier pins) | Motion Controller (ELE-CTL-001-001)<br>DRIVER_X (X plug-in driver socket) | — |
| Stepper Driver Y (ELE-DRV-001-002)<br>pins (Carrier pins) | Motion Controller (ELE-CTL-001-001)<br>DRIVER_Y (Y plug-in driver socket) | — |
| Stepper Driver Z (ELE-DRV-001-003)<br>pins (Carrier pins) | Motion Controller (ELE-CTL-001-001)<br>DRIVER_Z (Z plug-in driver socket) | — |
| Stepper Driver E0 (ELE-DRV-001-004)<br>pins (Carrier pins) | Motion Controller (ELE-CTL-001-001)<br>DRIVER_E0 (E0 plug-in driver socket) | — |
| Camera USB-C Power Adapter (PWR-SUP-002-001)<br>AC (Integral mains plug) | 230 V AC wall supply (WALL)<br>C (AC outlet) | The white camera adapter plugs directly into the mains strip. Its model and output rating have not been read. |

## Component interfaces

This inventory includes the documented ports and terminals on each device. The cable and wire tables above identify which connections have been recorded.

| Component | Ports and their contacts | Other terminals |
| --- | --- | --- |
| <a id="act-stp-001-001"></a>Stepper Motor H ([ACT-STP-001-001](../parts/catalog.md#act-stp-001)) | lead (Motor plug) · Six-position motor plug — P1, P2, P3, P4, P5, P6 | — |
| <a id="act-stp-001-002"></a>Stepper Motor R ([ACT-STP-001-002](../parts/catalog.md#act-stp-001)) | lead (Motor plug) · Six-position motor plug — P1, P2, P3, P4, P5, P6 | — |
| <a id="act-stp-001-003"></a>Stepper Motor Theta ([ACT-STP-001-003](../parts/catalog.md#act-stp-001)) | lead (Motor plug) · Six-position motor plug — P1, P2, P3, P4, P5, P6 | — |
| <a id="ele-adp-001-001"></a>USB-C Splitter ([ELE-ADP-001-001](../parts/catalog.md#ele-adp-001)) | DATA (Data · USB symbol) · USB Type-C receptacle<br>AUX (Power · lightning symbol) · USB Type-C receptacle | — |
| <a id="ele-cmp-001-001"></a>Onboard Computer ([ELE-CMP-001-001](../parts/catalog.md#ele-cmp-001)) | USB0_P1 (usb0 port 1 · blue USB-A (USB 3)) · USB Type-A receptacle<br>USB0_P2 (usb0 port 2 · black USB-A (USB 2)) · USB Type-A receptacle — USB0_P2_1 (Pin 1 · VBUS), USB0_P2_2 (Pin 2 · D−), USB0_P2_3 (Pin 3 · D+), USB0_P2_4 (Pin 4 · GND)<br>USB1_P1 (usb1 port 1 · blue USB-A (USB 3)) · USB Type-A receptacle<br>USB1_P2 (usb1 port 2 · black USB-A (USB 2)) · USB Type-A receptacle<br>USB_C (USB-C power) · USB Type-C receptacle<br>J8 (40-pin header) · 40-pin GPIO header — J8_2 (Physical pin 2 · 5 V rail), J8_6 (Physical pin 6 · ground) | — |
| <a id="ele-ctl-001-001"></a>Motion Controller ([ELE-CTL-001-001](../parts/catalog.md#ele-ctl-001)) | X_MINUS (X− endstop header) — X_MINUS_5V (Top · +5 V), X_MINUS_GND (Middle · GND), X_MINUS_SIGNAL (Bottom · signal D3)<br>Z_PLUS (Z+ endstop header) — Z_PLUS_5V (Top · +5 V), Z_PLUS_GND (Middle · GND), Z_PLUS_SIGNAL (Bottom · signal D19)<br>X (X motor · JM1_M3) — X_2B (Pin 4 · 2B), X_2A (Pin 3 · 2A), X_1A (Pin 2 · 1A), X_1B (Pin 1 · 1B)<br>Z (Z motor · JM1_M5) — Z_2B (Pin 4 · 2B), Z_2A (Pin 3 · 2A), Z_1A (Pin 2 · 1A), Z_1B (Pin 1 · 1B)<br>Y (Y motor socket)<br>E0 (E0 motor · JM1_M1) — E0_2B (Pin 4 · 2B), E0_2A (Pin 3 · 2A), E0_1A (Pin 2 · 1A), E0_1B (Pin 1 · 1B)<br>J14 (J14 auxiliary output)<br>DRIVER_X (X plug-in driver socket)<br>DRIVER_Y (Y plug-in driver socket)<br>DRIVER_Z (Z plug-in driver socket)<br>DRIVER_E0 (E0 plug-in driver socket)<br>DRIVER_E1 (E1 plug-in driver socket)<br>USB (USB serial data) · USB Type-B (full size) | J12_POS (J12 +)<br>J12_NEG (J12 −) |
| <a id="ele-drv-001-001"></a>Stepper Driver X ([ELE-DRV-001-001](../parts/catalog.md#ele-drv-001)) | pins (Carrier pins) | — |
| <a id="ele-drv-001-002"></a>Stepper Driver Y ([ELE-DRV-001-002](../parts/catalog.md#ele-drv-001)) | pins (Carrier pins) | — |
| <a id="ele-drv-001-003"></a>Stepper Driver Z ([ELE-DRV-001-003](../parts/catalog.md#ele-drv-001)) | pins (Carrier pins) | — |
| <a id="ele-drv-001-004"></a>Stepper Driver E0 ([ELE-DRV-001-004](../parts/catalog.md#ele-drv-001)) | pins (Carrier pins) | — |
| <a id="ele-lgt-001-001"></a>Lights ([ELE-LGT-001-001](../parts/catalog.md#ele-lgt-001)) | — | — |
| <a id="ele-lgt-002-001"></a>Line Laser ([ELE-LGT-002-001](../parts/catalog.md#ele-lgt-002)) | lead (White two-position connector) · Two-position inline connector — RED (Red lead to barrel), BLACK (Black lead to barrel) | — |
| <a id="ele-swi-001-001"></a>Power Switch ([ELE-SWI-001-001](../parts/catalog.md#ele-swi-001)) | — | ?1<br>?2<br>?3<br>?4 |
| <a id="ele-swi-002-001"></a>Laser Power Switch ([ELE-SWI-002-001](../parts/catalog.md#ele-swi-002)) | CONTROL (SIG / VCC / GND) · Three-pin header — SIG, VCC, GND | T1<br>T2<br>T3<br>T4 |
| <a id="ele-trm-001-001"></a>Earth Terminal Strip ([ELE-TRM-001-001](../parts/catalog.md#ele-trm-001)) | — | A1 ↔ B1<br>A2 ↔ B2<br>A3 ↔ B3 |
| <a id="pwr-inl-001-001"></a>Mains Inlet ([PWR-INL-001-001](../parts/catalog.md#pwr-inl-001)) | mains (Panel inlet) | ?1<br>?2<br>?3 |
| <a id="pwr-psu-001-001"></a>Power Supply ([PWR-PSU-001-001](../parts/catalog.md#pwr-psu-001)) | — | T1 (+V)<br>T2 (+V)<br>T3 (+V)<br>T4 (−V)<br>T5 (−V)<br>T6 (−V)<br>T7 (Earth)<br>T8 (N)<br>T9 (L) |
| <a id="pwr-sup-001-001"></a>USB-C Power Adapter ([PWR-SUP-001-001](../parts/catalog.md#pwr-sup-001)) | AC (C6 inlet) · IEC 60320 C6 — L (Line), N (Neutral), PE (Protective earth)<br>out (USB-C output) | — |
| <a id="pwr-sup-002-001"></a>Camera USB-C Power Adapter ([PWR-SUP-002-001](../parts/catalog.md#pwr-sup-002)) | AC (Integral mains plug)<br>USB_C (USB-C output) · USB Type-C receptacle | — |
| <a id="sen-cam-001-001"></a>Overhead Camera ([SEN-CAM-001-001](../parts/catalog.md#sen-cam-001)) | camera-plug (MakerBot 5-pin plug) · Keyed five-position connector — U1 (nominal +5 V), U2 (USB D−), U3 (USB D+), U4 (GND), U5 (Function unknown) | — |
| <a id="sen-cam-002-001"></a>Depth Camera ([SEN-CAM-002-001](../parts/catalog.md#sen-cam-002)) | USB (USB-C data and power) · USB Type-C | — |
| <a id="sen-lim-001-001"></a>Limit Switch H ([SEN-LIM-001-001](../parts/catalog.md#sen-lim-001)) | — | hinge_end (C · common)<br>middle (NO · normally open)<br>free_end (NC · normally closed) |
| <a id="sen-lim-001-002"></a>Limit Switch R ([SEN-LIM-001-002](../parts/catalog.md#sen-lim-001)) | — | hinge_end (C · common)<br>middle (NO · normally open)<br>free_end (NC · normally closed) |
| <a id="str-ext-005-001"></a>Bonded Frame Rail ([STR-EXT-005-001](../parts/catalog.md#str-ext-005)) | — | PE (Bonding bolt) |
| 230 V AC wall supply (WALL) | A (AC outlet)<br>B (AC outlet)<br>C (AC outlet) | — |

Generated with `just wiring` from the [wiring record](wiring.json), [model interfaces](../parts/interfaces.json) and [part names](../parts/parts-list.csv).
