# Skeletal Meshes

An armature and the meshes that it deforms become a skeletal mesh. Unreal also gets the materials, a skeleton and a physics asset.

![A character in the Export collection](../images/send2ue/skeletal-mesh-blender.jpg)

| In Blender | In Unreal |
| --- | --- |
| ![The armature with its mesh in the outliner](../images/send2ue/skeletal-mesh-outliner.png) | ![The skeletal mesh, skeleton and physics asset](../images/send2ue/skeletal-mesh-unreal.png) |

| In Blender | In Unreal |
| --- | --- |
| Mesh `SK_Mannequin` | Skeletal mesh `SK_Mannequin` |
| Armature `male_root` | Skeleton `SK_Mannequin_Skeleton`, with `male_root` as the root bone |
| | Physics asset `SK_Mannequin_PhysicsAsset` |

> [!IMPORTANT]
> Only put the armature that deforms the mesh in the `Export` collection. Bones that are only there to control other bones don't belong in it.

- The name of the armature is the name of the root bone. Change that with [Export object name as root bone](settings.md#export) and `Custom root bone name`.
- To send several meshes as one skeletal mesh, use [Combine assets](extensions.md#combine-assets).
- To send the skeletal mesh without animation, turn off `Animations` in the [import settings](settings.md#import).
- To send nothing but the mesh, turn off everything except `Meshes` there.

## LODs

Name the meshes like in the picture, and turn on `Import > LOD Settings > LODs`. All four become one skeletal mesh with the name `SK_Mannequin`.

<img src="../images/send2ue/lods-outliner.png" alt="Four LODs under one armature" width="558">

| Setting | Use |
| --- | --- |
| `Import > LOD Settings > LOD Settings (Unreal)` | A LOD settings asset in your project that the skeletal mesh uses. Right-click it in Unreal and choose `Copy Reference` to get the path. |
| `Import > Editor Settings > Skeletal Mesh LOD Build Settings` | How Unreal builds each LOD. |

![The build settings for LODs](../images/send2ue/dialog-import-editor.png)
