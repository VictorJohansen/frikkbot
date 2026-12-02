# Print files

The CAD STL follows the assembly orientation. The print STL is the archived input mesh for the named revision, in its recorded orientation. The [parts list](../catalog.md) gives the quantity per build. An original plate may include extra copies or parts from other revisions.

The [print manifest](print-index.json) records the model revisions, plate quantities, printer settings, historical mesh paths and SHA-256 checksums. Published geometry is listed in [builder downloads](../downloads/README.md).

## Assembly printables

| Model | Geometry | Plate or job | Revision |
| --- | --- | --- | --- |
| <a id="model-str-cap-001"></a>[`STR-CAP-001`](../catalog.md#str-cap-001) EC-P01 reinforced 40 × 40 end cap | [CAD STL](../downloads/print/STR-CAP-001.stl) · [Print STL · EC-P01](meshes/EC-P01-reinforced-PETG-face-down.stl) | [sep24](#plate-sep24) | Reinforced 40 × 40 mm frame cap. |
| <a id="model-str-cap-002"></a>[`STR-CAP-002`](../catalog.md#str-cap-002) EC-P02 reinforced 20 × 40 end cap | [CAD STL](../downloads/print/STR-CAP-002.stl) · [Print STL · EC-P02](meshes/EC-P02.stl) | — | 20 × 40 mm crossrail cap. An exact sliced job for this mesh has yet to be identified. |
| <a id="model-str-grd-001"></a>[`STR-GRD-001`](../catalog.md#str-grd-001) Removable platter splash skirt | [CAD STL](../downloads/print/STR-GRD-001.stl) · [Print STL · ROT-S17](meshes/ROT-S17-splash-skirt-print.stl) | [sept-plate-03](#plate-sept-plate-03) | Rotating splash skirt from the completed five-part plate. The optional stationary belt guard is separate. |
| <a id="model-str-mnt-001"></a>[`STR-MNT-001`](../catalog.md#str-mnt-001) HR5-T13 H upper guide and switch mount | [CAD STL](../downloads/print/STR-MNT-001.stl) · [Print STL · HR5-T13](meshes/HR5-T13-v15-M2x20-top-down.stl) | [oct11b](#plate-oct11b) | Upper guide for M2 × 20 fixings and 140 mm rod spacing. |
| <a id="model-str-mnt-002"></a>[`STR-MNT-002`](../catalog.md#str-mnt-002) HR5-C lower bridge cradle | [CAD STL](../downloads/print/STR-MNT-002.stl) · [Print STL · HR5-C](meshes/HR5-C.stl) | [oct09](#plate-oct09) | H v11 switch saddle. Fitted revision unknown. |
| <a id="model-str-mnt-003"></a>[`STR-MNT-003`](../catalog.md#str-mnt-003) HR5-D upper saddle and home cam | [CAD STL](../downloads/print/STR-MNT-003.stl) · [Print STL · HR5-D](meshes/HR5-D.stl) | [oct09](#plate-oct09) | The tagged assembly matches H v11. A later H cam revision exists; the fitted revision is unknown. |
| <a id="model-str-mnt-004"></a>[`STR-MNT-004`](../catalog.md#str-mnt-004) HR5-B far bridge cheek | [CAD STL](../downloads/print/STR-MNT-004.stl) · [Print STL · HR5-B](meshes/HR5-B.stl) | [oct08](#plate-oct08) | Far cheek of the H bridge. |
| <a id="model-str-mnt-005"></a>[`STR-MNT-005`](../catalog.md#str-mnt-005) HR5-A near bridge cheek with long-bolt cap | [CAD STL](../downloads/print/STR-MNT-005.stl) · [Print STL · HR5-A](meshes/HR5-A.stl) | [oct08](#plate-oct08) | The assembly uses the solid-cap H v11 shape. The ribbed cheek and the later underside relief are different revisions. |
| <a id="model-str-mnt-006"></a>[`STR-MNT-006`](../catalog.md#str-mnt-006) HR5 H fixed chain mount | [CAD STL](../downloads/print/STR-MNT-006.stl) · [Print STL · HR5-CC](meshes/HR5-CC.stl) | [oct09](#plate-oct09) | Fixed chain mount for H. Fitted revision unknown. |
| <a id="model-str-mnt-007"></a>[`STR-MNT-007`](../catalog.md#str-mnt-007) R-P01 gantry base | Archive record | [Editable project](#project-p1s-0.4-support-free-candidates) | The assembly matches the Leondex P01 geometry. The separate R v10 base adds front fixing holes. |
| <a id="model-str-mnt-008"></a>[`STR-MNT-008`](../catalog.md#str-mnt-008) R-P02 passive gantry side | Archive record | [Editable project](#project-p1s-0.4-support-free-candidates) | Upstream Leondex r2 geometry. See the sampled mesh comparison for the reviewed assembly in the JSON index. |
| <a id="model-str-mnt-009"></a>[`STR-MNT-009`](../catalog.md#str-mnt-009) R-P03 motor and idler gantry side | Archive record | [Editable project](#project-p1s-0.4-supported-structure) | Both the current tagged STL and the Leondex project use millimetres. |
| <a id="model-str-mnt-010"></a>[`STR-MNT-010`](../catalog.md#str-mnt-010) R-P04 stationary four-hole adapter | Archive record | [Editable project](#project-p1s-0.4-support-free-candidates) | Upstream Leondex r2 geometry. See the sampled mesh comparison for the reviewed assembly in the JSON index. |
| <a id="model-str-mnt-011"></a>[`STR-MNT-011`](../catalog.md#str-mnt-011) R-P06 upper belt anchor | Archive record | [Editable project](#project-p1s-0.4-support-free-candidates) | Upstream Leondex r2 geometry. See the sampled mesh comparison for the reviewed assembly in the JSON index. |
| <a id="model-str-mnt-012"></a>[`STR-MNT-012`](../catalog.md#str-mnt-012) R-P08 upper toothed belt cap | Archive record | [Editable project](#project-p1s-0.2-toothed-caps) | Upper cap only. The lower cap has different geometry and a separate model tag. |
| <a id="model-str-mnt-013"></a>[`STR-MNT-013`](../catalog.md#str-mnt-013) R-P10 radial home trigger | [CAD STL](../downloads/print/STR-MNT-013.stl) · [Print STL · R-P10](meshes/R-P10-single-bolt-Rv10-PLA-bed.stl) | [oct11a](#plate-oct11a) | R v10 single-bolt trigger. Its original plate also contains a different revision of the H cheek. |
| <a id="model-str-mnt-015"></a>[`STR-MNT-015`](../catalog.md#str-mnt-015) UD-M removable MKS controller carrier | [CAD STL](../downloads/print/STR-MNT-015.stl) · [Print STL · UD-M-MKS](meshes/UD-M-MKS-print.stl) | [sep26](#plate-sep26) | Electronics v3 ordinary-nut carrier for the MKS PCB. The PCB is a separate purchased part. |
| <a id="model-str-mnt-016"></a>[`STR-MNT-016`](../catalog.md#str-mnt-016) UD-M removable Raspberry Pi carrier | [CAD STL](../downloads/print/STR-MNT-016.stl) · [Print STL · UD-M-Pi](meshes/UD-M-Pi-print.stl) | [sep26](#plate-sep26) | Electronics v3 ordinary-nut carrier for the host. The Pi is a separate purchased part. |
| <a id="model-str-mnt-017"></a>[`STR-MNT-017`](../catalog.md#str-mnt-017) CAM-M01 OAK-D Pro corner mount | [CAD STL](../downloads/print/STR-MNT-017.stl) · [Print STL · CAM-M01](meshes/CAM-M01-print.stl) | [oct11b](#plate-oct11b) | Stock v3 geometry was printed and the fitted part subsequently drilled. See the [splitter-fit candidate](../../cad/candidates/README.md) for the proposed opening. |
| <a id="model-str-mnt-018"></a>[`STR-MNT-018`](../catalog.md#str-mnt-018) R-P08 lower toothed belt cap | Archive record | [Editable project](#project-p1s-0.2-toothed-caps) | Lower cap only. The upper cap has different geometry and a separate model tag. |
| <a id="model-str-mnt-021"></a>[`STR-MNT-021`](../catalog.md#str-mnt-021) CAM-M02 MakerBot camera rail adapter | [CAD STL](../downloads/print/STR-MNT-021.stl) | — | V2 source-local adapter geometry with extended connector clearance, mounted upside down in the assembly. V1 was bench-fitted. The fitted revision is open. |
| <a id="model-str-pad-001"></a>[`STR-PAD-001`](../catalog.md#str-pad-001) Theta deck flat ledge pad | [CAD STL](../downloads/print/STR-PAD-001.stl) · [Print STL · ROT-P17](meshes/ROT-P17-ledge-pad-print.stl) | [sept-plate-01](#plate-sept-plate-01) | Six copies of the same ledge-pad STL are identified on the original H/rotary plate. |
| <a id="model-str-pnl-001"></a>[`STR-PNL-001`](../catalog.md#str-pnl-001) UD-P1 power controls panel | [CAD STL](../downloads/print/STR-PNL-001.stl) · [Print STL · UD-P1](meshes/UD-P1-power-controls-front-down.stl) | [sept-plate-05](#plate-sept-plate-05) | Power-controls cover printed with the physically selected switch and inlet cutouts. |
| <a id="model-str-pnl-002"></a>[`STR-PNL-002`](../catalog.md#str-pnl-002) UD-P2 / UD-P3 interchangeable blank panel | [CAD STL](../downloads/print/STR-PNL-002.stl) · [Print STL · UD-P2-P3](meshes/UD-P2-blank-front-down.stl) | [sept-plate-06](#plate-sept-plate-06) · [sept-plate-07](#plate-sept-plate-07) | P2 and P3 use byte-identical archived blank-cover meshes. The original P2 slice was reused for P3. |
| <a id="model-tls-hld-001"></a>[`TLS-HLD-001`](../catalog.md#tls-hld-001) CUT-R rounded cartridge holder r5 | [CAD STL](../downloads/print/TLS-HLD-001.stl) · [Print STL · CUT-R-main](meshes/CUT-R-main-r5-NFC-face-down.stl) | [oct18r](#plate-oct18r) | Rounded tool holder r5. The fitted bore was filed after printing. |
| <a id="model-tls-hld-002"></a>[`TLS-HLD-002`](../catalog.md#tls-hld-002) CUT-R rounded cartridge clamp cap r5 | [CAD STL](../downloads/print/TLS-HLD-002.stl) · [Print STL · CUT-R-cap](meshes/CUT-R-cap-r5-Z-down.stl) | [oct18r](#plate-oct18r) | Side cap for the rounded r5 holder. |
| <a id="model-tls-hld-003"></a>[`TLS-HLD-003`](../catalog.md#tls-hld-003) CUT-001 shared cartridge receiver | [CAD STL](../downloads/print/TLS-HLD-003.stl) · [Print STL · CUT-receiver](meshes/CUT-receiver-r5-Z-down.stl) | [oct18r](#plate-oct18r) | M5 receiver for the rounded r5 holder. |
| <a id="model-trn-hou-001"></a>[`TRN-HOU-001`](../catalog.md#trn-hou-001) Theta main bearing housing | [CAD STL](../downloads/print/TRN-HOU-001.stl) · [Print STL · ROT-housing](meshes/bearing-housing.stl) | [sept-plate-02](#plate-sept-plate-02) | Bearing housing from the completed rotary plate. |
| <a id="model-trn-hub-001"></a>[`TRN-HUB-001`](../catalog.md#trn-hub-001) Theta upper hub and platter flange | [CAD STL](../downloads/print/TRN-HUB-001.stl) · [Print STL · ROT-U17](meshes/ROT-U17-upper-hub-print.stl) | [sept-plate-02](#plate-sept-plate-02) | Upper keyed hub from the completed rotary plate. |
| <a id="model-trn-hub-002"></a>[`TRN-HUB-002`](../catalog.md#trn-hub-002) Theta lower keyed hub and inner retainer | [CAD STL](../downloads/print/TRN-HUB-002.stl) · [Print STL · ROT-lower-hub](meshes/lower-keyed-hub.stl) | [sept-plate-02](#plate-sept-plate-02) | Lower keyed hub from the completed rotary plate. |
| <a id="model-trn-pul-005"></a>[`TRN-PUL-005`](../catalog.md#trn-pul-005) Theta driven 160T GT2 platter pulley | Archive record | [sept-plate-02](#plate-sept-plate-02) | Recorded 160-tooth printed pulley for the platter. Drive ratio depends separately on the motor pulley. |
| <a id="model-trn-ret-001"></a>[`TRN-RET-001`](../catalog.md#trn-ret-001) Theta bearing outer race retainer | [CAD STL](../downloads/print/TRN-RET-001.stl) · [Print STL · ROT-outer-cap](meshes/outer-race-cap.stl) | [sept-plate-03](#plate-sept-plate-03) | Outer race cap from the completed five-part plate. |

## Options and other catalogued designs

| Model | Geometry | Plate or job | Revision |
| --- | --- | --- | --- |
| <a id="model-str-grd-002"></a>[`STR-GRD-002`](../catalog.md#str-grd-002) ROT-G17 optional belt guard | Archive record | — | Optional belt guard. Retained STL, no confirmed printed installation. |
| <a id="model-str-mnt-014"></a>[`STR-MNT-014`](../catalog.md#str-mnt-014) Theta Hall sensor bracket, design option | Archive record | [sept-plate-01](#plate-sept-plate-01) | The Hall bracket appears in CAD as a design option. Sensor installation is unknown. |
| <a id="model-str-mnt-019"></a>[`STR-MNT-019`](../catalog.md#str-mnt-019) HR-S13 removable radial-axis saddle | Archive record | [sept-plate-01](#plate-sept-plate-01) | Earlier outboard saddle, predating the bridge assembly. |
| <a id="model-str-mnt-020"></a>[`STR-MNT-020`](../catalog.md#str-mnt-020) Blank DC equipment carrier | Archive record | [sep26](#plate-sep26) | September PETG blank carrier. Distinct from the provisional PD converter carrier and the DC seat. |
| <a id="model-str-mnt-022"></a>[`STR-MNT-022`](../catalog.md#str-mnt-022) UD-M PD converter provisional carrier | Archive record | — | Provisional alternate converter carrier. No matching historical plate located. |
| <a id="model-str-mnt-023"></a>[`STR-MNT-023`](../catalog.md#str-mnt-023) UD DC distribution seat | Archive record | — | Provisional distribution seat, separate from the blank carrier. No matching historical plate located. |
| <a id="model-str-mnt-024"></a>[`STR-MNT-024`](../catalog.md#str-mnt-024) UD-M2F front PSU end bracket | Archive record | — | Superseded front PSU bracket. STL export only. |
| <a id="model-str-mnt-025"></a>[`STR-MNT-025`](../catalog.md#str-mnt-025) UD-M2R rear PSU end bracket | Archive record | — | Superseded rear PSU bracket. STL export only. |
| <a id="model-str-plt-003"></a>[`STR-PLT-003`](../catalog.md#str-plt-003) Theta pulley clamp plate, 40 × 4 mm aluminium | Archive record | [sep26](#plate-sep26) | The build specifies an aluminium clamp. The PETG fit prototype uses the nominal plate geometry. |
| <a id="model-tls-hld-004"></a>[`TLS-HLD-004`](../catalog.md#tls-hld-004) R-P07 former M4 compact receiver | Archive record | [oct08](#plate-oct08) | Earlier R-P07 receiver, separate from the rounded r5 receiver. |
| <a id="model-tls-hld-005"></a>[`TLS-HLD-005`](../catalog.md#tls-hld-005) R-P09 blank tool adapter | Archive record | [sept-plate-03](#plate-sept-plate-03) | Compact blank adapter. Original job documents the compact variant. |
| <a id="model-tls-hld-006"></a>[`TLS-HLD-006`](../catalog.md#tls-hld-006) Angled tool main holder | Archive record | — | Angled r5 holder. The rounded tool print excludes this model. |
| <a id="model-tls-hld-007"></a>[`TLS-HLD-007`](../catalog.md#tls-hld-007) Angled tool side cap | Archive record | — | Angled r5 side cap. The rounded tool print excludes this model. |

## Bambu P1S print jobs

These jobs use the Bambu Lab P1S and a 0.4 mm nozzle. The project can be re-sliced. The sliced file contains the recorded printer program. Select a compatible printer, nozzle and material when preparing your own job.

Downloadable plates contain only parts in the builder selection. Mixed or earlier plates are listed by archive filename. The blank-cover plates share one sliced file. Copies with slicer account metadata removed have their own `download_sha256` in the [manifest](print-index.json). The embedded G-code matches the recorded job byte for byte.

| Plate | Editable plate | Sliced program | Material and layer height | Recorded outcome |
| --- | --- | --- | --- | --- |
| <a id="plate-sept-plate-01"></a>Rotary pads and Hall bracket (`sept-plate-01`) | `01-H-axis-and-R-attachment-black-PETG-HF.3mf` | `01-HR-black-PETG-HF-65C.gcode.3mf` | Bambu PETG HF @BBL P1S 0.4 nozzle, 0.2 mm | Dispatched. Contains other fit samples. Per-part completion unknown. |
| <a id="plate-sept-plate-02"></a>Rotary drive (`sept-plate-02`) | `02-rotary-drive-and-bearing-housing-fit-check-required.3mf` | `02-rotary-black-PETG-HF-65C-FIT-CHECK-REQUIRED.gcode.3mf` | Bambu PETG HF @BBL P1S 0.4 nozzle, 0.2 mm | Completed. The 160-tooth gear is identified on the machine. |
| <a id="plate-sept-plate-03"></a>Rotary cap, skirt and tool parts (`sept-plate-03`) | `03-rotary-tool-interface-and-cap-trial.3mf` | `03-five-parts-black-PETG-HF-65C.gcode.3mf` | Bambu PETG HF @BBL P1S 0.4 nozzle, 0.2 mm | Completed. Includes older parts on the same plate. |
| <a id="plate-sept-plate-05"></a>Power-controls wall cover (`sept-plate-05`) | [Plate project](jobs/sept-plate-05.3mf) | [Sliced job](jobs/sept-plate-05.gcode.3mf) | Bambu PETG HF @BBL P1S 0.4 nozzle, 0.2 mm | Completed. |
| <a id="plate-sept-plate-06"></a>Blank wall cover (`sept-plate-06`) | [Plate project](jobs/sept-plate-06.3mf) | [Sliced job](jobs/sept-plate-06.gcode.3mf) | Bambu PETG HF @BBL P1S 0.4 nozzle, 0.2 mm | Completed. This same sliced job is associated with both blank covers. |
| <a id="plate-sept-plate-07"></a>Second blank cover (`sept-plate-07`) | [Plate project](jobs/sept-plate-07.3mf) | [Sliced job](jobs/sept-plate-06.gcode.3mf) | Bambu PETG HF @BBL P1S 0.4 nozzle, 0.2 mm | Second blank cover used the same sliced job as the first. |
| <a id="plate-sep24"></a>Reinforced frame caps (`sep24`) | [Plate project](jobs/sep24.3mf) | [Sliced job](jobs/sep24.gcode.3mf) | Bambu PETG HF @BBL P1S 0.4 nozzle, 0.2 mm | Eight reinforced caps printed. |
| <a id="plate-sep26"></a>Rotary clamp and electronics carriers (`sep26`) | `FrikkBot-clamp-electronics.3mf` | `FrikkBot-clamp-electronics.gcode.3mf` | Bambu PETG HF @BBL P1S 0.4 nozzle, 0.2 mm | Accepted by printer. Completion by part unknown. |
| <a id="plate-oct08"></a>H/R cheeks and guide (`oct08`) | `02-HR-cheeks-guide-receiver-PETG-retry1.3mf` | `02-HR-cheeks-guide-receiver-PETG-retry1.gcode.3mf` | Bambu PETG HF @BBL P1S 0.4 nozzle, 0.2 mm | Completed. |
| <a id="plate-oct09"></a>H supports and cable-chain block (`oct09`) | [Plate project](jobs/oct09.3mf) | [Sliced job](jobs/oct09.gcode.3mf) | Bambu PLA Basic @BBL P1S 0.4 nozzle, 0.2 mm | Accepted by printer. Completion unknown. |
| <a id="plate-oct11a"></a>Radial trigger and alternate cheek (`oct11a`) | `HR5-A-Hv18-and-R-P10-Rv10-PLA.3mf` | `HR5-A-H18-R-P10-R10-from-model.gcode.3mf` | Bambu PLA Basic @BBL P1S 0.4 nozzle, 0.2 mm | Completed. The radial trigger is the matching assembly model on this plate. |
| <a id="plate-oct11b"></a>OAK-D corner mount and upper guide (`oct11b`) | [Plate project](jobs/oct11b.3mf) | [Sliced job](jobs/oct11b.gcode.3mf) | Bambu PLA Basic @BBL P1S 0.4 nozzle, 0.2 mm | Completed. The corner mount is identified on the machine. |
| <a id="plate-oct18r"></a>Rounded tool head and receiver (`oct18r`) | [Plate project](jobs/oct18r.3mf) | [Sliced job](jobs/oct18r.gcode.3mf) | Bambu PLA Matte @BBL P1S 0.4 nozzle, Bambu PETG HF @BBL P1S 0.4 nozzle, Bambu PLA Basic @BBL P1S 0.4 nozzle, 0.2 mm | Rounded tool and receiver printed. The fitted holder required filing. |

## Leondex editable projects

These source projects contain slicer settings for the actuator parts. The exact sliced jobs used on the machine are unknown.

| Project | Nozzle | Material | Layer height |
| --- | --- | --- | --- |
| <a id="project-p1s-0.2-toothed-caps"></a>P1S-0.2-toothed-caps | 0.2 mm | Generic PETG @0.2 nozzle | 0.1 mm |
| <a id="project-p1s-0.4-support-free-candidates"></a>P1S-0.4-support-free-candidates | 0.4 mm | Generic PETG | 0.16 mm |
| <a id="project-p1s-0.4-supported-structure"></a>P1S-0.4-supported-structure | 0.4 mm | Generic PETG | 0.16 mm |
