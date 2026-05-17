# Blender Tools

Blender Tools is a collection of Blender add-ons for game-development workflows between Blender and Unreal Engine.

This fork is focused on modernizing the tools for Blender 5.x and Unreal Engine 5.7 while keeping the existing workflows usable during the transition. It is derived from Epic Games' original [BlenderTools](https://github.com/EpicGamesExt/BlenderTools) repository and includes work carried forward by Poly Hammer, JoshQuake, and community contributors. This fork is independently maintained and is not affiliated with Epic Games.

The current upgrade status is tracked in [docs/architecture/ue57-blender5-upgrade-plan.md](docs/architecture/ue57-blender5-upgrade-plan.md).

## Project Status

This branch is an active compatibility upgrade, not a final support declaration. Blender 5.x and Unreal Engine 5.7 are the primary targets, but release claims should follow the validation work recorded in the upgrade plan.

| Area | Status |
| --- | --- |
| Blender | Blender 5.x compatibility work is in progress. |
| Unreal Engine | Unreal Engine 5.7 is the target integration version. |
| Send to Unreal | Static mesh and shape-key FBX smoke coverage has started under Blender 5.1. |
| UE to Rigify | Blender 5 validation is still pending. |
| Releases | Use validated legacy or Blender extension zip packages from this repository's Releases page when available. |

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
| Blender | Blender 5.x is the active upgrade target. Existing metadata may still reflect older supported versions until validation is complete. |
| Unreal Engine | Unreal Engine 5.7 is the active integration target. |
| Rigify | Required for UE to Rigify. Enable Blender's bundled Rigify add-on before using UE to Rigify. |
| Unreal Python | Required for Send to Unreal. Enable Python Editor Script Plugin and remote execution in the Unreal project. |
| Docker | Optional. Only needed for Docker-backed integration tests. |

## Installation

### Install a Packaged Add-on

1. Download the latest validated add-on zip from this repository's Releases page.
   - Modern Blender extension packages are named like `send2ue_extension_<version>.zip` and `ue2rigify_extension_<version>.zip`.
   - Legacy add-on packages are named like `send2ue_<version>.zip` and `ue2rigify_<version>.zip`.
2. Open Blender.
3. Go to `Edit > Preferences > Add-ons`.
4. Click `Install` and select the downloaded zip file.
5. Search for `Send to Unreal` or `UE to Rigify` and enable the add-on.
6. For UE to Rigify, also enable Blender's built-in `Rigify` add-on.

### Configure Unreal for Send to Unreal

In the Unreal project you want to send assets to:

1. Open `Edit > Plugins`.
2. Enable `Python Editor Script Plugin`.
3. Ensure `Editor Scripting Utilities` is enabled.
4. For groom workflows, enable `Alembic Groom Importer` and `Groom`.
5. Restart Unreal if prompted.
6. Open `Edit > Project Settings`, search for `python`, and enable remote execution.
7. Use `127.0.0.1` as the multicast bind address on Windows, or `0.0.0.0` on macOS/Linux.

For Unreal Engine 5.5 and newer, the current FBX path expects the legacy FBX importer. Add this to the project's `DefaultEngine.ini` if needed:

```ini
[ConsoleVariables]
Interchange.FeatureFlags.Import.FBX=False
```

## Development Setup

```shell
git clone <this-repository-url>
cd BlenderTools
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

For Docker-backed integration tests, install the optional container requirements:

```shell
.venv\Scripts\python.exe -m pip install -r requirements-container.txt
```

Useful validation commands:

```shell
.venv\Scripts\python.exe -m mkdocs build --strict
.venv\Scripts\python.exe -m unittest tests/test_addon_manifests.py
.venv\Scripts\python.exe -m unittest tests/test_send2ue_utilities.py
```

## Documentation

- [Getting Started](docs/getting-started.md)
- [Send to Unreal](docs/send2ue/index.md)
- [UE to Rigify](docs/ue2rigify/index.md)
- [Architecture](docs/architecture/index.md)
- [Maintainer testing notes](docs/contributing/testing.md)
- [UE 5.7 and Blender 5 upgrade plan](docs/architecture/ue57-blender5-upgrade-plan.md)

## Attribution

Blender Tools originated in Epic Games' BlenderTools project. This fork preserves that lineage and includes maintenance work from Poly Hammer, JoshQuake, and community contributors while continuing independently for the current Blender and Unreal compatibility effort.

## License

This project is distributed under the [MIT License](LICENSE.md).


