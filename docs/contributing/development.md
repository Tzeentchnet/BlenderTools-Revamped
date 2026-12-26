# Development

These notes are for maintainers working directly in this fork. They are not a public contribution workflow.

## Getting Setup

The add-ons have no dependencies. Python 3.11 or newer is enough for the scripts and the tests:

```shell
git clone <this-repository-url>
cd BlenderTools
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

The requirements are for the documentation, releases, and code completion.

## Launching

```shell
python scripts/launch.py blender 5.3
python scripts/launch.py unreal 5.8
```

This opens Blender with the add-ons straight from the source code, and Unreal with the test project. The scripts look in the default install locations. Set `BLENDER_EXE_PATH` or `UNREAL_EXE_PATH` in a `.env` file in the root of the repository to use another path.

!!! note

    Remove installed versions of the add-ons first. Otherwise both versions are enabled at the same time.

## VSCode

1. Install the VSCode profile `scripts/resources/profiles/dev.code-profile`, with `> Profile Import Profile` in the command palette.
1. Press `CTRL+SHIFT+B` to launch Blender or Unreal, and choose the version.

![VSCode build task picker](../images/contributing/development/2.1.gif)

### Debugging

If you choose yes to debug, the application waits until you attach with `Python Debugger: Attach Blender` or `Python Debugger: Attach Unreal`.

![VSCode debugger attach actions](../images/contributing/development/2.2.png)

This needs `debugpy` for the version of Python that is inside the application. That is 3.13 for Blender 5.1 and newer, and 3.11 for Blender 5.0 and Unreal. `scripts/launch.py` shows how to install it when it is missing.

## Reloading your changes

Run this in the Script Editor of the Blender that you launched, to use the changed code without restarting:

```python
import dev_helpers
dev_helpers.reload_addon_source_code(['send2ue', 'ue2rigify'])
```

To try the add-ons the way users get them, package and install them as extensions:

```python
import dev_helpers
dev_helpers.install_addon_zips(['send2ue', 'ue2rigify'])
```

## Supporting a New Blender Version

1. Run the [Blender tests](testing.md#blender) with the new version.
1. Read the Python API changes in the release notes. For something that is useful but optional, add a [feature flag](../architecture/blender5-rebuild.md#feature-flags).
1. Add the version to `.github/workflows/tests.yml`, `.vscode/tasks.json`, and the support tables in the documentation.
