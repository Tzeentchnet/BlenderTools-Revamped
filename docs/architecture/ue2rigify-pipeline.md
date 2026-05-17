# UE to Rigify Pipeline

UE to Rigify builds a control workflow around a source rig, generated Rigify controls, and saved node mappings. Its architecture is centered on rig templates, mode transitions, and node data that describes how bones drive each other.

```mermaid
flowchart TD
    Source[source rig] --> Template[rig template]
    Template --> Metarig[metarig]
    Metarig --> Rigify[Rigify generation]
    Rigify --> Control[control rig]
    Source --> Nodes[node mappings]
    Nodes --> Constraints[constraints and keyframes]
    Control --> Constraints
```

## Main Runtime Path

| Area | Primary code | Role |
| --- | --- | --- |
| Properties | `src/addons/ue2rigify/properties.py` | Stores selected rigs, modes, template paths, bake options, and saved node/link data. |
| Operators | `src/addons/ue2rigify/operators.py` | Exposes conversion, baking, template save/load, node creation, and mode switching commands. |
| Templates | `src/addons/ue2rigify/core/templates.py` | Copies, loads, exports, imports, and lists rig templates. |
| Scene state | `src/addons/ue2rigify/core/scene.py` | Switches modes, updates rig constraints, tracks keyframes, and coordinates scene changes. |
| Nodes | `src/addons/ue2rigify/core/nodes.py` | Creates node trees, sockets, links, and visual mapping helpers. |
| UI | `src/addons/ue2rigify/ui` | Provides 3D View, Node Editor, exporter, and add-on preference panels. |

## Modes

UE to Rigify works through a set of rig states. Each mode changes which rigs, constraints, node sockets, and controls are active.

| Mode | Purpose |
| --- | --- |
| `SOURCE` | Work with the original imported rig. |
| `METARIG` | Align or edit the generated metarig before control-rig generation. |
| `FK_TO_SOURCE` | Map Rigify FK controls back to source bones. |
| `SOURCE_TO_DEFORM` | Map source bones into deform bones used by the control rig. |
| `CONTROL` | Animate and bake from the generated control rig. |

!!! note "Mode-aware nodes"

    Node socket inputs and outputs are generated from the active mode, so node behavior should be reviewed alongside mode switching in `core/scene.py`.

## Template System

Templates are stored by Blender generation under `src/addons/ue2rigify/resources/rig_templates`. Each template can include a `metarig.py`, source-to-deform node data, FK-to-source node data, link data, and control metadata.

=== "Packaged templates"

    Packaged templates cover Unreal mannequin variants, UEFN mannequin data, and MetaHuman-oriented workflows where available.

=== "User templates"

    Users can save, export, import, and remove templates through operators and add-on preferences. Saved JSON data keeps node and link mappings portable.

## Node Mapping

The node editor is the visual representation of rig relationships. Node data is generated from selected bones and saved as JSON, while links describe how transforms should move between source, deform, FK, and control structures.

```mermaid
sequenceDiagram
    participant User
    participant UI as Node UI
    participant Nodes as core/nodes.py
    participant Scene as core/scene.py
    participant Rig as Rig objects
    User->>UI: create or link selected bones
    UI->>Nodes: build nodes and sockets
    Nodes->>Scene: update mapping state
    Scene->>Rig: apply constraints or keyframes
```

## Blender 5.x Compatibility Areas

The main Blender 5.x review areas are Rigify template compatibility, bone collections, custom bone shape scale APIs, action and NLA behavior, constraints, and node tree behavior. Track compatibility decisions and verification results in the [upgrade plan](ue57-blender5-upgrade-plan.md).