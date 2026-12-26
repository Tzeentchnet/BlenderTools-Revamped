# 2.0.0

## Major Changes
* UE to Rigify is now a Blender extension for Blender `5.0` and newer. It no longer runs on Blender `3.6` or `4.x`; keep using `1.7.6` or older there.
* Install it with `Edit > Preferences > Get Extensions > Install from Disk`, or drag the zip file into Blender. Remove the old add-on first.
* Works with the action slots of Blender 5.
* The templates that ship with the add-on are never changed. Edits are saved as your own version, and the button next to the template goes back to the original.
* Your templates are kept in the user folder of the extension, instead of a temporary folder that the system can clean up. Existing templates are copied over.
* Only templates for Blender 4 and newer can be used.

## New
* The node editor shows the bone links right away.
* Undo works while editing the links.
* Baking and converting move the character much less: at most about 1.5 mm per conversion back and forth on the Unreal mannequin, instead of up to 16 mm.
* `Use features of newer Blender versions` in the preferences: links and colored status icons in Blender `5.2` and newer, and wrapped text in Blender `5.3` and newer. Other versions show the same information in a simpler way.

## Changed
* The source rig stays where it is when you convert, and the location keys of its bones are no longer removed.
* With `Bake every bone` turned off, only the linked bones get new keys. Animation on other bones and on custom properties is kept.
* Objects of your own that are named `rig` or `metarig` are never removed. Rename them before converting.
* The operators `wm.combine_selected_nodes` and `wm.align_active_node_sockets` are now `ue2rigify.combine_selected_nodes` and `ue2rigify.align_active_node_sockets`.

## Fixes
* Going back to the source mode also restores the viewport settings, bone shapes and NLA strips, even after the file was saved and opened again.
* Importing a template never replaces another one, and only reads the files that belong to a template.

## Tests Passing On
* Blender `5.0`, `5.1`, `5.2`, `5.3` (installed from blender.org)
