# Development

How to work on the add-ons, and how they are built.

| Page | About |
| --- | --- |
| [Code organization](code-organization.md) | Where everything is, and the rules for the code |
| [Send to Unreal pipeline](send2ue-pipeline.md) | Validation, export, extensions, and the connection with Unreal |
| [UE to Rigify pipeline](ue2rigify-pipeline.md) | Modes, templates, and links between bones |
| [Testing](testing.md) | The three groups of tests |
| [Releasing](releasing.md) | Versions and releases |
| [Blender 5 rebuild](blender5-rebuild.md) | What changed for Blender 5 and why, and the feature flags |

```mermaid
flowchart LR
    Send2UE[Send to Unreal] --> Files[FBX and Alembic files] --> Unreal[Unreal Editor]
    Send2UE -- Python calls --> Unreal
    UE2Rigify[UE to Rigify] --> Rigify
    Templates[Rig templates] <--> UE2Rigify
    Send2UE -. syncs the animation .-> UE2Rigify
```

## Setup

The add-ons, scripts and tests only need Python 3.11 or newer, without any packages. You don't need containers or access to other repositories.

```shell
git clone https://github.com/Tzeentchnet/BlenderTools.git
cd BlenderTools
```

Code completion for `bpy` in your editor is the only thing that needs a package:

```shell
python -m venv .venv
.venv\Scripts\python.exe -m pip install fake-bpy-module-5.2
```

## Launching

```shell
python scripts/launch.py blender 5.3
python scripts/launch.py unreal 5.8
```

This opens Blender with the add-ons straight from the source code, and Unreal with the test project. The script looks in the default install folders. For other folders or another Unreal project, make a file with the name `.env` in the root of the repository, with the lines that you need:

```ini
BLENDER_EXE_PATH=D:/Blender/blender.exe
UNREAL_EXE_PATH=D:/UE_5.8/Engine/Binaries/Win64/UnrealEditor.exe
UNREAL_PROJECT_PATH=D:/MyProject/MyProject.uproject
```

> [!NOTE]
> Remove installed versions of the add-ons first. Otherwise both versions are enabled at the same time.

## Visual Studio Code

1. Choose `Profiles: Import Profile...` in the command palette, and select `scripts/resources/profiles/dev.code-profile`.
2. Press `Ctrl+Shift+B` to launch Blender or Unreal, and choose the version.

To debug, choose `yes` when it asks for it. The application then waits until you start `Python Debugger: Attach Blender` or `Python Debugger: Attach Unreal` in the `Run and Debug` view. This needs `debugpy` for the version of Python that is inside the application: 3.13 for Blender 5.1 and newer, and 3.11 for Blender 5.0 and Unreal. `scripts/launch.py` shows how to install it when it is missing.

## Reloading your changes

Run this in the text editor of the Blender that you launched, to use the changed code without restarting:

```python
import dev_helpers
dev_helpers.reload_addon_source_code(['send2ue', 'ue2rigify'])
```

To try the add-ons the way users get them, package and install them as extensions:

```python
import dev_helpers
dev_helpers.install_addon_zips(['send2ue', 'ue2rigify'])
```

## Supporting a new Blender version

1. Run the [Blender tests](testing.md#blender) with the new version.
2. Read the Python API changes in its release notes. For something that is useful but optional, add a [feature flag](blender5-rebuild.md#feature-flags).
3. Add the version to `.github/workflows/tests.yml`, `.vscode/tasks.json`, and the support tables in the documentation.

## Documentation

The documentation is Markdown that GitHub shows, so there is nothing to build. Use GitHub's own syntax for [alerts](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax#alerts) and [diagrams](https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/creating-diagrams), and relative links to other pages. The images are in `docs/images`, in a folder for each add-on. The tests fail when a link, heading or image doesn't exist, or when an image isn't used.
