# 3.0.0

## Major Changes
* Send to Unreal is now a Blender extension for Blender `5.0` and newer. It no longer runs on Blender `3.6` or `4.x`; keep using `2.6.8` or older there.
* Install it with `Edit > Preferences > Get Extensions > Install from Disk`, or drag the zip file into Blender. Remove the old add-on first.
* Works with the action slots of Blender 5. Objects that share an action each export their own animation.
* The FBX export uses the exporter that ships with Blender, instead of a copy from an old version.
* Settings templates are kept in the user folder of the extension, instead of a temporary folder that the system can clean up. Existing templates are copied over.

## New
* The settings are also in the `Unreal` tab in the sidebar of the 3D viewport. This can be turned off in the preferences.
* `Use features of newer Blender versions` in the preferences: links and colored status icons in Blender `5.2` and newer, and wrapped text in Blender `5.3` and newer. Other versions show the same information in a simpler way.
* The status bar shows the progress and how to cancel.
* LOD numbers can have more than one digit.
* `23.98` as an option of the frame rate validation.

## Fixes
* Unreal `5.5` and newer: the legacy FBX importer is used during the import, without changing `DefaultEngine.ini`. Without it, skeletal meshes arrived 100 times too small.
* Unreal `5.8`: resetting the LODs of a skeletal mesh failed, because the function was renamed.
* The validation of project settings knows the new name of the skin cache setting in Unreal `5.8`, and also accepts `Skin Cache Shaders Only`.
* Grooms: with the option to create a blueprint, only the first groom of a mesh could end up in it.
* Large meshes and long logs could break the connection with `Remote party failed to send a valid response!`.
* The connection works with Python `3.13`, which Blender `5.1` and newer use.
* The scene, selection, mode and packed textures are always restored, also when something fails.
* A mistake in one extension file no longer disables the add-on.
* Combine assets: the transforms of combined meshes, and child meshes that weren't selected ([#188](https://github.com/poly-hammer/BlenderTools/issues/188), [#194](https://github.com/poly-hammer/BlenderTools/pull/194)).
* Affixes, collections as folders, instance assets and groom modifiers also work with shared meshes, special characters in names, and objects in more than one collection.

## Deprecated
* `import send2ue` in extension files still works, but other add-ons should use the name that Blender gave the extension.

## Special Thanks
The-Undead-Dev, tnajdek, wraithblack30-dev, seenbuklee, taimleek-afk, Arisego, Nicopara, ShadrGlitch, eXifreXi and JoshQuake, whose forks showed what had to change.

## Tests Passing On
* Blender `5.0`, `5.1`, `5.2`, `5.3` (installed from blender.org)
* Unreal `5.8`
