# Getting Started

This page covers the practical setup path for this fork of Blender Tools. Use it to install packaged add-ons, configure Unreal for Send to Unreal, and set up a local development environment.

!!! warning "Upgrade status"

    This fork is actively validating Blender 5.x and Unreal Engine 5.7 compatibility. Treat those versions as the current targets until the upgrade plan records full runtime and release validation.

## What to Install

| Tool | Required for | Status |
| --- | --- | --- |
| Blender | Both add-ons | Blender 5.x is the active upgrade target. Existing add-on metadata may still reflect older supported versions until validation is complete. |
| Unreal Engine | Send to Unreal | Unreal Engine 5.7 is the active integration target. |
| Rigify | UE to Rigify | Required. Enable Blender's bundled Rigify add-on before using UE to Rigify. |
| Python Editor Script Plugin | Send to Unreal | Required in the Unreal project. Remote execution must also be enabled. |
| Alembic Groom Importer and Groom | Send to Unreal groom workflows | Optional unless you are sending groom assets. |
| Docker | Container integration tests | Optional. Install `requirements-container.txt` only for Docker-backed tests. |

## Install Packaged Add-ons

Validated builds should be installed from zip packages attached to this repository's Releases page.

Expected package names:

- `send2ue_extension_<version>.zip`
- `ue2rigify_extension_<version>.zip`
- `send2ue_<version>.zip`
- `ue2rigify_<version>.zip`

Use the `*_extension_<version>.zip` packages for Blender versions with Extension support. The non-extension package names are the legacy add-on zip layout and are kept during the compatibility transition.

Install either package in Blender:

1. Open Blender.
1. Go to `Edit > Preferences > Add-ons`.
1. Click `Install`.
1. Select the downloaded zip file.
1. Search for `Send to Unreal` or `UE to Rigify`.
1. Enable the add-on.

For UE to Rigify, also search for `Rigify` in Blender's add-ons list and enable it.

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

For Unreal Engine 5.5 and newer, the current FBX path expects Unreal's legacy FBX importer. Add this to the project's `DefaultEngine.ini` if imports route through Interchange unexpectedly:

```ini
[ConsoleVariables]
Interchange.FeatureFlags.Import.FBX=False
```

!!! note "FBX today, broader interchange later"

    Send to Unreal still uses FBX for mesh and animation workflows where that is the proven path. A goal of this fork is to evaluate newer Unreal Interchange, USD, Alembic, or other appropriate interchange paths so future workflows are not tied to FBX by default.

## First Run

Send to Unreal:

1. Open Blender and Unreal.
1. Put a test object in Blender's `Export` collection.
1. In Blender, run `Pipeline > Export > Send to Unreal`.
1. Confirm the asset appears in the Unreal project.

UE to Rigify:

1. Enable Blender's Rigify add-on.
1. Import or open a source rig.
1. Open the `UE to Rigify` panel in the 3D View sidebar.
1. Select the source rig and use the conversion workflow described in the [UE to Rigify quickstart](ue2rigify/introduction/quickstart.md).

## Development Setup

Use a Python virtual environment for docs, tests, and release tooling.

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

Useful commands:

```shell
.venv\Scripts\python.exe -m mkdocs serve
.venv\Scripts\python.exe -m mkdocs build --strict
.venv\Scripts\python.exe -m unittest tests/test_addon_manifests.py
.venv\Scripts\python.exe -m unittest tests/test_send2ue_utilities.py
```

## Project Goals

- Track current Blender and Unreal Engine releases instead of freezing around historical integration versions.
- Improve reliability and performance for repeated asset export, import, retargeting, and validation loops.
- Keep compatibility work isolated enough to compare against upstream history.
- Move away from FBX as the only practical interchange path where Unreal and Blender provide better modern alternatives.

## Next Steps

- Read the [Send to Unreal quickstart](send2ue/introduction/quickstart.md).
- Read the [UE to Rigify quickstart](ue2rigify/introduction/quickstart.md).
- Follow the active [UE 5.7 and Blender 5 upgrade plan](architecture/ue57-blender5-upgrade-plan.md).