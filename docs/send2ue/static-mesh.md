# Static Meshes

Every mesh in the `Export` collection that has no armature becomes a static mesh asset, together with its materials. The asset gets the name of the object.

| In Blender | In Unreal |
| --- | --- |
| ![Two meshes in the Export collection](../images/send2ue/static-mesh-outliner.png) | ![Two static meshes with their materials](../images/send2ue/static-mesh-unreal.png) |

By default, a mesh keeps its position relative to the origin of the scene. Turn on [Use object origin](settings.md#export) to use the origin of the object instead.

## LODs

1. Give the meshes of one asset the same name, followed by the number of the LOD, like `crate_LOD0` and `crate_LOD1`.
2. Turn on `Import > LOD Settings > LODs`.

The part of the name that belongs to the LOD is not in the name of the asset:

| Object | Asset |
| --- | --- |
| `pCube1_LOD0` | `pCube1` |
| `pCube2_lod0_mesh` | `pCube2` |

The [LOD regex](settings.md#lod-settings) defines what a LOD looks like. The build settings of the LODs are in `Import > Editor Settings > Static Mesh LOD Build Settings`.

![The LOD settings](../images/send2ue/dialog-import-lods.png)

## Collisions

Make a simple mesh, name it after the mesh that it belongs to with one of these prefixes, and make it a child of that mesh. It has to be in the `Export` collection too.

| Name | Shape |
| --- | --- |
| `UBX_<mesh>_##` | A box. It has to stay a rectangular box, so don't move single vertices. |
| `UCP_<mesh>_##` | A capsule: a cylinder with half a sphere at both ends. About 8 segments are enough, since Unreal turns it into a real capsule. Don't move single vertices. |
| `USP_<mesh>_##` | A sphere. About 8 segments are enough, since Unreal turns it into a real sphere. Don't move single vertices. |
| `UCX_<mesh>_##` | Any closed convex shape. |

`<mesh>` is the name of the mesh, and `##` a number, like in `UCX_crate_00`. The FBX importer of Unreal does the rest, so its documentation applies here too.

## Sockets

A child of the mesh with a name that starts with `SOCKET_` becomes a socket. The prefix is removed: `SOCKET_lid` becomes the socket `lid`.

## Example

This crate has one convex collision and one socket.

<img src="../images/send2ue/collision-outliner.png" alt="The crate with its collision and socket in the outliner" width="558">

| In Blender | In Unreal |
| --- | --- |
| ![The crate in Blender](../images/send2ue/collision-blender.png) | ![The crate in Unreal, with its collision in green and the socket on top](../images/send2ue/collision-unreal.jpg) |

## Sending only the mesh

Turn off everything except `Meshes` in the [import settings](settings.md#import), for example to leave out hair.
