# Relinking Constraints

You can add your own bones and constraints to a metarig. Rigify makes new bones for the control rig, so your constraint has to point to one of those. [Relink constraints](https://docs.blender.org/manual/en/latest/addons/rigging/rigify/rig_types/basic.html) does that while the rig is made, based on the name of the constraint.

| End of the name | New target |
| --- | --- |
| `@DEF`, `@MCH` or `@CTRL` | The same bone, as a deform, mechanism or control bone. For example `DEF-thigh.L` instead of `thigh.L`. |
| `@` and the name of a bone | That bone. |

An `Armature` constraint has more than one target. Use one ending for all of them, like `Armature@DEF`, or one for each target, like `Armature@DEF-thigh.L@DEF-thigh.R`.

## Example

This adds a bone between the legs that follows both of them, so that the pants deform better.

1. Select the mode `Edit Metarig`, and add a bone with the name `pants` between the legs.
2. Go to pose mode and select that bone. In the `Bone` tab of the properties, set the `Rig type` to `basic.raw_copy` (or `basic.super_copy`), and turn on `Relink Constraints`.

   ![The Rigify type of the new bone](../images/ue2rigify/relink-rig-type.jpg)

3. In the `Bone Constraints` tab, add an `Armature` constraint with the targets `thigh.L` and `thigh.R` of the metarig. Rename the constraint to `Armature@DEF`.

   ![The constraint on the new bone](../images/ue2rigify/relink-constraint.jpg)

4. Click `Save Metarig`, and then `Convert`.

In the control rig, the constraint now points to `DEF-thigh.L` and `DEF-thigh.R`. The bone and its constraint are saved in the template.

## Parent

With `Relink Constraints` on, there is also a `Parent` field. It works the same way for the parent of the bone: enter `DEF`, or the name of a bone. A bone without a parent doesn't get the root bone as its parent then. Enter `root` if you want that.
