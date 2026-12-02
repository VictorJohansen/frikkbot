# Individual part models

Open [builder downloads](../../parts/downloads/README.md) for files included with the repository. This directory documents the full local CAD archive. The filename begins with the model tag. A model used in several places has one file and multiple [Fusion placement tags](../placement-index.md).

| Files | Contents |
| --- | --- |
| `<model-tag>.step` | Solid geometry from one representative placement per model in the assembly. Multi-body items retain their solids. Some purchased parts are simplified fitting references. |
| `<model-tag>.stl` | Millimetre meshes for printable designs in the assembly. For the revision actually printed, follow the [print guide](../../parts/print-files/README.md). |
| Additional tagged STEP, STL or F3D files | Separately catalogued variants, stock, measured parts and other reference designs. The [off-assembly manifest](../off-assembly-models.csv) records their origin and limitations. |
| `library/` | Independently saved CAD for parts already in the assembly, including detailed source models. [Library manifest](../standalone-references.csv) |
| `references/` | The assembly's 63 groups of hidden or clearance geometry. The [reference index](../reference-geometry.csv) explains each group. |

For the Pi 5, the [library manifest](../standalone-references.csv) identifies the manufacturer's board model, its original source and its [license and usage notes](library/ELE-CMP-001-supplier-RP-010083-CA-1-LICENSE.txt). The assembly uses a simplified fitting model.

The [export manifest](../model-files.csv) records the representative placement, file size and SHA-256 for each current and reference export. Most STEP exports retain their inspected assembly orientation, translated to a local origin. Source-local exports are identified in the manifest. The corresponding current STLs follow the STEP orientation. The [print index](../../parts/print-files/print-index.json) gives the orientation-specific print inputs and printer settings for recorded jobs.

The original files at these archive paths are Git-ignored. The selected builder files and the manifests are included with the repository. [Current assembly verification](../assembly-v41.json) · [Earlier export audit](../audit.json)

With local files present, run `just parts-files-check` to verify all indexed model exports, library files and print-archive checksums. Run `just parts-check` to compare the parts and placement indexes with their inputs in any checkout.
