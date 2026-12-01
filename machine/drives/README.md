# Axis drive records

| Drive revision | Inputs that determine the scale |
| --- | --- |
| [h-01](h.json) | Motor steps, microstepping, both pulleys and screw lead |
| [r-01](r.json) | Motor steps, microstepping, belt pitch and motor pulley teeth |
| [theta-01](theta.json) | Motor steps, microstepping and both pulleys |

Each input has a value, basis and source. A `design-only` value comes from the model, an `installed-confirmed` value identifies a component already confirmed in the documented setup, and `null` with basis `unknown` indicates a missing input. The source identifies the relevant part, physical basis or open identification. The small theta pulley, for example, is modeled with 20 teeth. Its fitted count is open.

The [frame record](../frame-measurements.json) contains the baseline measured scales for R, H and theta. All three drives still have missing physical inputs for a prediction. Their `accepted_calibration` fields start at `null` because no calibration test has been assigned to these numbered drive revisions.

After [local setup](../../docs/local-setup.md), run the H prediction from the repository root.

```sh
software/machine/.venv/bin/python -m rig_motion.axis_scale H
```

The calculator lists missing inputs and exits with status 2 until the corresponding values are available.

## Updating a drive

Update the drive record when a fitted part changes or an identification is corrected, and document the change in [machine evidence](../evidence/README.md).

- Counting a pulley already fitted to the same drive can resolve an unknown or replace a design assumption with a confirmed input. Keep the drive revision.
- Replacing a component in a way that affects the scale starts a new drive revision. Reset `accepted_calibration` to `null` and record the replaced and fitted components against that revision.
- To accept a calibrated scale, record the exact drive revision, setting, commanded travel or angle, measured result and uncertainty where known. If the setting was adjusted, include its follow-up test. Update the scale in the frame. Set `accepted_calibration` to an object with `scale_ref` pointing to the frame entry (for H, `../frame-measurements.json#/values/steps_per_unit/Z_H`) and `evidence_ref` pointing to the dated record under `../evidence/`.
