# OAK-D Pro splitter clearance

The fitted [OAK-D Pro mount](../../parts/catalog.md#str-mnt-017) was drilled to admit the USB-C splitter. The downloadable production mesh and recorded Bambu job reproduce the original mount. This separate CAM-M01 design incorporates the clearance into the printable geometry.

[Open the editable Fusion candidate](https://myhvl58.autodesk360.com/g/projects/202609141139899981/data/dXJuOmFkc2sud2lwcHJvZDpmcy5mb2xkZXI6Y28uQ3FZRF95RElSUU9BVFNINllBZmx4Zw/dXJuOmFkc2sud2lwcHJvZDpkbS5saW5lYWdlOkVfeTdEMDNaU0ktb0FKU20wRUZVdlE) · [Download the candidate STEP](STR-MNT-017-splitter-clearance.step)

The candidate retains the stock v3 mount geometry and enlarges the 22 × 14 mm opening to 28.5 × 15.6 mm at the camera’s USB socket. Its constrained sketch takes the housing width, thickness and per-side clearance as parameters. The initial clearance is 1.5 mm per side.

A Fusion fit check used all 43 solids from the manufacturer’s mechanical STEP. The imported assembly measured 25.495 × 12.595 × 18.608 mm. Its minimum clearance to the mount during a 60 mm straight withdrawal was 1.503 mm. The native design and the exported single-solid STEP agree in volume within 0.001 mm³. [Luxonis enclosure model](https://github.com/luxonis/oak-hardware/blob/0df22b26389f14305365ea69a5eaf1f9565bb56a/DM6010_Y-adapter/Mechanical/y-adapter_20211129.stp)

Physical fit is open. The fitted adapter revision, both inserted cable overmolds, their bend clearance and the drilled opening need a physical comparison. The [print record](../../parts/print-files/README.md#model-str-mnt-017) identifies the stock job.
