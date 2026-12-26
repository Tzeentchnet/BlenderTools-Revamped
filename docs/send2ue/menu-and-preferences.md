# Menu and Preferences

## The Pipeline menu

This menu is in the top bar of Blender.

### Import

![The Import menu](../images/send2ue/menu-import.png)

**Import Asset** imports an FBX file that came from Unreal Engine 4 or 5, and corrects it for Blender:

- The scale of the objects becomes 1, and the location keys of the bones are scaled to match.
- Keys for the scale of the root object are removed.
- Keys are moved to whole frames, based on the frame rate of the scene.

Select the version of Unreal under `Source Application`, on the right side of the file window.

![The file window of Import Asset](../images/send2ue/import-asset.png)

### Export

![The Export menu](../images/send2ue/menu-export.png)

| Item | Use |
| --- | --- |
| `Push Assets` | Sends the content of the `Export` collection to Unreal right away, with the current settings. |
| `Settings Dialog` | Opens the [settings](settings.md). You can also send assets, and save or load templates there. |

### Utilities

![The Utilities menu](../images/send2ue/menu-utilities.png)

| Item | Use |
| --- | --- |
| `Create Pre-defined Collections` | Makes the `Export` collection. |
| `Start RPC Servers` | Prepares Blender and Unreal for [calls from your own scripts](writing-extensions.md#calling-unreal). Unreal has to be open, with remote execution enabled. |
| `Add Asset Affixes`, `Remove Asset Affixes` | Rename the assets in the `Export` collection. They belong to the [Affixes](extensions.md#affixes) extension. |

Your own extensions can add [more items](writing-extensions.md#menu-items) here.

## The sidebar

The settings are also in the `Unreal` tab in the sidebar of the 3D viewport. Press `N` to show it.

![The settings in the sidebar](../images/send2ue/sidebar.png)

## Preferences

Open `Edit > Preferences > Add-ons > Send to Unreal`.

![The preferences of Send to Unreal](../images/send2ue/preferences.png)

### Interface

| Preference | Use |
| --- | --- |
| `Enable quick access push button` | Adds a `Push Assets` button next to the `Pipeline` menu. |
| `Show panel in the sidebar` | Shows the `Unreal` tab in the sidebar of the 3D viewport. |
| `Automatically create pre-defined collections` | Makes the `Export` collection in every file. |

### Unreal connection

| Preference | Use |
| --- | --- |
| `RPC Response Timeout` | How many seconds Blender waits for an answer from Unreal. Make this longer for very large assets. Don't make it much longer than you need: it is also what ends the waiting when Unreal doesn't answer. |
| `Multicast TTL` | `0` finds Unreal on this computer, `1` also on the local network. |
| `Multicast Group Endpoint` | The address where Blender looks for Unreal. It has to be the same as in the project settings of Unreal. |
| `Command Endpoint` | The address of the connection for commands. |

### Extensions repo paths

The folders with your own [extensions](writing-extensions.md). Click `Reload All Extensions` after a change to their code.

### Blender version features

`Use features of newer Blender versions` uses parts of Blender that are newer than Blender 5.0, like links and colored status icons. The list below it shows which ones your version of Blender has. Turn it off if one of them doesn't work as expected.
