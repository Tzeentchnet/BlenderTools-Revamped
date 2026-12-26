# Creating a Template

This makes a template for a new character. As an example, it links the arms of the female mannequin. The rest of the body works the same way.

```mermaid
flowchart LR
    A[Create New] --> B[Edit Metarig] --> C[FK to Source] --> D[Source to Deform] --> E[Convert]
```

## 1. Start with a metarig

1. Select your character as the `Source`.
2. Select `Create New` in the list of templates. You see a metarig on top of your character.
3. Select the `Metarig` that looks the most like your character. You can start with a Rigify metarig, or with the one of an included template.

   <img src="../images/ue2rigify/menu-metarig.png" alt="The metarigs to start with" width="469">

4. Fill in a `Template Name` and click `Save Metarig`.

![A new template with the name demo](../images/ue2rigify/new-template-metarig.jpg)

## 2. Fit the metarig

Here the metarig doesn't have the shape of the character yet:

![A metarig that does not fit the character](../images/ue2rigify/new-template.jpg)

1. Select the mode `Edit Metarig`.
2. Remove the bones that you don't need, and move the others to the bones of your character. Mirroring and snapping to the joints are already on.
3. If you want other controls, change the `Rig type` of a bone in pose mode, in the `Bone` tab of the properties. For example, `limbs.simple_tentacle` instead of `limbs.arm` makes a tentacle of an arm.
4. Click `Save Metarig`.

## 3. Link the controls to the source bones

These links move existing animation to the control rig.

1. Select the mode `FK to Source`.
2. Change another area of Blender to the `Bone Remapping Nodes` editor.
3. To do both sides at once, turn on `X-Axis Mirror` in the `Tool` tab of its sidebar (press `N`). Fill in what the left and right bones of your source rig have in their name, here `l` and `r`.
4. In the 3D viewport, select a source bone and the control that belongs to it, for example `upperarm_l` and `upper_arm_fk.L`.
5. Press `Alt 1` and choose `Link Selected Bones`.

   <img src="../images/ue2rigify/link-pie-menu.jpg" alt="The pie menu to link bones" width="600">

6. Do the same for the other bones. Each link connects a control on the left to a source bone on the right.

   ![The linked arms](../images/ue2rigify/link-fk-to-source.jpg)

7. Click `Save Nodes`.

> [!TIP]
> `Combine Selected Nodes` in the same sidebar keeps the node editor tidy, for example with one node for both arms.

## 4. Link the source bones to the deform bones

These links make your character follow the control rig.

1. Select the mode `Source to Deform`.
2. Link each source bone to its deform bone in the same way. Deform bones have names that start with `DEF-`.

   ![The source bones linked to the deform bones](../images/ue2rigify/link-source-to-deform.jpg)

3. Click `Save Nodes`.

## 5. Try it

Click `Convert`. The arms now follow the control rig and have the original animation. The other parts of the body don't move, because they aren't linked yet.

<img src="../images/ue2rigify/new-template-control.jpg" alt="Only the arms follow the control rig" width="480">

Go back to one of the modes above to change something. When everything works, you can [share your template](templates.md#share-a-template).

## Root motion

When the source rig **object** has animation, instead of one of its bones, link the object:

1. In the `Bone Remapping Nodes` editor, press `Shift A` and choose `Source Rig Bone...`.
2. Choose `object`, the first item in the list.
3. Link this node to the control that should get the movement, like `root`.

Do this in both `FK to Source` and `Source to Deform`.
