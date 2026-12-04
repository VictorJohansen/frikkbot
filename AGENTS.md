# Working on frikkbot

Describe shared software from the perspective of someone using this checkout. Use generic clients in examples, package descriptions and test fixtures. Document downstream projects in their own repositories. Keep required third-party license and attribution notices with the material they cover.

Use `just part-add` for a new model and `just interface-add` for its reusable ports and terminals. Validate direct JSON edits and wiring changes with `just wiring-check`. [Electrical authoring guide](hardware/wiring/README.md#add-an-interface-or-connection)

For mechanical additions, follow the [CAD change guide](docs/cad-changes.md) from the owning Fusion design through saved-assembly verification and the dated physical fit record.

Start with the [project map](README.md). Follow the [local setup guide](docs/local-setup.md) to run the same simulation a contributor uses. Run `just test` when changing the shared software.

Give each installed wiring device a full placement tag. For a position in the Fusion assembly, use the tag on its Selection Set and reference it in wiring. For a device installed ahead of its assembly placement, register the full tag in wiring now and reuse it when adding the placement in Fusion. A standalone part file can be linked to the model in either case. [Part and placement tags](docs/part-tags.md)

For a parts-list change, update the CSV and its sourcing information, run `just parts`, and check the generated [catalog](hardware/parts/catalog.md). Use the [CAD index](hardware/cad/README.md) for selection-set lookup, geometry exports and their verification.

Use lowercase `frikkbot` for the project name in prose. Preserve literal Fusion names, upstream paths and software identifiers. Establish the initial baseline directly in the CAD, wiring and as-built records. After that baseline is established, use `just evidence-add` to record a modification or correction, and update the affected state with the entry. Use `just evidence-photo` to attach a photo with the tags visible in that image. [Evidence commands and format](machine/evidence/README.md)

Keep each section README short and link to the maintained guide or record. Distinguish design assumptions, installed parts and measured values when updating [machine records](machine/README.md). Use “onboard computer” for the computer running the service and “motion controller” for the board it controls. Use product names when identifying fitted hardware. Physical commissioning and deployment to the onboard computer are separate from a local trial.
