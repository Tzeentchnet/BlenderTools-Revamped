# Settings

Open the settings with `Pipeline > Export > Settings Dialog`, or in the `Unreal` tab in the sidebar of the 3D viewport (press `N`). They are saved in the blend file. To use the same settings in other files, save them as a [template](templates.md).

- [Paths](#paths): where the files and assets go
- [Export](#export): how Blender writes the files
- [Import](#import): what Unreal makes from them
- [Validations](#validations): what is checked first

Each tab also has a section with the options of the [extensions](extensions.md).

## Paths

![The Paths tab](../images/send2ue/dialog-paths.png)

### Path modes

| Mode | What happens |
| --- | --- |
| `Send to Project` | Writes temporary files and imports them into the open Unreal project. |
| `Send to Disk` | Only writes the files, to folders that you choose. |
| `Send to Disk then Project` | Writes the files to folders that you choose, and imports them. Use this to keep the files in source control. |

<details>
<summary>Pictures of the other modes</summary>

![Send to Disk](../images/send2ue/dialog-paths-disk.png)

![Send to Disk then Project](../images/send2ue/dialog-paths-disk-project.png)

</details>

### Folders and assets

| Setting | Use |
| --- | --- |
| `Mesh Folder (Unreal)` | The folder in the Unreal project for static and skeletal meshes. |
| `Animation Folder (Unreal)` | The folder in the Unreal project for animation sequences. |
| `Groom Folder (Unreal)` | The folder in the Unreal project for grooms. |
| `Skeleton Asset (Unreal)` | An existing skeleton to import the animations on. Leave it empty to use the one that belongs to the mesh. |
| `Physics Asset (Unreal)` | An existing physics asset for the skeletal mesh. |
| `Mesh Folder (Disk)` | The folder for the files of meshes. Each file has the name of its mesh object. |
| `Animation Folder (Disk)` | The folder for the files of animations. Each file has the name of its action. |
| `Groom Folder (Disk)` | The folder for the files of grooms. Each file has the name of its particle system or curves object. |

> [!TIP]
> To get the path of an asset, right-click it in Unreal and choose `Copy Reference`.

A folder on disk can be relative to the blend file, like `//export/mesh`. Save the blend file first.

## Export

![The Export tab](../images/send2ue/dialog-export-animation.png)

| Setting | Use |
| --- | --- |
| `Use object origin` | The origin of the object becomes the origin of the asset. Otherwise that is the origin of the scene. |
| `Export object name as root bone` | The name of the armature object becomes the name of the root bone. Otherwise the first bone of the armature is the root bone. |
| `Custom root bone name` | Adds a root bone with this name. This goes before the option above. |

### Animation settings

| Setting | Use |
| --- | --- |
| `Auto stash active action` | Puts the action that you are working on in the NLA tracks of the object, so that you don't have to. |
| `Export all actions` | Exports every strip, also when its track is muted or another track is solo. |
| `Export custom property fcurves` | Exports the animation of custom properties as curves. Needed for [morph targets](animation.md#morph-targets-and-other-curves). |

### FBX and ABC export settings

The options of the FBX and Alembic exporters of Blender. Meshes and animations are sent as FBX files, and grooms as Alembic (`.abc`) files.

## Import

![The Import tab](../images/send2ue/dialog-import.png)

| Setting | Use |
| --- | --- |
| `Meshes` | Send the meshes. |
| `Materials and Textures` | Send the materials and textures. |
| `Animations` | Send the animations. |
| `Grooms` | Send the hair. |
| `Launch Import UI` | Shows the import window of Unreal. Only the first import of an asset does this. To see it again, delete the asset in Unreal first. |

### LOD settings

| Setting | Use |
| --- | --- |
| `LODs` | Sends meshes with the name of a LOD as one asset. See [static meshes](static-mesh.md#lods) and [skeletal meshes](skeletal-mesh.md#lods). |
| `LOD Regex` | The [regular expression](https://docs.python.org/3/library/re.html) that finds the LOD in the name of an object. |
| `LOD Settings (Unreal)` | A LOD settings asset in your project, for skeletal meshes. |

The default regex is `(?i:(_LOD\d+).*)`. Everything that it matches is removed from the name of the asset, and the first group has to end with the number of the LOD:

| Name of the object | Match | First group | Name of the asset | LOD |
| --- | --- | --- | --- | --- |
| `SK_Mannequin_LOD0` | `_LOD0` | `_LOD0` | `SK_Mannequin` | 0 |
| `crate_lod1_mesh` | `_lod1_mesh` | `_lod1` | `crate` | 1 |

### FBX and ABC import settings

The import options of Unreal, with the names that they have in its Python API: `FbxStaticMeshImportData`, `FbxSkeletalMeshImportData`, `FbxAnimSequenceImportData` and `FbxTextureImportData` for FBX files, and the groom options for Alembic files.

### Editor settings

The build settings for the LODs of static meshes (`MeshBuildSettings`) and skeletal meshes (`SkeletalMeshBuildSettings`).

## Validations

![The Validations tab](../images/send2ue/dialog-validations.png)

These checks run before anything is exported. When one of them fails, a message explains what to fix, and nothing is sent.

| Check | Fails when |
| --- | --- |
| `Check scene frame rate` | The frame rate of the scene isn't the one that you selected. |
| `Check scene scale` | The unit scale of the scene isn't 1. |
| `Check armatures for un-applied transforms` | An armature has a location or rotation other than 0, or a scale other than 1. |
| `Check if asset has unused materials` | A material of a mesh isn't used by any of its faces. |
| `Check texture references` | The file of a texture doesn't exist. |
| `Check paths` | A folder or asset in the `Paths` tab isn't valid. |
| `Check project settings` | The Unreal project doesn't have the settings that grooms need. |
| `Check blender object names` | A name in the `Export` collection has characters that Unreal doesn't allow. Without this check they are replaced by `_`. |
| `Check meshes for vertex groups` | A mesh with an armature modifier has no vertex groups. |
| `Check Unreal has required plugins` | The Unreal project doesn't have the plugins that grooms need. |
