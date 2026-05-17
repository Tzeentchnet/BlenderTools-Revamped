# Development

These notes are for maintainers working directly in this fork. They are not a public contribution workflow.

!!! note "Current targets"

    This fork is validating Blender 5.x and Unreal Engine 5.7. Use Blender 5.0 and Unreal 5.7 for the default local launch and test flows unless you are explicitly checking a bridge version. The add-on `bl_info["blender"]` metadata still reports Blender 3.6 until the Blender 5 validation work in the [upgrade plan](../architecture/ue57-blender5-upgrade-plan.md) is complete.

## Getting Setup

Clone this repository and create a Python environment for the tooling:

```shell
git clone <this-repository-url>
cd BlenderTools
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## VSCode
The repo contains the tasks, launch actions, and settings for developing with VSCode. To get setup do the following:

### Setup
1. Install the VSCode profile under `scripts/resources/profiles/dev.code-profile`. You can do this by typing `> Profile Import Profile` in the command palette. This will give you the VSCode extensions used by this workspace.
1. Close and re-open VSCode
1. Type `> Python: Create Environment`, hit enter and choose `Venv`, then check the box to install `requirements.txt`.
1. Close and re-open your integrated terminal in vscode and ensure that you now have a `(.venv)` prefixing your shell. If you do, you are all setup and ready to go!

### Build Tasks
The VSCode project has build tasks for launching your apps. It is highly recommended that you launch Blender and Unreal through these, since they will ensure you have the dev dependencies in your python environment for reloading code and debugging. To do this move your cursor over the integrated terminal and press the hot keys `CTRL+SHIFT+B`. When prompted during upgrade validation, choose Blender 5.0 and Unreal 5.7.

![VSCode build task picker](../images/contributing/development/2.1.gif)

!!! note
    If you choose yes to debug, the app will hang until you attach to it via debugpy in VSCode. (See Launch Actions)

!!! note
    The launch scripts look for the unreal and blender executables in their default locations. You can override the exe paths by setting
    the `UNREAL_EXE_PATH` and `BLENDER_EXE_PATH` variables in a `.env` file in the repo root.

### Launch Actions
Several launch actions have been created for debugging. Use the `Python Debugger: Attach Blender` or `Python Debugger: Attach Unreal` to attach to the apps after they have been launched from the build tasks and have logged that they are waiting for the debugger to attach. There are also a few other debug configurations for the test cases as well.

![VSCode debugger attach actions](../images/contributing/development/2.2.png)

## Reloading your changes
While developing, you will want to be able to rapidly test your new changes. You can do this by running this script in
the Blender Script Editor.

!!! note
  
    If you did not launch from VSCode, change `<your-repo-location>` to match the absolute path to the scripts folder in your local project. Running this script reloads the addon code.


```python
import sys
sys.path.append(r'C:\<your-repo-location>\BlenderTools\scripts')
import dev_helpers
dev_helpers.reload_addon_source_code(['send2ue', 'ue2rigify'])
```

In most cases you can get away with running `dev_helpers.reload_addon_source_code`, which reloads your addon code without restarting blender.


## Code Structure

The architecture notes now own the plugin code overview. Start with [Code Organization](../architecture/code-organization.md), then read [Send to Unreal Pipeline](../architecture/send2ue-pipeline.md) or [UE to Rigify Pipeline](../architecture/ue2rigify-pipeline.md) for workflow-specific internals.
