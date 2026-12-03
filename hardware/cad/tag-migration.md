# Finding tagged placements in Fusion

The [parts guide](../../docs/part-tags.md) defines a model tag and a full tag for each placement. Fusion has a shared component definition, a separate occurrence for each placement, and bodies within those occurrences. A single purchased item can have several bodies. The two frikkbot home switches illustrate the reverse case: both represent the same physical switch model, but the H source contains two independently simplified CAD definitions. The radial switch's owning CAD module is H.

## Native placement labels

Fusion derives an occurrence's browser name from its component name and instance suffix. The API exposes that name as read-only. Renaming a definition also changes every occurrence of it. When several placements share geometry, a named **selection set** in the machine assembly can carry the exact full placement tag and point to that occurrence or to the specific bodies representing the part. In Fusion, expand **Selection Sets** and hover over or click the set's Select icon to highlight the part. [Occurrence names](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/fusion_Occurrence_name.htm) · [Use a selection set](https://help.autodesk.com/cloudhelp/ENU/Fusion-Model/files/SLD-CREATE-SELECTION-SETS.htm)

To construct or check a set, resolve geometry in the root assembly context. A root-context occurrence's `bRepBodies` supplies proxies for its bodies. `selectionSets.add(entities, tag)` accepts one or more selectable entities and can append a suffix to colliding names. Look up the exact tag with `itemByName`, compare the set's member identities, and reuse an exact match. Flag an existing name that points to different geometry for reconciliation. On reopening the saved machine revision, repeat the exact lookup and compare the owner, occurrence path and members. A consumer-side lookup or a successful script call alone does not verify the saved placement. [Body proxies](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/fusion_Occurrence_bRepBodies.htm) · [Create](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/core_SelectionSets_add.htm) · [Find by name](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/core_SelectionSets_itemByName.htm) · [Read back members](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/core_SelectionSet_entities.htm)

## Find the tag for a part you can see

1. Open the top-level machine assembly. Right-click the rail or other part in the canvas and choose **Find in Browser**.
2. Find its occurrence name in the [placement index](placement-index.md). Include the occurrence suffix, such as `:1`, and match the enclosing assembly if the name appears more than once. For example, `TH-X04 T2020x420 installed support rail:1` under the theta assembly maps to [STR-EXT-005-001](placement-index.md#str-ext-005-001). For a placement represented by an individual body in a multi-body occurrence, match the body name as well in the [body map](body-map.csv).
3. Expand **Selection Sets** in the top-level Fusion Browser and hover over the **Select** icon beside that tag. The corresponding geometry highlights. Click the icon to select it. [Fusion selection sets](https://help.autodesk.com/cloudhelp/ENU/Fusion-Model/files/SLD-CREATE-SELECTION-SETS.htm)

## Motor tags in saved assemblies

In v39 the three FLSUN 42SHDC4047Z-23B motors share model `ACT-STP-001`. Use the canonical placement for new CAD, wiring and evidence records. Two named selection sets preserve the earlier motor tags so records for v38 still locate the same bodies.

| Position | Canonical tag in v39 | Earlier lookup in v38 |
| --- | --- | --- |
| Height | `ACT-STP-001-001` | `ACT-STP-001-001` |
| Radial | `ACT-STP-001-002` | `ACT-STP-002-001` |
| Platter | `ACT-STP-001-003` | `ACT-STP-003-001` |

Model numbers `ACT-STP-002` and `ACT-STP-003` are retired. When migrating another tag, identify each original occurrence in its owning module, compare the body membership and retain any lookup needed by existing clients. The [body map](body-map.csv) records the native occurrence paths.

The earlier v39 assembly contained 525 part placements, 63 reference sets and the two motor aliases. The [verification record](audit.json) identifies the six linked source versions and the membership checksums.

In v41 the saved and reopened assembly has 533 placement sets, 63 reference sets and the same two motor aliases. The verification includes the overhead camera support and the under-deck Pi supply. [v41 assembly check](assembly-v41.json)

In v42 the electronics assembly adds the temporary ring light `ELE-LGT-001-001` to the camera rail. `CAD-REF-064-001` groups two representative strap bodies. The status of the saved Selection Sets is recorded in the [v42 assembly check](assembly-v42.json).
