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
| `__init__.py` | Blender metadata, module registration, unregister symmetry, and development reload support. |
| `blender_manifest.toml` | Blender Extension metadata for modern package installs. Keep it in sync with `bl_info`. |
| `operators.py` | Blender operator entry points that gather context and dispatch into core code. |
| `properties.py` | `PropertyGroup` definitions for settings, scene state, or runtime UI state. |
| `constants.py` | Enum-like values, naming conventions, resource folder names, and add-on identifiers. |
| `core/` | Workflow logic that should stay independent from panel drawing wherever possible. |
| `ui/` | Panels, dialogs, menus, file browsers, and add-on preferences. |
| `resources/` | Default templates, settings, extensions, rig templates, and packaged data. |

## Registration Pattern

Both add-ons keep registration explicit and ordered. Properties are registered before operators or panels that read them, and unregister functions reverse the shape so Blender can unload the add-on cleanly during development.

=== "Send to Unreal"

    Send to Unreal registers properties, operators, header menus, add-on preferences, persistent load handlers, and timer-based setup. Development reload can be enabled with `SEND2UE_DEV`.

=== "UE to Rigify"

    UE to Rigify registers scene properties, add-on preferences, 3D View panels, operators, node classes, and template helpers. Development reload can be enabled with `UE2RIGIFY_DEV`.

!!! warning "Blender version metadata"

    Do not bump `bl_info["blender"]` to Blender 5 until the [upgrade plan](ue57-blender5-upgrade-plan.md) records successful add-on registration and workflow validation.

!!! note "Legacy and extension metadata"

    The add-ons currently keep both `bl_info` and `blender_manifest.toml`. `bl_info` remains the legacy add-on registration metadata, while the manifest enables modern Blender Extension packages. Manifest consistency is covered by the add-on manifest tests.

## State and Resources

Send to Unreal uses add-on preferences for RPC and extension folders, window-manager properties for active progress state, and resource JSON files for default settings templates.

UE to Rigify stores scene-level rig state, selected modes, template paths, node/link data, bake options, and runtime context. Its packaged rig templates are versioned by Blender generation under `resources/rig_templates`.

## Tests

The `tests` folder contains local unit tests, integration entry points, generated test files, and helper utilities. The current upgrade path uses focused local tests first, Blender FBX smoke coverage next, then host or container integration tests once Blender and Unreal instances are available.

```mermaid
flowchart TD
    Source[src/addons] --> Local[local unit tests]
    Source --> Blender[Blender smoke tests]
    Source --> Integration[host or container integration tests]
    Local --> Release[release readiness]
    Blender --> Release
    Integration --> Release
```