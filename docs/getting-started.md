# Getting Started

This page covers the practical setup path for this fork of Blender Tools. Use it to install the add-ons and configure Unreal for Send to Unreal.

## What to Install

| Tool | Required for | Notes |
| --- | --- | --- |
| Blender 5.0 or newer | Both add-ons | Tested with 5.0, 5.1, 5.2 LTS and 5.3. |
| Unreal Engine 5.7 or newer | Send to Unreal | Tested with 5.8. |
| Rigify | UE to Rigify | Ships with Blender. The panel has a button to enable it. |
| Python Editor Script Plugin | Send to Unreal | Enable it in the Unreal project, together with remote execution. |
| Alembic Groom Importer and Groom | Grooms in Send to Unreal | Only if you send grooms. |

For Blender 3.6 or 4.x, use Send to Unreal 2.6.8 and UE to Rigify 1.7.6.

## Install the Add-ons

1. If you have an older version, remove it in `Edit > Preferences > Add-ons` and restart Blender. Your templates are kept.
1. Download `send2ue-<version>.zip` or `ue2rigify-<version>.zip` from the Releases page of this repository.
1. Drag the zip file into Blender. You can also use `Edit > Preferences > Get Extensions`, open the menu in the top right corner, and select `Install from Disk`.

## Configure Unreal for Send to Unreal

Open the Unreal project that should receive assets from Blender, then configure these settings.

Required plugins:

- `Python Editor Script Plugin`
- `Editor Scripting Utilities`

Optional plugins for groom workflows:

- `Alembic Groom Importer`
- `Groom`

Remote execution:

1. Open `Edit > Project Settings`.
1. Search for `python`.
1. Enable remote execution.
1. Set the multicast bind address to `127.0.0.1` on Windows or `0.0.0.0` on macOS/Linux.

!!! note "The FBX importer of Unreal"

    Since Unreal Engine 5.5, FBX files are imported by Interchange, which gives skeletal meshes from Blender the wrong size. Send to Unreal uses the older importer while it imports, so you don't have to change `DefaultEngine.ini` for it.

## First Run

Send to Unreal:

1. Open Blender and Unreal.
1. Put a test object in Blender's `Export` collection.
1. In Blender, run `Pipeline > Export > Send to Unreal`.
1. Confirm the asset appears in the Unreal project.

UE to Rigify:

1. Import or open a source rig.
1. Open the `UE to Rigify` panel in the 3D View sidebar.
1. Select the source rig and use the conversion workflow described in the [UE to Rigify quickstart](ue2rigify/introduction/quickstart.md).

## Next Steps

- Read the [Send to Unreal quickstart](send2ue/introduction/quickstart.md).
- Read the [UE to Rigify quickstart](ue2rigify/introduction/quickstart.md).
- Read [Blender 5 Rebuild](architecture/blender5-rebuild.md) for what changed since the last version.
- Read the [development notes](contributing/development.md) to work on the add-ons.
