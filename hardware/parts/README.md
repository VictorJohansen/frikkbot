# Parts

Open the [parts catalog](catalog.md) for the parts to buy, salvage, print or fabricate for one frikkbot. Select a preview to enlarge it or a model tag for its specification, source, available files and registered placements.

[Download printable, structural and wooden parts](downloads/README.md)

| Question | Record |
| --- | --- |
| What do I need for this build? | [Parts for one machine](catalog.md#parts-for-one-machine) or [filter the parts CSV](parts-list.csv) |
| What comes in the kit, or what stock do I modify? | [Materials, supplier SKUs and fixing sets](acquiring.csv) |
| Which other models can I recognize by tag? | [Options, spares and earlier models](catalog.md#options-spares-and-earlier-models) |
| Where is this part used? | Open its model entry. **Wiring diagram** links to each illustrated placement or cable. **Used in** links to the [Fusion placement index](../cad/placement-index.md) or the [device in the wiring table](../wiring/connections.md#component-interfaces). |
| Which mesh, plate or sliced job applies? | [Print files by model tag](print-files/README.md) |
| Which target can I print on paper? | [CALTag artwork](paper-targets/README.md) |
| How do I add a new model or placement? | [Part and placement tags](../../docs/part-tags.md) |
| Which details are known for the installed machine? | [Machine record](../../machine/as-built.md) and [wiring connections](../wiring/connections.md) |

## Read and maintain a row

To refresh CAD previews, run `uv run --script hardware/parts/render_previews.py <stl-directory>` from the repository root. Give the [renderer](render_previews.py) a directory of STLs named by model tag. It writes one PNG per model to `hardware/parts/previews/`. Run `just parts` to include the available images in the catalog.

For the Raspberry Pi 5, pass a second STL directory containing `ELE-CMP-001.stl` exported from supplier model RP-010083-CA-1. Later directories take precedence for matching tags. Board model © 2026 Raspberry Pi Ltd. [Source register](../cad/standalone-references.csv) · [Model license](../cad/models/library/ELE-CMP-001-supplier-RP-010083-CA-1-LICENSE.txt)

To include a build file, check its source and redistribution terms, then copy the tagged assembly export into `downloads/print/`, `downloads/structure/` or `downloads/wood/`. Keep both formats of a printed part together in `print/`. The filename must match the [export manifest](../cad/model-files.csv). For a printable STL, also check the matching tagged record in the [print manifest](print-files/print-index.json). Run `just parts` to refresh the download list, part entries and print guide. Run `just parts-check` to verify the files and indexes.

In the [parts CSV](parts-list.csv), filter **scope** to `Assembly model`, `Documented design` and `Physical build` for the baseline list. **Quantity** is the number required for one build. A blank in a baseline row means the total is unknown. Other scopes have a blank build quantity. An optional design can have Fusion placements.

For assembly models, `just parts` derives **quantity** from the registered placements. It fills **used_in** with tags from the CAD placement register and installed wiring devices. A wired device awaiting placement in the Fusion assembly links directly to its wiring row, even when its model already has a STEP file. An off-assembly design or physical item can have an explicitly documented build quantity. Use **basis** for the basis of that quantity and **specification** for the dimensions, identity or limitations a builder needs. [CAD placement register](../cad/placements.csv) · [Wiring record](../wiring/wiring.json)

**How to obtain**, **purchase source** and **purchase URL** identify a sourcing route. A blank supplier means that the source is unknown. The [materials table](acquiring.csv) adds supplier SKUs, included fasteners, shared stock and fabrication details by model tag. For example, an ordinary A1001 angle and its filed H-support variant share the same stock, and each VA5002 connector kit includes two grub screws.

New models registered with `just part-add` start as candidates. When a model is selected, set the appropriate build scope, update the placement or build quantity, and run `just parts`. Run `just parts-check` to verify that the CSV and both indexes agree. Use the [machine evidence guide](../../machine/evidence/README.md) for a subsequent change to the fitted machine.

The **cad_file**, **source_record** and **print_record** paths are relative to the repository root. Product and manufacturer references can also use HTTPS links. A checkout contains the builder downloads and archive manifests. A filename marked as archived identifies a file in the local archive.
