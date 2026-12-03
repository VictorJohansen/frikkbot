# Add or revise a frikkbot part

## Find the editable design

Open the [machine assembly](../hardware/cad/README.md). For an existing part, follow its full tag from the [catalog](../hardware/parts/catalog.md) to its placement profile. The browser path names the module that owns the geometry. In Fusion, right-click that linked module and choose **Open**. The native source contains the editable features. The STEP file is an exchange copy. [Opening a linked design](https://help.autodesk.com/cloudhelp/ENU/Fusion-Designs/files/ASM-OPEN-FUSION-DESIGN.htm)

For a new part, choose the module responsible for its function. For example, Electronics owns the OAK-D corner mount `STR-MNT-017`, even though it bolts to the frame. The camera has its own supplier model. A second identical bracket reuses the component definition and gets a new placement number. A non-interchangeable bracket gets a new model number. [Tag allocation](part-tags.md) · [CAD index](../hardware/cad/README.md)

## Check the design and the saved assembly

1. **Describe what has to work.** Record the starting machine and module revisions. For a camera bracket, identify the mounting face, hole spacing, camera orientation and space for the USB plug. Mark critical dimensions as measured, taken from a supplier drawing, or assumed. Decide what physical check would settle each important assumption.
2. **Model the part inside its component.** Constrain its mounting features to the intended reference faces or axes. Name adjustable dimensions and give them units. Recompute and check the mating holes, fastener engagement, tool access and clearance through the full operating travel. Check other placements that share the definition.
3. **Review how it will be made.** For a printed bracket, trace the load from the camera into the frame, check the print-layer direction and identify what keeps the joint from rotating. Have another reviewer check function, structural robustness and manufacturability.
4. **Verify the saved result.** Save the module, update its intended reference in the top assembly and give each new placement a Selection Set named with its full tag. Save and reopen the machine. Select the tag, confirm the bodies and linked revision, and check the critical interfaces in the assembled machine. Record the before and after design versions, checks and findings in the change description. [Updating a Fusion reference](https://help.autodesk.com/cloudhelp/ENU/Fusion-Assemble/files/ASM-UPDATE-ASSEMBLY.htm)

## Refresh the README render

When you record a new saved and reopened top-level Fusion assembly, refresh the [homepage image](images/frikkbot.png) in the same change.

1. Export the visible bodies from that revision in their assembled positions. Include moved and added parts and remove any geometry retired since the last export.
2. Render the assembly in Blender Cycles using the established low front three-quarter view, soft lighting and transparent background. Use the body map and parts catalog for materials, including the aluminum extrusions and matte black printed parts. The current output is a 1250 × 1480 RGBA PNG.
3. Replace `docs/images/frikkbot.png`. Open it at the README display width of 360 pixels and compare it with the reopened assembly, especially the parts changed in this revision. Update the README alt text if the visible features have changed.
4. Run `python3 hardware/cad/readme_render.py --record N` with the assembly version you reviewed. Commit the PNG and its [revision and checksum](images/frikkbot.json) with the assembly record. `just parts-check` and GitHub Actions check the image against the latest assembly revision recorded in Git.

The archived Blender recipe uses a base mesh scene plus later exports in assembled coordinates. For the [line laser](../machine/as-built.md#line-laser), the export includes the upright, all five brackets and the module. Render the homepage with `arch-low final`. Add `laser-detail` for a close-up that makes the mounting face and aim easier to inspect. Saving a design in Fusion alone does not update the Git checkout.

## Keep the repo and physical record in step

| When | What to update |
| --- | --- |
| A model or its source changes | Record the model in the [parts list](../hardware/parts/parts-list.csv) and how to obtain it in the [acquisition records](../hardware/parts/acquiring.csv). Export the tagged STEP from the saved revision and update the [file manifest](../hardware/cad/model-files.csv). Link the mesh and any plate or sliced job actually used in the [print record](../hardware/parts/print-files/README.md). |
| A placement or its bodies change | Update the [placement register](../hardware/cad/placements.csv) and [body map](../hardware/cad/body-map.csv). Run `just parts` to derive quantities, “Used in” links and placement profiles. |
| Reviewing the Git changes | Run `just parts-check` for catalog consistency. With the local binaries available, run `just parts-files-check` for file checksums. Fusion geometry and physical fit have their own checks. |
| The fitted part or its documented fit changes | Update the [machine record](../machine/as-built.md). Document the modification or correction using the [evidence template](../machine/evidence/README.md) with the placement tag and fit result. |

Record any consequences for other subsystems in the same change. Moving a calibrated camera calls for a new pose measurement. Adding a motor calls for a wiring and controller review. The wiring guide and Marlin configuration are maintained separately.
