# Using and Sharing Templates

A template has everything that is needed to make a control rig for one kind of source rig: the metarig, and the links between the bones. Select it in the `UE to Rigify` tab, before you click `Convert`.

<img src="../images/ue2rigify/menu-template.png" alt="The list of templates in the panel" width="455">

These are included: the male and female mannequins of UE4 and UE5, the UEFN mannequin, and MetaHuman. For other characters you can import a template, or [create one](creating-a-template.md).

## Change a template

Every template can be changed in the modes `Edit Metarig`, `FK to Source` and `Source to Deform`. See [Modes](interface.md#modes).

The included templates are never overwritten. When you change one, your version is saved separately, and used from then on. The button next to the template goes back to the original. For your own templates, that button removes the template.

## Share a template

Open `Edit > Preferences > Add-ons > UE to Rigify`.

![Import and export in the preferences](../images/ue2rigify/preferences.png)

- **Export:** click `Export Template`, select the template on the right side of the file window, and choose where to save the zip file.
- **Import:** click `Import Template` and select the zip file. This never replaces a template that you already have.

## Where templates are stored

In the folder for extensions of your Blender version, so an update of the add-on doesn't remove them:

| System | Folder |
| --- | --- |
| Windows | `%APPDATA%\Blender Foundation\Blender\<version>\extensions\.user\user_default\ue2rigify\rig_templates` |
| macOS | `~/Library/Application Support/Blender/<version>/extensions/.user/user_default/ue2rigify/rig_templates` |
| Linux | `~/.config/blender/<version>/extensions/.user/user_default/ue2rigify/rig_templates` |

Set `Custom Templates Folder` in the preferences to use another folder, for example one that your team shares. The included templates are not in this folder.

Versions before 2.0.0 used a temporary folder. The templates that are still there are copied the first time that you use the new version.

## Templates from Blender 3.6

Blender 4.0 replaced bone layers by bone collections, so older templates have to be updated once:

1. Open the template in Blender 4.x, with UE to Rigify 1.7.6.
2. Upgrade the metarig, as [Blender's manual](https://docs.blender.org/manual/en/latest/addons/rigging/rigify/index.html) explains: open the `Armature` tab and click `Upgrade Metarig`.
3. In edit mode, select `Rigify > Encode Metarig`.
4. Replace the `metarig.py` in the zip file of your template by the result, and import the zip file here.
