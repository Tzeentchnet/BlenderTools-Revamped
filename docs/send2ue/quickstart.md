# Quickstart: Send to Unreal

This sends the default cube of Blender to Unreal. You need the add-on, and an Unreal project with remote execution enabled. [Getting started](../getting-started.md) explains both.

1. Open your project in Unreal.

2. Open Blender. The add-on makes a collection with the name `Export`. Move the cube into it: select the cube, press `M`, and choose `Export`.

   <img src="../images/send2ue/quickstart-outliner.png" alt="The cube in the Export collection" width="351">

3. Choose `Pipeline > Export > Push Assets`.

   ![Push Assets in the Pipeline menu](../images/send2ue/menu-export.png)

   If Windows shows a security alert, allow Blender on your private network.

4. The cube and its material are now in the folder `untitled_category/untitled_asset` of your Unreal project.

   ![The cube in the content browser of Unreal](../images/send2ue/quickstart-unreal.png)

Is something not working? See [Troubleshooting](troubleshooting.md).

## Next steps

Choose `Pipeline > Export > Settings Dialog` to change where the assets go, and what is exported, imported and checked. The same settings are in the `Unreal` tab in the sidebar of the 3D viewport (press `N`). [Settings](settings.md) explains all of them.

![The settings dialog](../images/send2ue/dialog-paths.png)

Then read about the type of asset that you make: [static meshes](static-mesh.md), [skeletal meshes](skeletal-mesh.md), [animation](animation.md) or [grooms](groom.md).
