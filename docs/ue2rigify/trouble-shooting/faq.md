# FAQ

### How can I share a template I created with another artist?
Go to Edit > Preferences > Addons > UE to Rigify and select ‘Export Template’. From the sidebar in the file window
select the template you want to export. Then select the location on your hard drive and click `Export Template`.
They can now click ‘Import Template’ and select this file, then click ‘Import Template’.

### How can I use a Rigify metarig as the source rig?
If you want to use the tool to drive a rig you made in blender that is a Rigify metarig template, you need to rename
it. You should stay away from the names "metarig" and "rig" because those are Rigify reserved names and when UE to
Rigify generates a new rigify rig, those could get stomped on. Thus, renaming the metarig you added as your source
rig is necessary for this to work.

### Where are Rig templates stored?
In the folder for extensions of your Blender version, unless you set `Custom Templates Folder` in the preferences of the add-on:

- windows: `%APPDATA%\Blender Foundation\Blender\<version>\extensions\.user\user_default\ue2rigify\rig_templates`
- macOS: `~/Library/Application Support/Blender/<version>/extensions/.user/user_default/ue2rigify/rig_templates`
- linux: `~/.config/blender/<version>/extensions/.user/user_default/ue2rigify/rig_templates`

Versions before 2.0.0 used a temporary folder. The templates that are still there are copied the first time that you use the new version. The ones that ship with the add-on are not in this folder.

### How do I use a template from Blender 3.6?
Blender 4.0 replaced bone layers with bone collections, so these templates have to be updated once in Blender 4.x, with UE to Rigify 1.7.6. [Blender's manual](https://docs.blender.org/manual/en/latest/addons/rigging/rigify/index.html) explains how to upgrade a metarig: open the `Armature` tab, click `Upgrade Metarig`, and then select `Rigify > Encode Metarig` in edit mode. Replace the `metarig.py` in the zip file of your template with the result, and import it here.

### Error: Name In Use
Rigify always names the rigs that it makes `rig` and `metarig`. Rename your own object with that name, and try again.
