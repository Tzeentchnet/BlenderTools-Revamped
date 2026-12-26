# Animation

Send to Unreal makes an animation sequence of every action in the NLA tracks of an armature in the `Export` collection.

| In Unreal | |
| --- | --- |
| ![Two animation sequences in the content browser](../images/send2ue/animation-unreal.png) | ![The run in the animation editor](../images/send2ue/animation-editor-unreal.jpg) |

## What is exported

- **Which actions:** the ones in [action strips](https://docs.blender.org/manual/en/latest/editors/nla/strips.html#action-strips) on the armature. An action by itself doesn't say which object it belongs to, and an animation sequence always needs a skeleton. The action that you are working on is put in a track for you, unless you turn off [Auto stash active action](settings.md#animation-settings).
- **Muted tracks:** these are exported too, unless you turn off [Export all actions](settings.md#animation-settings). Then only the strips in tracks that aren't muted are exported.
- **Length:** the start and end of the strip. The first frame of the strip becomes the first frame of the sequence.
- **Name:** the name of the action.

## With or without the mesh

With an armature and its mesh in the `Export` collection, the skeletal mesh, skeleton, physics asset and animations are sent together.

To add animations to a skeleton that is already in your project:

1. Put only the armature in the `Export` collection. Or turn off everything except `Animations` in the [import settings](settings.md#import).
2. In Unreal, right-click the skeleton and choose `Copy Reference`.
3. Paste it into `Paths > Skeleton Asset (Unreal)`.

## Morph targets and other curves

The animation of a shape key can be sent as a curve that drives the morph target:

1. Add a custom property to the armature **object**, with exactly the same name as the shape key, for example `head_swell`.
2. Add a driver to the value of the shape key: a `Single Property` variable, with the armature object and the path `["head_swell"]`.
3. Keyframe the custom property in the action.
4. Keep [Export custom property fcurves](settings.md#animation-settings) on, and turn on `Import Morph Targets` in `Import > FBX Import Settings`.

Unreal then shows the values as a curve in the animation sequence. The same works for any custom property that has keys, also without a morph target.
