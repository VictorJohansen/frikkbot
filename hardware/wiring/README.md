# Wiring

[![Full-size frikkbot wiring diagram in dark mode](diagram-dark.svg)](diagram-dark.svg?raw=true)

The diagram and connection tables show the machine’s configured wiring. A wire drawn to a named terminal identifies its assigned pin or screw. When only the plug is known, the cable ends at that plug. Both views come from the [wiring record](wiring.json) and [part interfaces](../parts/interfaces.json). [Wiring diagram and connection tables](connections.md)

Open `diagram.svg` from your checkout in a browser. Select an underlined device tag or cable name to open its model in the GitHub parts catalog. The model profile starts with the part name and available CAD preview, then lists its placements under **Used in**. On GitHub’s image preview, use the links in the [cable table](connections.md#cables) or [component interface table](connections.md#component-interfaces).

In the [parts catalog](../parts/catalog.md), each illustrated part has a **Wiring diagram** line. Choose a placement or cable to open the drawing. A standalone SVG opened in a browser highlights that label. GitHub’s file preview displays the whole drawing.

| Question | Look here |
| --- | --- |
| Which socket drives an axis and which switch homes it? | [Cables](connections.md#cables) and [plug-in driver sockets](connections.md#plug-in-modules) |
| Which contact takes each wire? | [Conductor table](connections.md#individual-wire-segments) and [connector viewing directions](#connector-views) |

## Connector views

- **Motors.** R plugs into X, H into Z and theta into E0 on the controller. With the controller component side facing you, motor headers above and USB below, each four-pin motor header reads 4/2B, 3/2A, 2/1A, 1/1B from left to right. For the six-position motor plug, look at the wire-entry side with the motor above and wires below. Cavity IDs P1–P6 run left to right. All three leads use P1 for blue, P3 for red, P4 for green and P6 for black.
- **Switches.** The R switch uses X− (Marlin X-max, signal D3) and H uses Z+ (Marlin Z-max, signal D19). Each harness connects black from GND to C at the hinge end and red from signal to NC at the free end. The middle NO lug and the header’s +5 V contact are unused.
- **Cameras.** Follow the supplied Y adapter’s fixed lead, `OAK-CAMERA-LEAD`, from the splitter body to the OAK-D Pro AF’s USB-C socket. Look for the USB symbol on the adapter’s Pi data input and the lightning symbol on its auxiliary power input. On the MakerBot adapter, look into the USB-A plug with its white tongue below. Local positions S1–S4 run left to right and correspond to standard pins 4–1. On the five-contact camera harness, face the contacts with the wires exiting right. U1–U5 run top to bottom. U5 has an unknown function and is left isolated.
- **Controller power.** With the JGY-360-12 markings upright and ADJ at the left, the nine PSU screws run from T1 to T9. The red lead runs from T1 (+V) to J12 +. The black return runs from T4 (−V) to J12 − in the wiring record.
- **Protective earth.** On rack `ELE-TRM-001-001`, side A is the face carrying the three green/yellow leads. A1 takes earth from the AC-14 inlet. A2 goes to PSU earth at T7. A3 goes to the bolted ring lug on the horizontal 20 × 20 mm rail. Each position feeds straight through to side B. One wire jumper joins B1 to B2, and a second joins B2 to B3. [Bonded rail in Fusion](../cad/placement-index.md#str-ext-005-001)
- **Pi and light.** `PWR-SUP-001-001` is the Dell 9430J 65 W USB-C GaN adapter. The mains cord has an IEC C5 cloverleaf connector at the charger's C6 inlet. Brown connects PSU screw T9 to L (line), blue connects T8 to N (neutral), and green/yellow connects T7 to PE (protective earth) at the Dell inlet. The charger supplies the Pi over USB-C. The work light (`ELE-LGT-001-001`) has its own cord to the wall. A and B distinguish the two outlet connections in the drawing. [Dell specifications](https://www.dell.com/en-ie/shop/clientpower/apd/dell-65w-usb-c-gan-ac-adapter/ad226c_65w_euro/-)
- **Line laser.** Its power source is unknown, so the diagram shows the installed module without a supply connection. [Laser placement](connections.md#ele-lgt-002-001)

## Rear terminal labels

The AC-14 inlet has a front mains socket and three separate rear blades. The KCD4 rocker has four separate rear blades. The drawing uses `?1` through `?3` or `?4` for the individual landings. These IDs identify wire endpoints in the drawing. The physical blade order, stamped markings and rocker contact pairs are unknown.

## Add an interface or connection

1. Find the part in the [parts catalog](../parts/catalog.md). Use `just part-add SEN-LIM` to register a new switch model. The [tag guide](../../docs/part-tags.md) covers other types and placement IDs.
2. Run `just interface-add SEN-LIM-001` to edit that model’s ports and terminals. `--no-edit` starts an empty entry and `--from-file path/to/model.json` imports a definition. Give each physical terminal a distinct local ID. Include connector viewing direction when it affects the interpretation of pin numbers. Manufacturer documentation can be linked in the model’s `sources`.
3. Give every installed device its full placement tag. For a device already placed in Fusion, enter its registered tag as a string in `devices`. For one awaiting a Fusion placement, enter an object with `id` (full placement tag) and `model` (catalog model tag). Under `device_labels`, give the tag a short name for its job in the machine, such as `Limit Switch H`. H means height, R means radial and Theta means platter rotation. The diagram and tables share this name and use the catalog part name as a fallback. [Wiring record](wiring.json)
4. Record each connection at the known level of detail. A cable end names a component and optional port. A wire end identifies a terminal when known. On a feed-through rack, specify the terminal and side (`a` or `b`). Record a wire jumper as its own wire with two endpoints. Use the cable end itself for an unknown contact inside a plug, or `possible_terminals` for an unresolved choice of screws. Use `note` for connection details such as a cable marking or a ring-lug location.
5. Record a directly fitted module in `plug_ins` under its placement tag. For example, `ELE-DRV-001-003` is fitted in the controller socket `ELE-CTL-001-001/DRIVER_Z`. The motor lead uses the separate four-pin Z header. The four carriers share the provisional catalog model `ELE-DRV-001`. Their fitted ICs remain unidentified. [Installed modules and sockets](connections.md#plug-in-modules)
6. Establish the initial wiring baseline in the wiring record. After that, record each modification or correction in the evidence log and update the affected wiring or interface. Run `just wiring-check`, `just wiring` and `just wiring-render-check` to validate the inputs, regenerate the diagrams and tables and verify the saved files. [Evidence format](../../machine/evidence/README.md)
