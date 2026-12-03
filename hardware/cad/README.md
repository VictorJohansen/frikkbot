# CAD

[Open the machine assembly in Fusion](https://myhvl58.autodesk360.com/g/projects/202609141139899981/data/dXJuOmFkc2sud2lwcHJvZDpmcy5mb2xkZXI6Y28uc3JHNVZkTG9TV2kzNWtkVlRLRGl4dw/dXJuOmFkc2sud2lwcHJvZDpkbS5saW5lYWdlOjcyeWtVSHhHUWJLTkVaOTlwY3E1SUE). The tagged assembly is **v43**. Its six linked designs cover the frame, height axis, radial axis, theta axis, tool interface and electronics.

| To find | Open |
| --- | --- |
| How to add or revise a part and verify its construction | [CAD change guide](../../docs/cad-changes.md) |
| A part by name, supplier or tag | [Parts catalog](../parts/catalog.md) |
| One fitted position in Fusion | [Placement index](placement-index.md) · [CSV](placements.csv) · [Selection Set instructions](tag-migration.md) |
| A printable part, structural part or wooden part | [Builder downloads](../parts/downloads/README.md) · [Export manifest and checksums](model-files.csv) |
| An earlier variant, a standalone library design or a measured reference | [Off-assembly models](off-assembly-models.csv) · [Standalone source models](standalone-references.csv) |
| The source of an individual CAD body | [Body-to-tag map](body-map.csv) · [Hidden and clearance geometry](reference-geometry.csv) |
| The proposed OAK-D Pro USB-C opening and its fit check | [Splitter-clearance candidate and STEP](candidates/README.md) |
| The versions and checks performed | [Current v43 assembly verification](assembly-v43.json) · [v42 ring light](assembly-v42.json) · [v41 camera support and charger](assembly-v41.json) · [Earlier v39 audit](audit.json) |

For example, the two home switches share model `SEN-LIM-001`. In Fusion expand **Selection Sets** and select `SEN-LIM-001-001` to highlight the height switch or `SEN-LIM-001-002` to highlight the radial switch. The same tags appear in the [switch's catalog entry](../parts/catalog.md#sen-lim-001).

The six linked Fusion designs contain the original editable geometry. A checkout includes the selected builder downloads. The [model archive](models/README.md) documents the other exports.
