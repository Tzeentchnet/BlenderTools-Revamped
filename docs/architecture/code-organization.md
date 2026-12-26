# Code Organization

The repository keeps both Blender add-ons under `src/addons`. Each add-on owns its runtime package, resources, UI modules, and release notes, while the top-level `tests` folder exercises shared workflows.

```txt
src/addons/
├── send2ue/
│   ├── core/
│   ├── dependencies/
│   ├── resources/
│   ├── ui/
│   ├── __init__.py
│   ├── blender_manifest.toml
│   ├── constants.py
│   ├── operators.py
│   └── properties.py
└── ue2rigify/
    ├── core/
    ├── resources/
    ├── settings/
    ├── ui/
    ├── __init__.py
    ├── blender_manifest.toml
    ├── constants.py
    ├── operators.py
    └── properties.py
```

## Shared Add-on Shape

| Layer | Purpose |
| --- | --- |
| `__init__.py` | Registers and unregisters everything, in a fixed order. |
| `blender_manifest.toml` | The name, version and permissions of the extension, and which files are packaged. This is the only place with the version. |
| `operators.py` | Blender operator entry points that gather context and dispatch into core code. |
| `properties.py` | `PropertyGroup` definitions for settings, scene state, or runtime UI state. |
| `constants.py` | Enum-like values, naming conventions, resource folder names, and add-on identifiers. |
| `core/` | Workflow logic that should stay independent from panel drawing wherever possible. |
| `ui/` | Panels, dialogs, menus, file browsers, and add-on preferences. |
| `resources/` | Default templates, settings, extensions, rig templates, and packaged data. |

## Registration Pattern

Both add-ons keep registration explicit and ordered. Properties are registered before operators or panels that read them, and unregister functions reverse the shape so Blender can unload the add-on cleanly during development.

=== "Send to Unreal"

    Send to Unreal registers properties, operators, header menus, add-on preferences, load handlers, and a timer for the setup that needs a scene. With `SEND2UE_DEV=1`, errors are raised in the console instead of shown in a dialog.

=== "UE to Rigify"

    UE to Rigify registers scene properties, add-on preferences, panels, operators, node classes, and handlers for undo and loading files. With `UE2RIGIFY_DEV=1`, errors are raised in the console instead of shown in a dialog.

!!! warning "Rules for extensions"

    Blender reports extensions that add their folder to `sys.path` or add top level modules. Always use relative imports inside the add-ons. `send2ue/core/public_api.py` lets the extension files of users import from `send2ue` without breaking these rules.

## Shared Files

Extensions can't import code from each other, so `core/actions.py` and `core/features.py` are the same in both add-ons. After a change, copy the file to the other add-on. A test fails when they are different.

| File | Purpose |
| --- | --- |
| `core/actions.py` | Everything about actions, slots, layers and NLA strips. Don't use `action.layers` or `action_slot` anywhere else. |
| `core/features.py` | [Feature flags](blender5-rebuild.md#feature-flags) for newer Blender versions. |

## State and Resources

Send to Unreal uses add-on preferences for RPC and extension folders, window-manager properties for active progress state, and resource JSON files for default settings templates.

UE to Rigify stores the source rig, template, and mode in the scene, together with what has to be restored when the mode ends. The shipped templates are in `resources/rig_templates` and are never changed.

Files that belong to the user, like templates, are kept in the folder that `bpy.utils.extension_path_user` gives. The folder of the add-on itself is replaced by every update.

## Tests

```mermaid
flowchart TD
    Source[src/addons] --> Unit[tests/unit: Python only]
    Source --> Blender[tests/blender: Blender in the background]
    Source --> Integration[tests/run_local.py: Blender and Unreal]
```

Put a test at the first level that can show the problem. See [Testing](../contributing/testing.md) for how to run them.
