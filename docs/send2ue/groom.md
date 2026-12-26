# Grooms

Hair on a mesh in the `Export` collection is exported as Alembic files, and imported as groom assets.

![Hair curves on a character in Blender](../images/send2ue/groom-blender.jpg)

| In Blender | In Unreal |
| --- | --- |
| ![Two curves objects under the mesh](../images/send2ue/groom-outliner.png) | ![Two groom assets, each with a binding asset](../images/send2ue/groom-unreal.png) |

> [!IMPORTANT]
> Your Unreal project needs the plugins `Alembic Groom Importer` and `Groom`, and the skin cache. See [Getting started](../getting-started.md#set-up-your-unreal-project).

## What is exported

```mermaid
flowchart LR
    Mesh --> Particles[Hair particle system] --> A[Alembic file] --> G1[Groom asset]
    Mesh --> Curves[Hair curves object] --> B[Alembic file] --> G2[Groom asset]
```

- **Hair curves:** every curves object is exported on its own. The add-on turns it into a hair particle system on its surface mesh for a moment to do that. Turn on [Apply groom modifiers](extensions.md#apply-groom-modifiers) when the curves use modifiers.
- **Hair particles:** every particle system of the type `Hair` is exported on its own.
- To get one groom for a whole mesh, use [Combine assets](extensions.md#combine-assets).

> [!WARNING]
> Give every particle system and curves object its own name, also when they are on different meshes. Blender allows the same name on two meshes, but in Unreal the second groom would replace the first one.

## Only the groom

Turn off everything except `Grooms` in the [import settings](settings.md#import). Or put only the curves objects in the `Export` collection, without their mesh.

LODs for grooms are not supported. Turn off `LODs` in the import settings when you send grooms.

## Binding assets and blueprints

The extension [Create post-import assets for groom](extensions.md#create-post-import-assets-for-groom) makes a binding asset for each groom, and a blueprint with the character and its hair.
