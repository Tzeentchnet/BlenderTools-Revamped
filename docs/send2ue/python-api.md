# Python API

Scripts can change every setting and do everything that is in the menus. To change what happens *during* the export and import, [write an extension](writing-extensions.md).

## Settings

All settings are in the scene, and are saved with the blend file:

```python
bpy.context.scene.send2ue
```

To find the name of a setting, turn on `Edit > Preferences > Interface > Python Tooltips`, and hover over the setting in the dialog. You can also press `TAB` in the Python console of Blender to list the names.

![The Python path in the tooltip of a setting](../images/send2ue/property-tooltip.png)

## Operators

| Operator | Use |
| --- | --- |
| `bpy.ops.wm.send2ue()` | Send the assets to Unreal. |
| `bpy.ops.wm.settings_dialog()` | Open the settings dialog. |
| `bpy.ops.wm.import_asset(filepath='…')` | Import an FBX file from Unreal. |
| `bpy.ops.send2ue.create_predefined_collections()` | Make the `Export` collection. |
| `bpy.ops.send2ue.save_template(filepath='…')` | Save the settings as a template. |
| `bpy.ops.send2ue.load_template(filepath='…')` | Add a template to the list. This doesn't change the settings. |
| `bpy.ops.send2ue.remove_template()` | Remove the template that is selected. |
| `bpy.ops.send2ue.reload_extensions()` | Load the code of the extensions again. |
| `bpy.ops.send2ue.start_rpc_servers()` | Prepare Blender and Unreal for calls from your scripts. |

## Examples

### Use a template

```python
import bpy

# add the file to the list of templates
bpy.ops.send2ue.load_template(filepath=r'C:\project\templates\lods.json')

# select it, which changes the settings
bpy.context.scene.send2ue.active_settings_template = 'lods.json'
```

### Change the folder and send

```python
import bpy

bpy.context.scene.send2ue.unreal_mesh_folder_path = '/Game/props/'
bpy.ops.wm.send2ue()
```

### Send other objects than the `Export` collection

```python
import bpy

# this only counts for the next time that assets are sent
bpy.context.window_manager.send2ue.object_collection_override.extend([
    bpy.data.objects['Cube']
])
bpy.ops.wm.send2ue()
```
