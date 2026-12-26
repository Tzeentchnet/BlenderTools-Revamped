# Animation Workflow

```mermaid
flowchart LR
    A[Animation on the source rig] -- Convert --> B[Animation on the control rig] --> C[Your changes] -- Bake --> D[Animation on the source rig]
```

## Convert

`Convert` makes the control rig and copies all actions of the source rig to it. The copies get the original names. The originals get a prefix, so that both can be in the file at the same time:

| | On the source rig | On the control rig |
| --- | --- | --- |
| Before `Convert` | `run`, `walk` | |
| In the `Control` mode | `SOURCE_run`, `SOURCE_walk` | `run`, `walk` |
| After `Bake` | `run`, `walk`, with your changes | |

Turn on `Overwrite Animation` before you click `Convert` to replace what is on the control rig by the animation of the source rig.

## Animate

Animate the control rig like any other Rigify rig. Its controls for IK, FK and the visible bones are in the `Item` tab of the sidebar.

The source rig follows the control rig all the time, so you always see the final result.

## Bake

`Bake` copies the animation to the source rig, and goes back to the `Source` mode.

| Option | Use |
| --- | --- |
| `Bake Every Bone` on | All bones of the source rig get keys. |
| `Bake Every Bone` off | Only the bones that are linked to the control rig get new keys. |

Custom properties and other animation in the actions are kept.

## Send to Unreal

With [Send to Unreal](../send2ue/animation.md) you don't have to bake first. Its option [Sync control rig tracks to source rig](../send2ue/extensions.md#ue-to-rigify) exports the animation of the control rig directly.
