# Individual part models

Open a [catalog entry](../../parts/catalog.md) to download its geometry from this local checkout. The filename begins with the model tag. A model used in several places has one file and multiple [Fusion placement tags](../placement-index.md).

| Files | Contents |
| --- | --- |
| `<model-tag>.step` | Solid geometry from one representative placement of each of the 126 part designs in the assembly. Multi-body items retain their solids. Some purchased parts are simplified fitting references. |
| `<model-tag>.stl` | Millimetre meshes for the 32 printable designs in the assembly. For the revision actually printed, follow the [print guide](../../parts/print-files/README.md). |
| Additional tagged STEP, STL or F3D files | Separately catalogued variants, stock, measured parts and other reference designs. The [off-assembly manifest](../off-assembly-models.csv) records their origin and limitations. |
| `library/` | Independently saved CAD for parts already in the assembly, including detailed source models. [Library manifest](../standalone-references.csv) |
| `references/` | The assembly's 63 groups of hidden or clearance geometry. The [reference index](../reference-geometry.csv) explains each group. |

For the Pi 5, the [manufacturer’s STEP](library/ELE-CMP-001-supplier-RP-010083-CA-1.step) shows the board and its connectors. The [assembly-derived Pi geometry](ELE-CMP-001.step) shows the simplified shape used for placement. The vendor model includes its [license and usage notes](library/ELE-CMP-001-supplier-RP-010083-CA-1-LICENSE.txt).

The [export manifest](../model-files.csv) records the representative placement, file size and SHA-256 for each current and reference export. STEP geometry retains the inspected assembly orientation, translated to a local origin. Current STL files use the same orientation. The [print index](../../parts/print-files/print-index.json) gives the orientation-specific print inputs and printer settings for recorded jobs.

These binaries are Git-ignored during the review. The catalog, placement map and checksums are available in a fresh Git checkout. Opening a binary link requires the local files or a future published package. [Audit verification](../audit.json)

With local files present, run `just parts-files-check` to verify all indexed model exports, library files and print-archive checksums. Run `just parts-check` to compare the parts and placement indexes with their inputs in any checkout.
