# Getting Started

## What you need

| | Needed for | Notes |
| --- | --- | --- |
| Blender 5.0 or newer | Both add-ons | Tested with 5.0, 5.1, 5.2 LTS and 5.3. |
| Unreal Engine 5.7 or newer | Send to Unreal | Tested with 5.8. |
| Rigify | UE to Rigify | Ships with Blender. The panel has a button to enable it. |

For Blender 3.6 or 4.x, use Send to Unreal 2.6.8 and UE to Rigify 1.7.6.

## Install the add-ons

1. If you have an older version, remove it in `Edit > Preferences > Add-ons` and restart Blender. Your templates are kept.
2. Download `send2ue-<version>.zip` or `ue2rigify-<version>.zip` from the [Releases page](https://github.com/Tzeentchnet/BlenderTools-Revamped/releases).
3. Drag the zip file into Blender. You can also open the menu in the top right corner of `Edit > Preferences > Get Extensions`, and select `Install from Disk`.

UE to Rigify is now ready: continue with its [quickstart](ue2rigify/quickstart.md). Send to Unreal also needs a few settings in Unreal.

## Set up your Unreal project

You do this once for every project that receives assets from Blender. All pages are in the `Edit` menu of the Unreal Editor.

<img src="images/unreal/edit-menu.png" alt="The Edit menu of the Unreal Editor" width="380">

### 1. Enable the plugins

Open `Edit > Plugins`, search for each plugin, and enable it.

| Plugin | Needed for |
| --- | --- |
| Python Editor Script Plugin | Everything |
| Editor Scripting Utilities | Everything |
| Alembic Groom Importer | [Grooms](send2ue/groom.md) |
| Groom | [Grooms](send2ue/groom.md) |

![The Python Editor Script Plugin in the plugin browser](images/unreal/plugin-python.png)

<details>
<summary>Pictures of the other plugins</summary>

![Editor Scripting Utilities in the plugin browser](images/unreal/plugin-editor-scripting.png)

![Alembic Groom Importer and Groom in the plugin browser](images/unreal/plugin-groom.png)

</details>

Restart the editor when it asks for it.

### 2. Enable remote execution

1. Open `Edit > Project Settings` and search for `remote execution`.
2. Turn on `Enable Remote Execution?`.
3. Keep `127.0.0.1` as the `Multicast Bind Address` on Windows. Use `0.0.0.0` on macOS and Linux.

![Remote execution in the project settings](images/unreal/remote-execution.png)

### 3. Only for grooms: enable the skin cache

Search the project settings for `skin cache`, and set `Skin Cache Shader Support` to `Inline and Skin Cache Shaders`. Without it, hair doesn't follow a skeletal mesh. Older versions of Unreal call this setting `Support Compute Skin Cache`.

![The skin cache in the project settings](images/unreal/skin-cache.png)

### 4. Recommended: keep Unreal updating in the background

Open `Edit > Editor Preferences`, search for `less cpu`, and turn off `Use Less CPU when in Background`. You then see your changes in Unreal without clicking on its window first.

![Use Less CPU when in Background in the editor preferences](images/unreal/background-cpu.png)

> [!NOTE]
> Since Unreal Engine 5.5, FBX files are imported by Interchange, which gives skeletal meshes from Blender the wrong size. Send to Unreal uses the older importer while it imports, so you don't have to change anything for it.

## Next steps

- [Send your first asset to Unreal](send2ue/quickstart.md)
- [Convert your first character to a Rigify rig](ue2rigify/quickstart.md)
