# frikkbot wiring connections

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="diagram-dark.svg">
  <img src="diagram.svg" alt="frikkbot wiring diagram showing devices, cables and terminal connections">
</picture>

Open the full-size SVG in [light](diagram.svg?raw=true) or [dark](diagram-dark.svg?raw=true).

In a browser, select an underlined device tag for its placement or a cable name for its part model. The [cable table](#cables) and [component interface table](#component-interfaces) carry the same links.

The diagram shows the configured wiring. Individual conductors run to their assigned terminals. Where only a plug is identified, the cable jacket ends at the plug.

[Schematic IDs for rear blade terminals](README.md#rear-terminal-labels) · [Connector views and wiring baseline](README.md#connector-views)

## Cables

Each row identifies a cable or a jacketed section. Individual conductor landings appear in the wire table.

| Cable | Endpoints | Jacket color | Part model | Notes |
| --- | --- | --- | --- | --- |
| CAM-PIGTAIL | See individual wire segments below | — | [WIR-HAR-001](../parts/catalog.md#wir-har-001) | U1–U4 connect to the USB plug. The outermost black wire at U5 is isolated. Its function is unknown. |
| CAM-USB-CABLE | See individual wire segments below | — | [WIR-HAR-001](../parts/catalog.md#wir-har-001) | USB-A host plug, shielded jacket marked 28AWG/2C+24AWG/2C. The host port is usb0 port 2 (Linux 1-2). |
| DELL-MAINS | JGY-360-12 12 V power supply (PWR-PSU-001-001)<br>Direct entry<br>↔<br>Dell 65 W USB-C GaN AC adapter (9430J) (PWR-SUP-001-001)<br>AC (C6 inlet) | — | [WIR-PWR-002](../parts/catalog.md#wir-pwr-002) | Three-core cord with an IEC 60320 C5 connector at the charger’s C6 inlet. |
| H-HOME-LEAD | Makerbase MKS Gen_L V1.0 motion controller (ELE-CTL-001-001)<br>Z_PLUS (Z+ endstop header)<br>↔<br>Lever home switch, 20 × 9.8 × 6 mm (SEN-LIM-001-001)<br>Direct entry | — | [WIR-HAR-003](../parts/catalog.md#wir-har-003) | — |
| H-MOTOR-LEAD | Makerbase MKS Gen_L V1.0 motion controller (ELE-CTL-001-001)<br>Z (Z motor · JM1_M5)<br>↔<br>FLSUN 42SHDC4047Z-23B stepper motor (ACT-STP-001-001)<br>lead (Motor plug) | — | [WIR-HAR-002](../parts/catalog.md#wir-har-002) | — |
| LIGHT-MAINS | 230 V AC wall supply (WALL)<br>B (AC outlet)<br>↔<br>Microscope ring light (ELE-LGT-001-001)<br>Direct entry | — | — | — |
| MACHINE-MAINS | 230 V AC wall supply (WALL)<br>A (AC outlet)<br>↔<br>AC-14 mains inlet (PWR-INL-001-001)<br>mains (Panel inlet) | — | [WIR-PWR-001](../parts/catalog.md#wir-pwr-001) | — |
| OAK-AUX-LEAD | Unidentified auxiliary power source (OAK-AUX-FEED)<br>Direct entry<br>↔<br>Luxonis OAK USB-C Y adapter (ELE-ADP-001-001)<br>AUX (Power · lightning symbol) | — | — | An additional power lead supplies the splitter. Its source is unknown. |
| OAK-CAMERA-LEAD | Luxonis OAK USB-C Y adapter (ELE-ADP-001-001)<br>Direct entry<br>↔<br>Luxonis OAK-D Pro autofocus, DM9098 enclosure (SEN-CAM-002-001)<br>USB (USB-C data and power) | — | — | The splitter’s fixed lead carries power and data to the camera through its USB-C plug. |
| PI-USB-C | Dell 65 W USB-C GaN AC adapter (9430J) (PWR-SUP-001-001)<br>out (USB-C output)<br>↔<br>Raspberry Pi 5, 8 GB (ELE-CMP-001-001)<br>USB_C (USB-C power) | — | — | — |
| R-HOME-LEAD | Makerbase MKS Gen_L V1.0 motion controller (ELE-CTL-001-001)<br>X_MINUS (X− endstop header)<br>↔<br>Lever home switch, 20 × 9.8 × 6 mm (SEN-LIM-001-002)<br>Direct entry | — | [WIR-HAR-003](../parts/catalog.md#wir-har-003) | — |
| R-MOTOR-LEAD | Makerbase MKS Gen_L V1.0 motion controller (ELE-CTL-001-001)<br>X (X motor · JM1_M3)<br>↔<br>FLSUN 42SHDC4047Z-23B stepper motor (ACT-STP-001-002)<br>lead (Motor plug) | — | [WIR-HAR-002](../parts/catalog.md#wir-har-002) | — |
| THETA-MOTOR-LEAD | Makerbase MKS Gen_L V1.0 motion controller (ELE-CTL-001-001)<br>E0 (E0 motor · JM1_M1)<br>↔<br>FLSUN 42SHDC4047Z-23B stepper motor (ACT-STP-001-003)<br>lead (Motor plug) | — | [WIR-HAR-002](../parts/catalog.md#wir-har-002) | — |
| USB-OAK | Raspberry Pi 5, 8 GB (ELE-CMP-001-001)<br>USB1_P1 (usb1 port 1 · blue USB-A (USB 3))<br>↔<br>Luxonis OAK USB-C Y adapter (ELE-ADP-001-001)<br>DATA (Data · USB symbol) | — | [WIR-USB-001](../parts/catalog.md#wir-usb-001) | Pi usb1 port 1 (Linux 3-1) to the data input on the camera’s Y adapter. |
| USB-serial | Raspberry Pi 5, 8 GB (ELE-CMP-001-001)<br>USB0_P1 (usb0 port 1 · blue USB-A (USB 3))<br>↔<br>Makerbase MKS Gen_L V1.0 motion controller (ELE-CTL-001-001)<br>USB (USB serial data) | — | [WIR-USB-002](../parts/catalog.md#wir-usb-002) | usb0 port 1 (Linux 1-1) to the controller USB-B receptacle. |

## Individual wire segments

| Wire | End A | End B | Cable | Core | Color | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| CAM-PIGTAIL-DM | Splice J-DM (Adapter splice · USB D−) | MakerBot Replicator Z18 camera, DMM-1118 V1.0 (SEN-CAM-001-001)<br>U2 (USB D−) | CAM-PIGTAIL | — | white | — |
| CAM-PIGTAIL-DP | Splice J-DP (Adapter splice · USB D+) | MakerBot Replicator Z18 camera, DMM-1118 V1.0 (SEN-CAM-001-001)<br>U3 (USB D+) | CAM-PIGTAIL | — | yellow | — |
| CAM-PIGTAIL-GND | Splice J-GND (Adapter splice · ground) | MakerBot Replicator Z18 camera, DMM-1118 V1.0 (SEN-CAM-001-001)<br>U4 (GND) | CAM-PIGTAIL | — | black | — |
| CAM-PIGTAIL-VBUS | Splice J-VBUS (Adapter splice · nominal +5 V) | MakerBot Replicator Z18 camera, DMM-1118 V1.0 (SEN-CAM-001-001)<br>U1 (nominal +5 V) | CAM-PIGTAIL | — | red | — |
| CAM-USB-DM | Raspberry Pi 5, 8 GB (ELE-CMP-001-001)<br>USB0_P2_2 (Pin 2 · D−) | Splice J-DM (Adapter splice · USB D−) | CAM-USB-CABLE | — | white | — |
| CAM-USB-DP | Raspberry Pi 5, 8 GB (ELE-CMP-001-001)<br>USB0_P2_3 (Pin 3 · D+) | Splice J-DP (Adapter splice · USB D+) | CAM-USB-CABLE | — | green | — |
| CAM-USB-GND | Raspberry Pi 5, 8 GB (ELE-CMP-001-001)<br>USB0_P2_4 (Pin 4 · GND) | Splice J-GND (Adapter splice · ground) | CAM-USB-CABLE | — | black | — |
| CAM-USB-VBUS | Raspberry Pi 5, 8 GB (ELE-CMP-001-001)<br>USB0_P2_1 (Pin 1 · VBUS) | Splice J-VBUS (Adapter splice · nominal +5 V) | CAM-USB-CABLE | — | orange | — |
| DELL-L | JGY-360-12 12 V power supply (PWR-PSU-001-001)<br>T9 (L) | Dell 65 W USB-C GaN AC adapter (9430J) (PWR-SUP-001-001)<br>L (Line) | DELL-MAINS | — | brown | — |
| DELL-N | JGY-360-12 12 V power supply (PWR-PSU-001-001)<br>T8 (N) | Dell 65 W USB-C GaN AC adapter (9430J) (PWR-SUP-001-001)<br>N (Neutral) | DELL-MAINS | — | blue | — |
| DELL-PE | JGY-360-12 12 V power supply (PWR-PSU-001-001)<br>T7 (Earth) | Dell 65 W USB-C GaN AC adapter (9430J) (PWR-SUP-001-001)<br>PE (Protective earth) | DELL-MAINS | — | green/yellow | — |
| H-HOME-GND | Makerbase MKS Gen_L V1.0 motion controller (ELE-CTL-001-001)<br>Z_PLUS_GND (Middle · GND) | Lever home switch, 20 × 9.8 × 6 mm (SEN-LIM-001-001)<br>hinge_end (C · common) | H-HOME-LEAD | — | black | — |
| H-HOME-SIGNAL | Makerbase MKS Gen_L V1.0 motion controller (ELE-CTL-001-001)<br>Z_PLUS_SIGNAL (Bottom · signal D19) | Lever home switch, 20 × 9.8 × 6 mm (SEN-LIM-001-001)<br>free_end (NC · normally closed) | H-HOME-LEAD | — | red | — |
| H-MOTOR-BLACK | Makerbase MKS Gen_L V1.0 motion controller (ELE-CTL-001-001)<br>Z_1B (Pin 1 · 1B) | FLSUN 42SHDC4047Z-23B stepper motor (ACT-STP-001-001)<br>P6 | H-MOTOR-LEAD | — | black | — |
| H-MOTOR-BLUE | Makerbase MKS Gen_L V1.0 motion controller (ELE-CTL-001-001)<br>Z_2B (Pin 4 · 2B) | FLSUN 42SHDC4047Z-23B stepper motor (ACT-STP-001-001)<br>P1 | H-MOTOR-LEAD | — | blue | — |
| H-MOTOR-GREEN | Makerbase MKS Gen_L V1.0 motion controller (ELE-CTL-001-001)<br>Z_1A (Pin 2 · 1A) | FLSUN 42SHDC4047Z-23B stepper motor (ACT-STP-001-001)<br>P4 | H-MOTOR-LEAD | — | green | — |
| H-MOTOR-RED | Makerbase MKS Gen_L V1.0 motion controller (ELE-CTL-001-001)<br>Z_2A (Pin 3 · 2A) | FLSUN 42SHDC4047Z-23B stepper motor (ACT-STP-001-001)<br>P3 | H-MOTOR-LEAD | — | red | — |
| INLET-SW-BLUE | AC-14 mains inlet (PWR-INL-001-001)<br>?1 | KCD4 mains rocker switch (ELE-SWI-001-001)<br>?1 | — | — | blue | — |
| INLET-SW-BROWN | AC-14 mains inlet (PWR-INL-001-001)<br>?2 | KCD4 mains rocker switch (ELE-SWI-001-001)<br>?2 | — | — | brown | — |
| PE-FRAME | Three-position feed-through terminal strip (ELE-TRM-001-001)<br>A3 | T2020-C support rail, 420 mm (STR-EXT-005-001)<br>PE (Bonding bolt) | — | — | green/yellow | Ring lug bolted to the horizontal 20 × 20 mm extrusion behind the power-button panel, on the deck side of the switch. |
| PE-INLET | AC-14 mains inlet (PWR-INL-001-001)<br>?3 | Three-position feed-through terminal strip (ELE-TRM-001-001)<br>A1 | — | — | green/yellow | — |
| PE-LINK-1 | Three-position feed-through terminal strip (ELE-TRM-001-001)<br>B1 | Three-position feed-through terminal strip (ELE-TRM-001-001)<br>B2 | — | — | — | Rear wire jumper. |
| PE-LINK-2 | Three-position feed-through terminal strip (ELE-TRM-001-001)<br>B2 | Three-position feed-through terminal strip (ELE-TRM-001-001)<br>B3 | — | — | — | Rear wire jumper. |
| PE-PSU | Three-position feed-through terminal strip (ELE-TRM-001-001)<br>A2 | JGY-360-12 12 V power supply (PWR-PSU-001-001)<br>T7 (Earth) | — | — | green/yellow | — |
| PSU-J12-BLACK | JGY-360-12 12 V power supply (PWR-PSU-001-001)<br>T4 (−V) | Makerbase MKS Gen_L V1.0 motion controller (ELE-CTL-001-001)<br>J12_NEG (J12 −) | — | — | black | — |
| PSU-J12-RED | JGY-360-12 12 V power supply (PWR-PSU-001-001)<br>T1 (+V) | Makerbase MKS Gen_L V1.0 motion controller (ELE-CTL-001-001)<br>J12_POS (J12 +) | — | — | red | — |
| R-HOME-GND | Makerbase MKS Gen_L V1.0 motion controller (ELE-CTL-001-001)<br>X_MINUS_GND (Middle · GND) | Lever home switch, 20 × 9.8 × 6 mm (SEN-LIM-001-002)<br>hinge_end (C · common) | R-HOME-LEAD | — | black | — |
| R-HOME-SIGNAL | Makerbase MKS Gen_L V1.0 motion controller (ELE-CTL-001-001)<br>X_MINUS_SIGNAL (Bottom · signal D3) | Lever home switch, 20 × 9.8 × 6 mm (SEN-LIM-001-002)<br>free_end (NC · normally closed) | R-HOME-LEAD | — | red | — |
| R-MOTOR-BLACK | Makerbase MKS Gen_L V1.0 motion controller (ELE-CTL-001-001)<br>X_1B (Pin 1 · 1B) | FLSUN 42SHDC4047Z-23B stepper motor (ACT-STP-001-002)<br>P6 | R-MOTOR-LEAD | — | black | — |
| R-MOTOR-BLUE | Makerbase MKS Gen_L V1.0 motion controller (ELE-CTL-001-001)<br>X_2B (Pin 4 · 2B) | FLSUN 42SHDC4047Z-23B stepper motor (ACT-STP-001-002)<br>P1 | R-MOTOR-LEAD | — | blue | — |
| R-MOTOR-GREEN | Makerbase MKS Gen_L V1.0 motion controller (ELE-CTL-001-001)<br>X_1A (Pin 2 · 1A) | FLSUN 42SHDC4047Z-23B stepper motor (ACT-STP-001-002)<br>P4 | R-MOTOR-LEAD | — | green | — |
| R-MOTOR-RED | Makerbase MKS Gen_L V1.0 motion controller (ELE-CTL-001-001)<br>X_2A (Pin 3 · 2A) | FLSUN 42SHDC4047Z-23B stepper motor (ACT-STP-001-002)<br>P3 | R-MOTOR-LEAD | — | red | — |
| SW-PSU-BLUE | KCD4 mains rocker switch (ELE-SWI-001-001)<br>?3 | JGY-360-12 12 V power supply (PWR-PSU-001-001)<br>T8 (N) | — | — | blue | — |
| SW-PSU-OTHER | KCD4 mains rocker switch (ELE-SWI-001-001)<br>?4 | JGY-360-12 12 V power supply (PWR-PSU-001-001)<br>T9 (L) | — | — | brown | — |
| THETA-MOTOR-BLACK | Makerbase MKS Gen_L V1.0 motion controller (ELE-CTL-001-001)<br>E0_1B (Pin 1 · 1B) | FLSUN 42SHDC4047Z-23B stepper motor (ACT-STP-001-003)<br>P6 | THETA-MOTOR-LEAD | — | black | — |
| THETA-MOTOR-BLUE | Makerbase MKS Gen_L V1.0 motion controller (ELE-CTL-001-001)<br>E0_2B (Pin 4 · 2B) | FLSUN 42SHDC4047Z-23B stepper motor (ACT-STP-001-003)<br>P1 | THETA-MOTOR-LEAD | — | blue | — |
| THETA-MOTOR-GREEN | Makerbase MKS Gen_L V1.0 motion controller (ELE-CTL-001-001)<br>E0_1A (Pin 2 · 1A) | FLSUN 42SHDC4047Z-23B stepper motor (ACT-STP-001-003)<br>P4 | THETA-MOTOR-LEAD | — | green | — |
| THETA-MOTOR-RED | Makerbase MKS Gen_L V1.0 motion controller (ELE-CTL-001-001)<br>E0_2A (Pin 3 · 2A) | FLSUN 42SHDC4047Z-23B stepper motor (ACT-STP-001-003)<br>P3 | THETA-MOTOR-LEAD | — | red | — |

## Plug-in modules

| Module and plug | Host socket | Notes |
| --- | --- | --- |
| Plug-in stepper-driver carrier (ELE-DRV-001-001)<br>pins (Carrier pins) | Makerbase MKS Gen_L V1.0 motion controller (ELE-CTL-001-001)<br>DRIVER_X (X plug-in driver socket) | — |
| Plug-in stepper-driver carrier (ELE-DRV-001-002)<br>pins (Carrier pins) | Makerbase MKS Gen_L V1.0 motion controller (ELE-CTL-001-001)<br>DRIVER_Y (Y plug-in driver socket) | — |
| Plug-in stepper-driver carrier (ELE-DRV-001-003)<br>pins (Carrier pins) | Makerbase MKS Gen_L V1.0 motion controller (ELE-CTL-001-001)<br>DRIVER_Z (Z plug-in driver socket) | — |
| Plug-in stepper-driver carrier (ELE-DRV-001-004)<br>pins (Carrier pins) | Makerbase MKS Gen_L V1.0 motion controller (ELE-CTL-001-001)<br>DRIVER_E0 (E0 plug-in driver socket) | — |

## Component interfaces

This inventory includes the documented ports and terminals on each device. The cable and wire tables above identify which connections have been recorded.

| Component | Ports and their contacts | Other terminals |
| --- | --- | --- |
| <a id="act-stp-001-001"></a>FLSUN 42SHDC4047Z-23B stepper motor ([ACT-STP-001-001](../parts/catalog.md#act-stp-001-001)) | lead (Motor plug) · Six-position motor plug — P1, P2, P3, P4, P5, P6 | — |
| <a id="act-stp-001-002"></a>FLSUN 42SHDC4047Z-23B stepper motor ([ACT-STP-001-002](../parts/catalog.md#act-stp-001-002)) | lead (Motor plug) · Six-position motor plug — P1, P2, P3, P4, P5, P6 | — |
| <a id="act-stp-001-003"></a>FLSUN 42SHDC4047Z-23B stepper motor ([ACT-STP-001-003](../parts/catalog.md#act-stp-001-003)) | lead (Motor plug) · Six-position motor plug — P1, P2, P3, P4, P5, P6 | — |
| <a id="ele-adp-001-001"></a>Luxonis OAK USB-C Y adapter ([ELE-ADP-001-001](../parts/catalog.md#ele-adp-001-001)) | DATA (Data · USB symbol) · USB Type-C receptacle<br>AUX (Power · lightning symbol) · USB Type-C receptacle | — |
| <a id="ele-cmp-001-001"></a>Raspberry Pi 5, 8 GB ([ELE-CMP-001-001](../parts/catalog.md#ele-cmp-001-001)) | USB0_P1 (usb0 port 1 · blue USB-A (USB 3)) · USB Type-A receptacle<br>USB0_P2 (usb0 port 2 · black USB-A (USB 2)) · USB Type-A receptacle — USB0_P2_1 (Pin 1 · VBUS), USB0_P2_2 (Pin 2 · D−), USB0_P2_3 (Pin 3 · D+), USB0_P2_4 (Pin 4 · GND)<br>USB1_P1 (usb1 port 1 · blue USB-A (USB 3)) · USB Type-A receptacle<br>USB1_P2 (usb1 port 2 · black USB-A (USB 2)) · USB Type-A receptacle<br>USB_C (USB-C power) · USB Type-C receptacle | — |
| <a id="ele-ctl-001-001"></a>Makerbase MKS Gen_L V1.0 motion controller ([ELE-CTL-001-001](../parts/catalog.md#ele-ctl-001-001)) | X_MINUS (X− endstop header) — X_MINUS_5V (Top · +5 V), X_MINUS_GND (Middle · GND), X_MINUS_SIGNAL (Bottom · signal D3)<br>Z_PLUS (Z+ endstop header) — Z_PLUS_5V (Top · +5 V), Z_PLUS_GND (Middle · GND), Z_PLUS_SIGNAL (Bottom · signal D19)<br>X (X motor · JM1_M3) — X_2B (Pin 4 · 2B), X_2A (Pin 3 · 2A), X_1A (Pin 2 · 1A), X_1B (Pin 1 · 1B)<br>Z (Z motor · JM1_M5) — Z_2B (Pin 4 · 2B), Z_2A (Pin 3 · 2A), Z_1A (Pin 2 · 1A), Z_1B (Pin 1 · 1B)<br>Y (Y motor socket)<br>E0 (E0 motor · JM1_M1) — E0_2B (Pin 4 · 2B), E0_2A (Pin 3 · 2A), E0_1A (Pin 2 · 1A), E0_1B (Pin 1 · 1B)<br>J14 (J14 auxiliary output)<br>DRIVER_X (X plug-in driver socket)<br>DRIVER_Y (Y plug-in driver socket)<br>DRIVER_Z (Z plug-in driver socket)<br>DRIVER_E0 (E0 plug-in driver socket)<br>DRIVER_E1 (E1 plug-in driver socket)<br>USB (USB serial data) · USB Type-B (full size) | J12_POS (J12 +)<br>J12_NEG (J12 −) |
| <a id="ele-drv-001-001"></a>Plug-in stepper-driver carrier ([ELE-DRV-001-001](../parts/catalog.md#ele-drv-001-001)) | pins (Carrier pins) | — |
| <a id="ele-drv-001-002"></a>Plug-in stepper-driver carrier ([ELE-DRV-001-002](../parts/catalog.md#ele-drv-001-002)) | pins (Carrier pins) | — |
| <a id="ele-drv-001-003"></a>Plug-in stepper-driver carrier ([ELE-DRV-001-003](../parts/catalog.md#ele-drv-001-003)) | pins (Carrier pins) | — |
| <a id="ele-drv-001-004"></a>Plug-in stepper-driver carrier ([ELE-DRV-001-004](../parts/catalog.md#ele-drv-001-004)) | pins (Carrier pins) | — |
| <a id="ele-lgt-001-001"></a>Microscope ring light ([ELE-LGT-001-001](../parts/catalog.md#ele-lgt-001-001)) | — | — |
| <a id="ele-lgt-002-001"></a>Line laser module ([ELE-LGT-002-001](../parts/catalog.md#ele-lgt-002-001)) | — | — |
| <a id="ele-swi-001-001"></a>KCD4 mains rocker switch ([ELE-SWI-001-001](../parts/catalog.md#ele-swi-001-001)) | — | ?1<br>?2<br>?3<br>?4 |
| <a id="ele-trm-001-001"></a>Three-position feed-through terminal strip ([ELE-TRM-001-001](../parts/catalog.md#ele-trm-001-001)) | — | A1 ↔ B1<br>A2 ↔ B2<br>A3 ↔ B3 |
| Unidentified auxiliary power source (OAK-AUX-FEED) | — | — |
| <a id="pwr-inl-001-001"></a>AC-14 mains inlet ([PWR-INL-001-001](../parts/catalog.md#pwr-inl-001-001)) | mains (Panel inlet) | ?1<br>?2<br>?3 |
| <a id="pwr-psu-001-001"></a>JGY-360-12 12 V power supply ([PWR-PSU-001-001](../parts/catalog.md#pwr-psu-001-001)) | — | T1 (+V)<br>T2 (+V)<br>T3 (+V)<br>T4 (−V)<br>T5 (−V)<br>T6 (−V)<br>T7 (Earth)<br>T8 (N)<br>T9 (L) |
| <a id="pwr-sup-001-001"></a>Dell 65 W USB-C GaN AC adapter (9430J) ([PWR-SUP-001-001](../parts/catalog.md#pwr-sup-001-001)) | AC (C6 inlet) · IEC 60320 C6 — L (Line), N (Neutral), PE (Protective earth)<br>out (USB-C output) | — |
| <a id="sen-cam-001-001"></a>MakerBot Replicator Z18 camera, DMM-1118 V1.0 ([SEN-CAM-001-001](../parts/catalog.md#sen-cam-001-001)) | camera-plug (MakerBot 5-pin plug) · Keyed five-position connector — U1 (nominal +5 V), U2 (USB D−), U3 (USB D+), U4 (GND), U5 (Function unknown) | — |
| <a id="sen-cam-002-001"></a>Luxonis OAK-D Pro autofocus, DM9098 enclosure ([SEN-CAM-002-001](../parts/catalog.md#sen-cam-002-001)) | USB (USB-C data and power) · USB Type-C | — |
| <a id="sen-lim-001-001"></a>Lever home switch, 20 × 9.8 × 6 mm ([SEN-LIM-001-001](../parts/catalog.md#sen-lim-001-001)) | — | hinge_end (C · common)<br>middle (NO · normally open)<br>free_end (NC · normally closed) |
| <a id="sen-lim-001-002"></a>Lever home switch, 20 × 9.8 × 6 mm ([SEN-LIM-001-002](../parts/catalog.md#sen-lim-001-002)) | — | hinge_end (C · common)<br>middle (NO · normally open)<br>free_end (NC · normally closed) |
| <a id="str-ext-005-001"></a>T2020-C support rail, 420 mm ([STR-EXT-005-001](../parts/catalog.md#str-ext-005-001)) | — | PE (Bonding bolt) |
| 230 V AC wall supply (WALL) | A (AC outlet)<br>B (AC outlet) | — |

Generated with `just wiring` from the [wiring record](wiring.json), [model interfaces](../parts/interfaces.json) and [part names](../parts/parts-list.csv).
