# Architecture

This section documents how the Blender Tools add-ons are organized, where the main runtime paths live, and why they are built this way.

<div class="grid cards" markdown>

-   **Code organization**

    Understand the shared add-on layout, registration pattern, resources, and tests.

    [Read code organization](code-organization.md)

-   **Send to Unreal pipeline**

    Follow validation, export, extension hooks, RPC, and Unreal import flow.

    [Read Send to Unreal pipeline](send2ue-pipeline.md)

-   **UE to Rigify pipeline**

    Review rig templates, modes, node mappings, and Rigify control generation.

    [Read UE to Rigify pipeline](ue2rigify-pipeline.md)

-   **Blender 5 rebuild**

    See what changed for Blender 5, how feature flags work, and what was tested.

    [Read about the rebuild](blender5-rebuild.md)

</div>

## System Map

```mermaid
flowchart LR
    Blender[Blender add-ons] --> Send2UE[Send to Unreal]
    Blender --> UE2Rigify[UE to Rigify]
    Send2UE --> Unreal[Unreal Editor]
    Send2UE --> Files[FBX and Alembic files]
    UE2Rigify --> Rigify[Rigify]
    UE2Rigify --> Templates[Rig templates]
    Templates --> Blender
    Files --> Unreal
```

!!! note "Source-first documentation"

    These pages describe the code that lives under `src/addons`. They intentionally avoid generated API reference for now so the docs build does not need to import Blender add-on modules outside Blender.

## Reading Order

Start with [Code Organization](code-organization.md), then read the pipeline page for the add-on you are changing. [Blender 5 Rebuild](blender5-rebuild.md) explains the decisions behind the current code.