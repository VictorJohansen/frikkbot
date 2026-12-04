# Coordinate frames

Scans, target shapes and cut plans all describe geometry in this frame, so a scan made separately can
later steer a cut. The measured values live in [machine/frame-measurements.json](../machine/frame-measurements.json).

## Workpiece frame W: turns with the platter

- Millimetres and degrees, right-handed.
- **Origin:** on the turntable's rotation axis, at the **platter's top surface** (where the clay
  stands). The surface height of the CALTag sheet is recorded as `sheet_height_mm`.
- **z:** up along the rotation axis.
- **x:** along the CALTag sheet's +x (its column direction, from marker column 0 towards the last
  column), projected onto the platter. **y** = z × x.
- Cylindrical form: `r` = distance from the axis, `φ` = angle anticlockwise seen from above
  (`atan2(y, x)`), `z` = height above the platter.
- **Scans are delivered in W.** A target shape is placed in W with its axis on z, its base at z = 0,
  and its own +x along W's +x (that matters only for shapes that aren't fully round, e.g. waves).

## Machine frame M: fixed to the box

- Same origin and z as W.
- **x:** horizontal, from the axis towards the tool's side, along the R rail (outward = +R).
- The turntable turns W relative to M: a point at angle `φ` in W is at machine angle `φ + A − A_zero`,
  where `A_zero` is the `A` reading at which W's +x points along machine +x (towards the tool's
  side, parallel to the R rail). **A point at `φ` is on machine +x when `A = A_zero − φ`.**
  Re-registering frikkbot's visual theta reference so that `A_zero = 0` makes that simply `A = −φ`.
- The tool's cutting point in M: `x = X − X_axis`, `y = rail_offset_mm`, `z = Z − Z_platter`. The
  perpendicular offset of the fitted tool is `rail_offset_mm`. The tip sits at radius `√(x² + y²)` and machine angle `β = atan2(y, x)`. Cutting the clay at (r, z, φ),
  with `y0 = rail_offset_mm` and `r ≥ |y0|`, is

  `G1 A{A_zero − φ + β} X{X_axis + √(r² − y0²)} Z{z + Z_platter}`, `β = atan2(y0, √(r² − y0²))`

  When the cutting point passes through the axis, `y0 = 0` and the expression reduces to `G1 A{A_zero − φ} X{r + X_axis} Z{z + Z_platter}`.

## Rules

1. **Use the CALTag sheet as the angular reference.** Continuous spinning leaves the `A` counter at its previous value while the platter turns. After a spin, reset or manual platter movement, re-establish alignment before relying on that counter. Homing H and R preserves the stored `A` value. Each scan measures the view angle from the visible sheet. The cutting side converts to `A` using its own reference.
2. **Frame-locked comparison:** comparing a scan with the target to plan cuts keeps W fixed. Best-fit
   alignment is only for measuring scanner accuracy; in the loop it would hide where the material is.
3. **What invalidates what:**
   - Moving the camera requires recalibrating its pose relative to the turntable.
   - sheet re-taped: `A_zero`, frikkbot's visual theta reference, turntable calibration
   - tool changed: `X_axis`, `Z_platter` (and `M206`, once used)
   - board reset: Home (H/R) and the theta reference
4. **One place for the numbers:** `machine/frame-measurements.json`, each value with its date, source and status
   (measured / estimated / to measure).
