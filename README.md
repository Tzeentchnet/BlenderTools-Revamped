# Blender Tools Revamped

![What's new in Send to Unreal 3.0.0 and UE to Rigify 2.0.0, as listed in their release notes](docs/images/notifications/whats-new-3.0.0.png)

Blender Tools Revamped is a collection of Blender add-ons for game-development workflows between Blender and Unreal Engine.

This fork is for Blender 5 and Unreal Engine 5.7 and newer. It is derived from Epic Games' original [BlenderTools](https://github.com/EpicGamesExt/BlenderTools) repository and includes work carried forward by Poly Hammer, JoshQuake, and community contributors. This fork is maintained by [TzeentchNet](https://github.com/Tzeentchnet) and is not affiliated with Epic Games.

## Support

| | Supported | Tested with |
| --- | --- | --- |
| Blender | 5.0 and newer | 5.0, 5.1, 5.2 LTS, 5.3 |
| Unreal Engine | 5.7 and newer | 5.8 |

Newer parts of the Blender API are used when they are there, and can be turned off. For Blender 3.6 or 4.x, use Send to Unreal 2.6.8 and UE to Rigify 1.7.6. [Blender 5 Rebuild](docs/development/blender5-rebuild.md) lists what changed and how it was tested.

## Add-ons

### Send to Unreal

Sends meshes, skeletal meshes, animations and hair to an open Unreal Editor with one click, with their LODs, collisions and sockets.

| In Blender | After `Push Assets`, in Unreal |
| --- | --- |
| ![Crates and barrels in Blender](docs/images/send2ue/blender-props.jpg) | ![The same crates and barrels in an Unreal level](docs/images/send2ue/unreal-props.jpg) |

[Quickstart](docs/send2ue/quickstart.md) · [Documentation](docs/send2ue/README.md)

### UE to Rigify

Animates characters from Unreal with the controls of Blender's [Rigify](https://docs.blender.org/manual/en/latest/addons/rigging/rigify/index.html) add-on, and bakes the result back to the original rig.

![The Unreal mannequin with a Rigify control rig](docs/images/ue2rigify/control-rig.jpg)

[Quickstart](docs/ue2rigify/quickstart.md) · [Documentation](docs/ue2rigify/README.md)

## Installation

1. Remove older versions of the add-ons from Blender.
2. Download `send2ue-<version>.zip` or `ue2rigify-<version>.zip` from the [Releases page](https://github.com/Tzeentchnet/BlenderTools-Revamped/releases).
3. Drag the zip file into Blender, or use `Edit > Preferences > Get Extensions > Install from Disk`.

UE to Rigify needs Rigify, which ships with Blender. Send to Unreal needs two plugins and one setting in your Unreal project. [Getting started](docs/getting-started.md) shows how to turn them on.

## Documentation

- [All pages](docs/README.md)
- [Getting started](docs/getting-started.md)
- [Send to Unreal](docs/send2ue/README.md)
- [UE to Rigify](docs/ue2rigify/README.md)
- [Development](docs/development/README.md)

## Goals

1. Keep the add-ons working with current Blender and Unreal Engine releases.
2. Make repeated export, import, retargeting and validation work reliable and fast.
3. Depend less on FBX. It is still used where it is needed, but Interchange, USD and Alembic may replace it as they mature.
4. Stay standalone: Blender, Unreal and Python are all that you need to use, change and test the add-ons.

## Development

```shell
git clone https://github.com/Tzeentchnet/BlenderTools-Revamped.git
cd BlenderTools-Revamped
python -m unittest discover --start-directory tests/unit
blender --background --factory-startup --python-exit-code 1 --python tests/blender/run.py -- --addon send2ue
python scripts/create_release.py --package-only
```

There are no packages to install. See [Development](docs/development/README.md) and [Testing](docs/development/testing.md) for more.

## Attribution

Blender Tools Revamped originated in Epic Games' BlenderTools project. This fork preserves that lineage and includes maintenance work from Poly Hammer, JoshQuake, and community contributors while continuing independently for the current Blender and Unreal compatibility effort.

## License

This project is distributed under the [MIT License](LICENSE.md).
