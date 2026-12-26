# Included Extensions

These extensions come with Send to Unreal. Their options are in the `Extensions` section of the tabs in the [settings dialog](settings.md), and are saved together with the other settings. You can also [write your own](writing-extensions.md).

| Extension | Use | Tab |
| --- | --- | --- |
| [Use collections as folders](#use-collections-as-folders) | Puts the assets in folders like your collections | Paths |
| [Use immediate parent name](#use-immediate-parent-name) | Names an asset after its collection or empty | Paths |
| [Affixes](#affixes) | Adds `SM_`, `SK_`, `M_`… to the names | Export |
| [Apply groom modifiers](#apply-groom-modifiers) | Exports hair curves with their modifiers | Export |
| [Combine assets](#combine-assets) | Makes one asset from several objects | Export |
| [UE to Rigify](#ue-to-rigify) | Exports the animation of the control rig | Export |
| [Create post-import assets for groom](#create-post-import-assets-for-groom) | Makes binding assets and blueprints | Import |
| [Instance assets](#instance-assets) | Places the assets in the open level | Import |

<details>
<summary>Pictures of the three tabs</summary>

![Extensions in the Paths tab](../images/send2ue/dialog-extensions-paths.png)

![Extensions in the Export tab](../images/send2ue/dialog-extensions-export.png)

![Extensions in the Import tab](../images/send2ue/dialog-extensions-import.png)

</details>

## Use collections as folders

The collections inside `Export` become folders, inside the folder that is set in the [Paths](settings.md#paths) tab.

| In Blender | In Unreal |
| --- | --- |
| ![The collections wood and metal inside Export](../images/send2ue/folders-outliner.png) | ![The folders wood and metal in the content browser](../images/send2ue/folders-unreal.png) |

> [!NOTE]
> This can't be used together with [Use immediate parent name](#use-immediate-parent-name). It does work with LODs and combined assets.

## Use immediate parent name

An asset gets the name of the empty or collection that it is in, instead of the name of the object. A mesh under an armature gets the name of the empty or collection of that armature.

| In the outliner | Name of the asset |
| --- | --- |
| Empty `supplies` > mesh `crate` | `supplies` |
| Collection `SK_Hero` > armature `root` > mesh `body` | `SK_Hero` |

> [!NOTE]
> This can't be used together with [Use collections as folders](#use-collections-as-folders). It does work with LODs and combined assets.

## Affixes

Adds a prefix or suffix to the names of static meshes, skeletal meshes, animation sequences, materials and textures. A prefix ends with an underscore, like `SM_`. A suffix starts with one, like `_Mesh`.

![Assets with prefixes in the content browser](../images/send2ue/affixes-unreal.png)

| Option | Use |
| --- | --- |
| `Automatically add affixes on export` | Renames everything in the `Export` collection when you send it. |
| `Remove affixes after export` | Changes the names back afterward. |

You can also rename things yourself, with `Add Asset Affixes` and `Remove Asset Affixes` in `Pipeline > Utilities`.

> [!WARNING]
> This renames the objects, materials and actions in your blend file, and also the image files of textures on your disk.

## Apply groom modifiers

Applies the modifiers of [hair curves](groom.md) for the export, and restores the curves afterward. Without it, only the curves themselves are exported.

## Combine assets

Makes one asset from several objects.

| Option | Meshes | Hair |
| --- | --- | --- |
| `Off` | One asset for each mesh | One groom for each particle system or curves object |
| `Child meshes` | One asset for each parent | One groom for each particle system or curves object |
| `Groom per mesh` | One asset for each mesh | One groom for each mesh |
| `Groom per combined mesh` | One asset for each parent | One groom for each parent |

The parent is an empty for static meshes, and an armature for skeletal meshes.

| In Blender | In Unreal |
| --- | --- |
| ![A crate and a barrel under an empty with the name supplies](../images/send2ue/combine-outliner.png) | ![One static mesh with the name supplies](../images/send2ue/combine-unreal.png) |

The name of the combined asset:

- **Static mesh:** the name of the empty.
- **Skeletal mesh:** the name of the first mesh in the alphabet. Use [Use immediate parent name](#use-immediate-parent-name) to choose it yourself.
- **Groom:** the name of the mesh, followed by `_Groom`.

> [!NOTE]
> [Collisions](static-mesh.md#collisions) keep the name of the mesh that they belong to, not the name of the empty. In the example above, that is `UCX_crate_00`.

## UE to Rigify

With `Sync control rig tracks to source rig`, you can send the animation of a [UE to Rigify](../ue2rigify/README.md) control rig without baking it first. While you are in the control mode, the NLA tracks of the control rig are copied to the source rig before the export.

## Create post-import assets for groom

Makes more assets for each [groom](groom.md) that is imported.

| Option | Makes | Name |
| --- | --- | --- |
| `Groom binding asset` | A binding asset, which connects the groom to the skeletal mesh that it is on | `hair_SK_Mannequin_Binding`, for the groom `hair` |
| `Blueprint asset with groom component` | A blueprint for each skeletal mesh, with a component for the mesh and for each of its grooms | `SK_Mannequin_BP` |

![A blueprint with a skeletal mesh and two grooms](../images/send2ue/groom-blueprint.jpg)

Both only work when the groom is on a [skeletal mesh](skeletal-mesh.md), and need `Meshes` and `Grooms` in the [import settings](settings.md#import). The blueprint also needs the binding asset.

## Instance assets

Places the static meshes, skeletal meshes and animations in the open level, at the location that the objects have in Blender.

| In Blender | In Unreal |
| --- | --- |
| ![Crates and barrels in Blender](../images/send2ue/blender-props.jpg) | ![The same crates and barrels in the level](../images/send2ue/unreal-props.jpg) |

| Option | Use |
| --- | --- |
| `Place in active level` | Adds an actor for each object. |
| `Use mesh instances` | Objects with the same mesh data share one asset. In the picture, three crates and two barrels are only two assets. The asset gets the name of the mesh data, and the actors get the names of the objects. |
