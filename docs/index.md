# Blender Tools

Blender Tools is a collection of Blender add-ons for game-development workflows between Blender and Unreal Engine. This fork updates the tools for Blender 5.x and Unreal Engine 5.7 while preserving attribution to Epic Games' original BlenderTools project and the Poly Hammer, JoshQuake, and community work that carried it forward.

Start with [Getting Started](getting-started.md) for installation, Unreal setup, and development environment notes. The current upgrade status is tracked in [UE 5.7 and Blender 5 Upgrade Plan](architecture/ue57-blender5-upgrade-plan.md).

## Goals

- Track current Blender and Unreal Engine releases.
- Improve reliability and performance for repeated pipeline workflows.
- Reduce long-term dependence on FBX as the primary interchange format.

<div class="grid cards" markdown>

-   ![Send to Unreal preview](images/send2ue/1.gif)

	**Send to Unreal**

	A one-click solution for sending assets from Blender to Unreal Engine.

	[Read docs](send2ue/index.md) · [Install and set up](getting-started.md)

-   ![UE to Rigify preview](images/ue2rigify/1.gif)

	**UE to Rigify**

	A node-based retargeting system for Blender's [Rigify](https://docs.blender.org/manual/en/latest/addons/rigging/rigify/index.html) add-on.

	[Read docs](ue2rigify/index.md) · [Install and set up](getting-started.md)

-   **Architecture**

	Learn how the add-ons are organized and how the export, RPC, template, and rigging systems fit together.

	[Read architecture](architecture/index.md)

-   **Contributing**

	Review maintainer setup, testing, and release distribution notes.

	[Read development notes](contributing/development.md) · [Read testing notes](contributing/testing.md)

</div>