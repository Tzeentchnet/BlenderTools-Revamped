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
| Properties | `src/addons/ue2rigify/properties.py` | Stores the source rig, template, mode, bake options, and the state to restore. |
| Operators | `src/addons/ue2rigify/operators.py` | Exposes conversion, baking, template save/load, node creation, and mode switching commands. |
| Templates | `src/addons/ue2rigify/core/templates.py` | Lists, loads, saves, exports, and imports rig templates. |
| Modes | `src/addons/ue2rigify/core/modes.py` | Checks if a mode is possible, cleans up the last one, and sets up the new one. |
| Constraints | `src/addons/ue2rigify/core/constraints.py` | Links the bones of two rigs, taking the difference between their rest poses into account. |
| Baking | `src/addons/ue2rigify/core/baking.py` | Copies animation from one rig to the other. |
| Viewport | `src/addons/ue2rigify/core/viewport.py` | Changes how the rigs are shown, and restores the settings of the user. |
| Nodes | `src/addons/ue2rigify/core/nodes.py` | Creates node trees, sockets, links, and visual mapping helpers. |
| UI | `src/addons/ue2rigify/ui` | Provides 3D View, Node Editor, and add-on preference panels. |

## Modes

UE to Rigify works through a set of rig states. Each mode changes which rigs, constraints, node sockets, and controls are active.

| Mode | Purpose |
| --- | --- |
| `SOURCE` | Work with the original imported rig. |
| `METARIG` | Align or edit the generated metarig before control-rig generation. |
| `FK_TO_SOURCE` | Map Rigify FK controls back to source bones. |
| `SOURCE_TO_DEFORM` | Map source bones into deform bones used by the control rig. |
| `CONTROL` | Animate and bake from the generated control rig. |

!!! note "Changing modes"

    Going to another mode always goes through the source mode, which removes the generated rigs and restores the scene. What has to be restored is saved in the scene as JSON. So it also works after the file was saved and opened again, and with undo.

## Template System

The shipped templates are in `src/addons/ue2rigify/resources/rig_templates`, and work in Blender 5.0 and newer. Each template can include a `metarig.py`, source-to-deform node data, FK-to-source node data, link data, and control metadata.

=== "Packaged templates"

    Packaged templates cover Unreal mannequin variants, UEFN mannequin data, and MetaHuman-oriented workflows where available.

=== "User templates"

    Users can save, export, import, and remove templates through operators and add-on preferences. A saved change to a shipped template becomes a copy in the folder of the user, which is used instead of the original.

## Node Mapping

The node editor shows how the rigs are linked. Every socket stands for a bone, and every link becomes a constraint. Changes are applied a moment later by a timer, because Blender doesn't allow changes to the scene while it updates a node tree.

```mermaid
sequenceDiagram
    participant User
    participant Nodes as core/nodes.py
    participant Templates as core/templates.py
    participant Constraints as core/constraints.py
    User->>Nodes: change nodes or links
    Nodes->>Templates: save nodes and links
    Nodes->>Constraints: apply the links to the rigs
```
