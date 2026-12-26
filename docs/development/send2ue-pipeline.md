# Send to Unreal Pipeline

Send to Unreal turns Blender scene data into Unreal assets through a staged pipeline: collect objects, validate settings, export files, call Unreal, then run post-import work. The Blender operator is intentionally thin at the UI boundary and delegates most workflow logic into `send2ue/core`.

```mermaid
flowchart TD
    Operator[Send2Ue operator] --> Validate[validations]
    Validate --> Filter[extension filters]
    Filter --> Queue[execution queue]
    Queue --> Export[FBX or Alembic export of all assets]
    Export --> Import[Unreal import of all assets]
    Import --> Post[post-operation tasks]
    Post --> Report[status and logs]
```

## Main parts

| Area | Primary code | Role |
| --- | --- | --- |
| Operator | `src/addons/send2ue/operators.py` | Starts the operation, owns progress state, handles cancellation, and drives the modal queue. |
| Export orchestration | `src/addons/send2ue/core/export.py` | Builds asset data, runs extension hooks, and dispatches mesh, animation, and groom exports. |
| Validation | `src/addons/send2ue/core/validations.py` | Checks scene setup, export settings, Unreal project state, and workflow-specific requirements. |
| Extension loading | `src/addons/send2ue/core/extension.py` | Discovers built-in and user extension files, creates utility operators, and runs hook tasks. |
| Settings | `src/addons/send2ue/core/settings.py` | Loads, saves, and applies settings templates. |
| Unreal bridge | `src/addons/send2ue/dependencies/unreal.py` | Wraps Unreal Python calls used by import and post-import workflows. |

## Operator and queue

The `Send2Ue` operator uses Blender's modal operator pattern so long-running work can report progress and respond to cancellation. Export tasks are pushed through a queue, and the status bar is updated while assets are processed.

> [!TIP]
> New workflow behavior should usually live in `core` modules or extension hooks. Operators should gather context, report results, and call the workflow layer.

## Validations

`ValidationManager` discovers validation methods by naming convention and runs them before export. This keeps individual checks small while making the full preflight list easy to extend.

Common validation groups include:

- Export collection and object membership.
- Mesh, skeleton, material, texture, and LOD expectations.
- Unreal folder paths and project settings.
- Required Unreal plugins and remote execution setup.

## Extensions

Extensions can participate at well-defined points instead of patching the main export path. Built-in extensions live under `src/addons/send2ue/resources/extensions` and user folders can be configured from add-on preferences.

| Hook group | Examples |
| --- | --- |
| Operation | `PRE_OPERATION`, `POST_OPERATION` |
| Validation | `PRE_VALIDATIONS`, `POST_VALIDATIONS` |
| Export | `PRE_MESH_EXPORT`, `POST_MESH_EXPORT`, `PRE_ANIMATION_EXPORT`, `POST_ANIMATION_EXPORT`, `PRE_GROOM_EXPORT`, `POST_GROOM_EXPORT` |
| Import | `PRE_IMPORT`, `POST_IMPORT` |
| Filtering | `FILTER_OBJECTS` |

See [Writing extensions](../send2ue/writing-extensions.md) for the order of the hooks, and [Included extensions](../send2ue/extensions.md) for the ones that come with the add-on.

## File export

Meshes and animations are sent as FBX files, and grooms as Alembic files. `core/fbx.py` uses the FBX exporter that ships with Blender, and replaces only a few of its functions during an export: for the scale of Unreal, the name of the root bone, and the origin of the object. When a new Blender version changes one of these functions, the tests in `tests/blender` fail.

## Connection with Unreal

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

## When you change something

When changing this pipeline, add tests for the affected asset type, extension point, or Unreal API. Code in `dependencies/unreal.py` can only be tested with a real Unreal Editor, so run `tests/run_integration.py` as well.
