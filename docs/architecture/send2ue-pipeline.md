# Send to Unreal Pipeline

Send to Unreal turns Blender scene data into Unreal assets through a staged pipeline: collect objects, validate settings, export files, call Unreal, then run post-import work. The Blender operator is intentionally thin at the UI boundary and delegates most workflow logic into `send2ue/core`.

```mermaid
flowchart LR
    Operator[Send2Ue operator] --> Queue[execution queue]
    Queue --> Validate[validations]
    Validate --> Filter[extension filters]
    Filter --> Export[FBX or Alembic export]
    Export --> Import[Unreal import]
    Import --> Post[post-import tasks]
    Post --> Report[status and logs]
```

## Main Runtime Path

| Area | Primary code | Role |
| --- | --- | --- |
| Operator | `src/addons/send2ue/operators.py` | Starts the operation, owns progress state, handles cancellation, and drives the modal queue. |
| Export orchestration | `src/addons/send2ue/core/export.py` | Builds asset data, runs extension hooks, and dispatches mesh, animation, and groom exports. |
| Validation | `src/addons/send2ue/core/validations.py` | Checks scene setup, export settings, Unreal project state, and workflow-specific requirements. |
| Extension loading | `src/addons/send2ue/core/extension.py` | Discovers built-in and user extension files, creates utility operators, and runs hook tasks. |
| Settings | `src/addons/send2ue/core/settings.py` | Loads, saves, and applies settings templates. |
| Unreal bridge | `src/addons/send2ue/dependencies/unreal.py` | Wraps Unreal Python calls used by import and post-import workflows. |

## Modal Operator and Queue

The `Send2Ue` operator uses Blender's modal operator pattern so long-running work can report progress and respond to cancellation. Export tasks are pushed through a queue, and the status bar is updated while assets are processed.

!!! tip "Keep UI and workflow separate"

    New workflow behavior should usually live in `core` modules or extension hooks. Operators should gather context, report results, and call the workflow layer.

## Validation Framework

`ValidationManager` discovers validation methods by naming convention and runs them before export. This keeps individual checks small while making the full preflight list easy to extend.

Common validation groups include:

- Export collection and object membership.
- Mesh, skeleton, material, texture, and LOD expectations.
- Unreal folder paths and project settings.
- Required Unreal plugins and remote execution setup.

## Extension Lifecycle

Extensions can participate at well-defined points instead of patching the main export path. Built-in extensions live under `src/addons/send2ue/resources/extensions` and user folders can be configured from add-on preferences.

| Hook group | Examples |
| --- | --- |
| Operation | `PRE_OPERATION`, `POST_OPERATION` |
| Validation | `PRE_VALIDATIONS`, `POST_VALIDATIONS` |
| Export | `PRE_MESH_EXPORT`, `POST_MESH_EXPORT`, `PRE_ANIMATION_EXPORT`, `POST_ANIMATION_EXPORT`, `PRE_GROOM_EXPORT`, `POST_GROOM_EXPORT` |
| Import | `PRE_IMPORT`, `POST_IMPORT` |
| Filtering | `FILTER_OBJECTS` |

??? note "Built-in extension examples"

    The packaged extensions cover affixes, combined assets, groom post-import assets, instance assets, collection-based folders, immediate parent names, and UE to Rigify integration.

## File Export

Send to Unreal currently relies on FBX for mesh and animation workflows and Alembic for groom workflows. The FBX code is isolated behind version-specific modules in `src/addons/send2ue/core/io`, with the Blender 4 path currently carrying the Blender 5 compatibility work until tests prove a separate Blender 5 module is needed.

## Unreal Communication

The Unreal path combines two communication layers:

1. Unreal remote execution bootstraps Python execution inside the editor with UDP discovery and a TCP command channel.
2. The local RPC layer exposes repeatable Blender and Unreal calls with traceback and exception marshalling.

```mermaid
sequenceDiagram
    participant B as Blender
    participant R as Remote execution
    participant U as Unreal Editor
    participant P as RPC server
    B->>R: discover Unreal Python endpoint
    R->>U: execute bootstrap script
    U->>P: start Unreal RPC server
    B->>P: import asset and run post-import calls
    P-->>B: result or remote traceback
```

## Change Checklist

When changing this pipeline, update or add tests for the affected asset type, extension point, or Unreal API surface. Record Blender 5.x and Unreal Engine 5.7 compatibility status in the [upgrade plan](ue57-blender5-upgrade-plan.md) when the behavior affects release readiness.