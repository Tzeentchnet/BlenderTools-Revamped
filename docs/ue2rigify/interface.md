# Modes, Panels and Shortcuts

- [Modes](#modes)
- [Panel in the 3D viewport](#panel-in-the-3d-viewport)
- [Panel in the node editor](#panel-in-the-node-editor)
- [Shortcuts](#shortcuts)
- [Preferences](#preferences)

## Modes

You need two of the five modes to animate: `Source` and `Control`. The other three are for making and changing a [template](templates.md).

<img src="../images/ue2rigify/menu-mode.png" alt="The five modes in the panel" width="455">

| Mode | What you do there |
| --- | --- |
| `Source` | See the original rig. |
| `Edit Metarig` | Add, remove and move bones, and choose their Rigify types. Rigify makes the control rig from this metarig. |
| `FK to Source` | Link the FK controls to the source bones. This moves existing animation from the source rig to the control rig. |
| `Source to Deform` | Link the source bones to the deform bones of the control rig. This makes the source rig follow the control rig. |
| `Control` | Animate with the control rig. |

`Edit Metarig` shows the metarig on top of the source rig:

![The metarig on top of the source rig](../images/ue2rigify/metarig.jpg)

## Panel in the 3D viewport

Press `N` in the 3D viewport and open the `UE to Rigify` tab.

| `Source` mode | `Control` mode |
| --- | --- |
| ![The panel in the Source mode](../images/ue2rigify/panel-source.png) | ![The panel in the Control mode](../images/ue2rigify/panel-control.png) |

| Item | Shown in | Use |
| --- | --- | --- |
| `Source` | All modes | The rig from Unreal. You can only change it in the `Source` mode. |
| `Template` | All modes | The [template](templates.md) for this rig, or `Create New`. |
| Button next to the template | All modes | Removes your own template. For an included template that you changed, it goes back to the original. |
| `Mode` | All modes | The mode, see above. |
| `Overwrite Animation` | `Source` | Replaces the animation on the control rig by the one of the source rig. |
| `Convert` | `Source` | Makes the control rig and goes to the `Control` mode. |
| `Bake Every Bone` | `Control` | Also bakes bones that aren't linked. |
| `Revert` | `Control` | Goes back to the `Source` mode without baking. |
| `Bake` | `Control` | Bakes the animation to the source rig and goes back to the `Source` mode. |
| `Metarig` | `Create New` | The metarig that your new template starts with. |
| `Template Name` | `Create New` | The name of your new template. |
| `Save Metarig` | `Edit Metarig` | Saves the metarig in the template and goes back to the `Source` mode. |
| `Save Nodes` | `FK to Source`, `Source to Deform` | Saves the links in the template and goes back to the `Source` mode. |

## Panel in the node editor

In the modes `FK to Source` and `Source to Deform`, change an area of Blender to the `Bone Remapping Nodes` editor to see the links. Each line is a link between two bones. Press `N` and open the `Tool` tab for these tools:

![The node editor next to the 3D viewport](../images/ue2rigify/node-editor.jpg)

| Item | Use |
| --- | --- |
| `X-Axis Mirror` | New links are also made for the other side of the character. |
| `Left`, `Right` | What the names of bones on each side of the source rig have, for example `l` and `r` for `upperarm_l` and `upperarm_r`. |
| `Align Active Node Sockets` | Puts the bones of the active node in the same order as in the node that it is linked to. |
| `Combine Selected Nodes` | Makes one node of the selected nodes, with the name of the active node. |
| `Save Nodes` | The same as in the 3D viewport. |

## Shortcuts

These work in the modes `FK to Source` and `Source to Deform`. In other modes, the keys do what they always do in Blender.

| Keys | Editor | Use |
| --- | --- | --- |
| `Alt 1` | 3D viewport | Opens a pie menu with two choices. `Link Selected Bones` makes two linked nodes from the selected bones. `Nodes From Selected Bones` only makes the nodes. |
| `Shift A` | Bone Remapping Nodes | Adds a node for a bone. Choose `Source Rig Bone...` or `Control Rig Bone...`, and search for the name. |

## Preferences

Open `Edit > Preferences > Add-ons > UE to Rigify`.

![The preferences of UE to Rigify](../images/ue2rigify/preferences.png)

| Item | Use |
| --- | --- |
| `Custom Templates Folder` | The folder for your own templates. Leave it empty to use [the default](templates.md#where-templates-are-stored). |
| `Import Template`, `Export Template` | [Share templates](templates.md#share-a-template) as zip files. |
| `Use Features of Newer Blender Versions` | Uses parts of Blender that are newer than Blender 5.0. The list below it shows which ones your version has. Turn it off if one of them doesn't work as expected. |
