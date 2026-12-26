# Send to Unreal

Sends meshes, skeletons, animations and hair from Blender to an open Unreal Editor with one click.

| In Blender | After `Push Assets`, in Unreal |
| --- | --- |
| ![Crates and barrels in Blender](../images/send2ue/blender-props.jpg) | ![The same crates and barrels in an Unreal level](../images/send2ue/unreal-props.jpg) |

## How it works

The add-on looks at the content of one collection, called `Export`, and works out which Unreal assets to make from it. All other choices come from settings that are saved in the blend file, and that you can share as a [template](templates.md). So a file can be set up once, and after that anyone can open it and send the assets with one click.

```mermaid
flowchart LR
    Export[Export collection] --> Check[Validations] --> Files[FBX and Alembic files] --> Import[Import in Unreal]
    Settings[Settings or a template] --> Check
```

| In the `Export` collection | Becomes in Unreal |
| --- | --- |
| A mesh | [Static mesh](static-mesh.md), with its LODs, collisions and sockets |
| An armature with a mesh | [Skeletal mesh](skeletal-mesh.md), skeleton and physics asset |
| The actions of that armature | [Animation sequences](animation.md) |
| Hair curves and hair particles | [Grooms](groom.md) |

## Pages

- [Quickstart](quickstart.md): send the default cube.
- [Menu and preferences](menu-and-preferences.md): the `Pipeline` menu, the sidebar, and the preferences of the add-on.
- [Settings](settings.md): every option in the settings dialog.
- [Settings templates](templates.md): save and share settings.
- [Included extensions](extensions.md): name affixes, combined meshes, folders from collections, and more.
- [Python API](python-api.md) and [Writing extensions](writing-extensions.md): automate and change what happens.
- [Troubleshooting](troubleshooting.md)
