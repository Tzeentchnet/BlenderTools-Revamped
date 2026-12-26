# Troubleshooting: UE to Rigify

## RIGIFY ERROR: Bone `<name>`: `<message>`

Rigify can't make the control rig. The message shows which bone of the metarig is the problem. Often its rig type doesn't fit: some types need a chain of bones, for example. Go to `Edit Metarig`, check the settings of that bone in the `Bone` tab in pose mode, and look for the message in [Rigify's documentation](https://docs.blender.org/manual/en/latest/addons/rigging/rigify/index.html).

## Name in use

Rigify always names its rigs `rig` and `metarig`. Rename your own object with that name and try again.

## Can I use a Rigify metarig as the source rig?

Yes, but give it another name than `metarig` or `rig` first.

## The template of this file does not exist anymore

The file was saved with a template that has been removed since. Click `Default`, or import the template again.

## How do I give a template to someone else?

See [Share a template](templates.md#share-a-template).

## How do I use a template from Blender 3.6?

See [Templates from Blender 3.6](templates.md#templates-from-blender-36).
