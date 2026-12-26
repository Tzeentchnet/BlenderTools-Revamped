# Blender Tools

Blender Tools is a collection of Blender add-ons for game-development workflows between Blender and Unreal Engine.

This fork is for Blender 5 and Unreal Engine 5.7 and newer. It is derived from Epic Games' original [BlenderTools](https://github.com/EpicGamesExt/BlenderTools) repository and includes work carried forward by Poly Hammer, JoshQuake, and community contributors. This fork is independently maintained and is not affiliated with Epic Games.

## Support

| | Supported | Tested with |
| --- | --- | --- |
| Blender | 5.0 and newer | 5.0, 5.1, 5.2 LTS, 5.3 |
| Unreal Engine | 5.7 and newer | 5.8 |

Newer parts of the Blender API are used when they are there, and can be turned off. For Blender 3.6 or 4.x, use Send to Unreal 2.6.8 and UE to Rigify 1.7.6. [Blender 5 Rebuild](docs/architecture/blender5-rebuild.md) lists what changed and how it was tested.

## Goals

1. Keep Blender Tools current with the latest practical Blender and Unreal Engine releases.
2. Improve reliability and performance for repeated export, import, retargeting, and validation workflows.
3. Reduce long-term dependence on FBX as the primary interchange path. Current workflows still use FBX where required, but this fork should evaluate newer Unreal Interchange, USD, Alembic, or other appropriate formats as the tools mature.
4. Keep fork-specific compatibility work easy to review against upstream history.

## Add-ons

### Send to Unreal

![Send to Unreal preview](docs/images/send2ue/4.gif)

Send to Unreal sends Blender assets to an open Unreal Editor instance and can infer asset type from the contents of an `Export` collection.

Supported workflow areas include:

- Static meshes
- Skeletal meshes
- Animation sequences
- Grooms
- LODs, collisions, sockets, and settings templates

Read the [Send to Unreal docs](docs/send2ue/index.md).

### UE to Rigify

![UE to Rigify preview](docs/images/ue2rigify/2.png)

UE to Rigify is a node-based retargeting system for Blender's [Rigify](https://docs.blender.org/manual/en/latest/addons/rigging/rigify/index.html) add-on. It helps drive source rigs with Rigify controls and author animation on Unreal marketplace assets and other character rigs.

Read the [UE to Rigify docs](docs/ue2rigify/index.md).

## Requirements

| Requirement | Notes |
| --- | --- |
| Blender | 5.0 or newer |
| Unreal Engine | 5.7 or newer, for Send to Unreal. Enable the Python Editor Script Plugin and remote execution in the project. |
| Rigify | For UE to Rigify. It ships with Blender, and the panel has a button to enable it. |

## Installation

1. Remove older versions of the add-ons from Blender.
2. Download `send2ue-<version>.zip` or `ue2rigify-<version>.zip` from the Releases page of this repository.
3. Drag the zip file into Blender, or use `Edit > Preferences > Get Extensions > Install from Disk`.

### Configure Unreal for Send to Unreal

In the Unreal project you want to send assets to:

1. Open `Edit > Plugins`.
2. Enable `Python Editor Script Plugin`.
3. Ensure `Editor Scripting Utilities` is enabled.
4. For groom workflows, enable `Alembic Groom Importer` and `Groom`.
5. Restart Unreal if prompted.
6. Open `Edit > Project Settings`, search for `python`, and enable remote execution.
7. Use `127.0.0.1` as the multicast bind address on Windows, or `0.0.0.0` on macOS/Linux.

## Development

```shell
git clone <this-repository-url>
cd BlenderTools
python -m unittest discover --start-directory tests/unit
blender --background --factory-startup --python-exit-code 1 --python tests/blender/run.py -- --addon send2ue
python scripts/create_release.py --package-only
```

See [Development](docs/contributing/development.md) and [Testing](docs/contributing/testing.md) for more.

## Documentation

- [Getting Started](docs/getting-started.md)
- [Send to Unreal](docs/send2ue/index.md)
- [UE to Rigify](docs/ue2rigify/index.md)
- [Architecture](docs/architecture/index.md)
- [Maintainer testing notes](docs/contributing/testing.md)
- [Blender 5 Rebuild](docs/architecture/blender5-rebuild.md)

## Attribution

Blender Tools originated in Epic Games' BlenderTools project. This fork preserves that lineage and includes maintenance work from Poly Hammer, JoshQuake, and community contributors while continuing independently for the current Blender and Unreal compatibility effort.

## License

This project is distributed under the [MIT License](LICENSE.md).
