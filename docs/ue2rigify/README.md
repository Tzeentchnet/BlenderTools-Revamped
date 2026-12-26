# UE to Rigify

Animates characters from Unreal with the controls of [Rigify](https://docs.blender.org/manual/en/latest/addons/rigging/rigify/index.html), the rigging add-on that ships with Blender.

![The Unreal mannequin with a Rigify control rig](../images/ue2rigify/control-rig.jpg)

- **Convert with one click.** Templates for the Unreal mannequins and MetaHuman are included. Existing animation moves to the control rig.
- **Bake it back.** Your animation goes to the bones of the original rig, ready for Unreal.
- **Use it with any rig.** [Make a template](creating-a-template.md) by linking bones in a node editor, and share it with your team.

## How it works

The *source rig* is the rig from Unreal, which deforms the mesh. A *template* describes the *control rig* that belongs to it, and which bones are linked.

```mermaid
flowchart LR
    Source[Source rig] -- Convert --> Control[Control rig] -- Bake --> Source
    Template[Rig template] --> Control
```

## Pages

- [Quickstart](quickstart.md): convert the mannequin and its animation.
- [Animation workflow](animation.md): what happens to your actions.
- [Modes, panels and shortcuts](interface.md): everything in the interface.
- [Using and sharing templates](templates.md)
- [Creating a template](creating-a-template.md): for your own characters.
- [Relinking constraints](relink-constraints.md): extra bones with their own constraints.
- [Troubleshooting](troubleshooting.md)
