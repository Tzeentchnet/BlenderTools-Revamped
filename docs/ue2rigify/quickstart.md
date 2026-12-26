# Quickstart: UE to Rigify

This gives a character from Unreal a control rig. First [install the add-on](../getting-started.md#install-the-add-ons).

1. Import the character, for example the third person mannequin with a run animation as an FBX file. With [Send to Unreal](../send2ue/menu-and-preferences.md#import) installed, `Pipeline > Import > Import Asset` also corrects its scale.

2. Press `N` in the 3D viewport and open the `UE to Rigify` tab. If it asks for it, click `Enable Rigify`.

3. Select the armature of the character as the `Source`, and the `Template` that belongs to it.

   ![The source rig is selected in the panel](../images/ue2rigify/source-rig.jpg)

4. Click `Convert`. You get a Rigify rig that already has the animation, and that moves the original character.

   ![The character with its control rig](../images/ue2rigify/control-rig.jpg)

5. Change the animation with the new controls.

6. Click `Bake`. The animation is now on the bones of the original rig, and the control rig is gone. Click `Revert` instead to go back without baking.

## Next steps

- Send the result to Unreal with [Send to Unreal](../send2ue/animation.md).
- Read more about the [animation workflow](animation.md).
- [Make a template](creating-a-template.md) if there is none for your character.
