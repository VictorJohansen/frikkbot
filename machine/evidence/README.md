# Evidence for machine changes

Establish the starting configuration in the [as-built record](../as-built.md), CAD and wiring. Put initial findings directly into those records. Once the baseline is established, each dated Markdown file records a correction to the documented machine or a physical modification. The entry describes what changed, how it was established and which [machine records](../as-built.md) were updated. Its filename, `YYYY-MM-DD-NN.md`, is the event date and a daily sequence starting at `01`.

## Create an entry

From the repository root, give the entry a title, a type and the affected placement tags, wiring IDs or drive revisions. Use `correction` when updating the description of the existing hardware. Use `modification` when the physical machine changes. Use the full [placement tag](../../hardware/cad/placement-index.md#sen-lim-001-002) for a particular switch or the [model tag](../../hardware/parts/catalog.md#sen-lim-001) for its design. The following commands illustrate a switch wiring correction.

```sh
just evidence-add --type correction --title "Correct radial switch lug assignment" \
  --tag SEN-LIM-001-002 --tag R-HOME-LEAD
```

Open the file at the printed path. Fill in **Before**, **After**, **Basis** and **Updated records**. Include units and uncertainty where relevant. The command uses today's date unless you supply `--date YYYY-MM-DD`. To write the record by hand, copy the [template](template.md) to the next dated filename and fill in its type and tags.

## Attach and tag a photo

Entry tags identify what the change affects. Photo tags identify what is **visible in that particular picture**. For example, the entry above concerns both a switch and its lead. A close-up of the switch alone can carry just the switch tag.

```sh
just evidence-photo 2026-11-29-01 switch-lugs.jpg \
  --tag SEN-LIM-001-002 --caption "Contact markings on the radial home switch"
```

Use the ID returned for your entry in place of the example ID. The command copies the file under `attachments/<entry-id>/` and adds a link, caption and tags to the entry’s **Photos** section. Use `--tag` more than once when several identifiable parts appear in a photo. Tags belong to the Markdown record. If that filename already exists for the entry, use `--name` to give the incoming photo its own filename.

Attach a shareable copy. The command preserves the input bytes, including location or other embedded metadata. For a JPEG with private metadata, the following optional ExifTool command creates a copy while keeping its orientation and color profile. Review the copy and its listed metadata before attaching it. Store the original privately.

```sh
exiftool -o switch-public.jpg -all= -tagsfromfile @ -Orientation -ICC_Profile switch-original.jpg
exiftool -a -G1 -s switch-public.jpg
```

## Find records and photos

```sh
just evidence-find SEN-LIM-001-002
just evidence-find SEN-LIM-001-002 --photos
just evidence-find SEN-LIM-001-002 R-HOME-LEAD --photos
```

The first command finds matching entries and individual photos. The second lists photos of the switch. The third lists photos individually tagged with **both** the switch and its lead. You can also browse by date in this folder or search the Markdown source by tag.

Keep the affected state up to date alongside the evidence. A wiring correction goes into the [wiring record](../../hardware/wiring/wiring.json) and its regenerated drawing. For a drive change, follow the [drive revision convention](../drives/README.md).
