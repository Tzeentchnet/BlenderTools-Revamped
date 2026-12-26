# Writing Extensions

An extension is a Python class that adds something to Send to Unreal: [hooks](#hooks) that run while assets are sent, [settings](#settings), a part of the [dialog](#drawing-settings), and [menu items](#menu-items).

The [included extensions](extensions.md) are made in the same way. Read them in [`src/addons/send2ue/resources/extensions`](../../src/addons/send2ue/resources/extensions) for real examples.

## Example

```python
from pprint import pprint

import bpy
from send2ue.core.extension import ExtensionBase


class ExampleExtension(ExtensionBase):
    name = 'example'

    use_example_extension: bpy.props.BoolProperty(default=False)
    hello_property: bpy.props.StringProperty(default='Hello world')

    def draw_validations(self, dialog, layout, properties):
        row = layout.row()
        row.prop(self, 'use_example_extension')
        row.prop(self, 'hello_property')

    def pre_operation(self, properties):
        if self.use_example_extension:
            properties.unreal_mesh_folder_path = '/Game/example_extension/test/'

    def pre_validations(self, properties):
        # nothing is sent when this returns False
        return not self.use_example_extension or self.hello_property == 'Hello world'

    def pre_mesh_export(self, asset_data, properties):
        if self.use_example_extension:
            pprint(asset_data)
```

Only `name` is required. This one adds two settings to the `Validations` tab. When it is turned on, it changes the folder for meshes, stops if the text isn't `Hello world`, and prints the data of each mesh.

![The settings of the example](../images/send2ue/dialog-example-extension.png)

There is a longer example in [`tests/test_files/send2ue_extensions`](../../tests/test_files/send2ue_extensions/example_extension.py).

### Install it

1. Save the file in a folder of its own, for example `C:\project\extensions\example.py`. All extensions in that folder are loaded.
2. Open the [preferences](menu-and-preferences.md#preferences) of the add-on, and add the folder to `Extensions Repo Paths`.
3. Click `Reload All Extensions`. Do this again after every change to the code.

<details>
<summary>The same with Python</summary>

```python
from pathlib import Path

import bpy

folder = r'C:\project\extensions'
# `user_default` is the repository that the add-on is installed in
preferences = bpy.context.preferences.addons['bl_ext.user_default.send2ue'].preferences
if not any(Path(item.folder_path) == Path(folder) for item in preferences.extension_folder_list):
    preferences.extension_folder_list.add().folder_path = folder

bpy.ops.send2ue.reload_extensions()
```

</details>

> [!NOTE]
> Always import from `send2ue`, like in the example. This works no matter where the add-on is installed.

## Hooks

```mermaid
flowchart TD
    A[pre_operation] --> B[pre_validations] --> C[Validations of the add-on] --> D[post_validations] --> E[filter_objects] --> F
    subgraph one [For each asset]
        F[pre_mesh_export<br>pre_animation_export<br>pre_groom_export] --> G[Write the file] --> H[post_mesh_export<br>post_animation_export<br>post_groom_export]
    end
    subgraph two [Then, for each asset]
        I[pre_import] --> J[Import in Unreal] --> K[post_import]
    end
    H --> I
    K --> L[post_operation]
```

Add any of these methods to your class:

| Method | Called |
| --- | --- |
| `pre_operation(self, properties)` | Once, before anything else |
| `pre_validations(self, properties)` | Once, before the validations. Return `False` to stop |
| `post_validations(self, properties)` | Once, after the validations. Return `False` to stop |
| `filter_objects(self, armature_objects, mesh_objects, hair_objects)` | When the objects are collected. Return the three lists, without the objects that you don't want |
| `pre_mesh_export(self, asset_data, properties)`<br>`post_mesh_export(self, asset_data, properties)` | For each mesh, before and after its file is written |
| `pre_animation_export(self, asset_data, properties)`<br>`post_animation_export(self, asset_data, properties)` | For each animation, before and after its file is written |
| `pre_groom_export(self, asset_data, properties)`<br>`post_groom_export(self, asset_data, properties)` | For each groom, before and after its file is written |
| `pre_import(self, asset_data, properties)`<br>`post_import(self, asset_data, properties)` | For each asset, before and after Unreal imports it |
| `post_operation(self, properties)` | Once, after everything else, also when something failed |

`properties` has all [settings of Send to Unreal](python-api.md#settings), and `asset_data` is described below.

## Asset data

`asset_data` is a dictionary with everything about the asset that is being sent. For a mesh it looks like this:

```python
{
    '_asset_type': 'StaticMesh',
    '_mesh_object_name': 'crate',
    'asset_folder': '/Game/props/',
    'asset_path': '/Game/props/crate',
    'file_path': 'C:\\project\\mesh\\crate.fbx',
    'lods': None,
    'skeleton_asset_path': '',
    'skip': False,
    'sockets': {},
}
```

Values with a name that starts with `_` are only information. The others change what is sent. Call `update_asset_data` to use your changes. This example gives the asset another name:

```python
import os

from send2ue.core.extension import ExtensionBase


class RenameExtension(ExtensionBase):
    name = 'rename'

    def pre_mesh_export(self, asset_data, properties):
        path, extension = os.path.splitext(asset_data['file_path'])
        self.update_asset_data({
            # the name of the file becomes the name of the asset
            'file_path': f'{path}_new{extension}',
            # so the path of the asset has to change too
            'asset_path': f'{asset_data["asset_path"]}_new',
        })
```

> [!WARNING]
> Wrong values lead to errors during the export or the import. Check your own values before you use them.

## Settings

Any property from [`bpy.props`](https://docs.blender.org/api/current/bpy.props.html) can be a setting. Write it with a `:` instead of a `=`:

```python
hello_property: bpy.props.StringProperty(default='Hello world')
```

- Use `self.hello_property` in the methods of the extension.
- Use `bpy.context.scene.send2ue.extensions.example.hello_property` everywhere else.
- The values are saved in the blend file, and in [settings templates](templates.md).

## Drawing settings

Add one of these methods to show your settings in a tab of the dialog. `layout` is a [`UILayout`](https://docs.blender.org/api/current/bpy.types.UILayout.html) of Blender.

| Method | Tab |
| --- | --- |
| `draw_paths(self, dialog, layout, properties)` | Paths |
| `draw_export(self, dialog, layout, properties)` | Export |
| `draw_import(self, dialog, layout, properties)` | Import |
| `draw_validations(self, dialog, layout, properties)` | Validations |

## Menu items

Put your own [operators](https://docs.blender.org/api/current/bpy.types.Operator.html) in `utility_operators`. They are registered for you, and added to `Pipeline > Utilities`.

```python
class ExampleExtension(ExtensionBase):
    name = 'example'
    utility_operators = [YourOperator]
```

## Calling Unreal

`make_remote` runs a function in the open Unreal Editor and gives you the result. Inside that function you can use the [Python API of Unreal](https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/).

```python
from send2ue.core.extension import ExtensionBase
from send2ue.dependencies.rpc.factory import make_remote


def rename_asset(old_path, new_path):
    # `unreal` is available here because this runs in Unreal
    if unreal.EditorAssetLibrary.does_asset_exist(new_path):
        unreal.EditorAssetLibrary.delete_asset(new_path)
    return unreal.EditorAssetLibrary.rename_asset(old_path, new_path)


class ExampleExtension(ExtensionBase):
    name = 'example'

    def post_import(self, asset_data, properties):
        asset_path = asset_data['asset_path']
        make_remote(rename_asset)(asset_path, f'{asset_path}_renamed')
```

> [!NOTE]
> The function has to be a normal function or a static method. Its arguments and result can only be basic Python data, like text, numbers, lists and dictionaries. Keyword arguments don't work.

To call Unreal outside of Send to Unreal, first run `bpy.ops.send2ue.start_rpc_servers()`.
