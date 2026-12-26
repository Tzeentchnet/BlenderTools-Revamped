# Settings Templates

A template is a JSON file with the value of every setting. Use templates to switch between ways of working, and to give everyone in a team the same settings.

The buttons and the list are in the settings dialog, `Pipeline > Export > Settings Dialog`.

## Save a template

1. Set everything the way you want, for example with LODs turned on.

   ![The settings dialog with LODs turned on](../images/send2ue/dialog-import-lods.png)

2. Click `Save`, choose a folder and a name, and click `Save Template`.

   ![Saving a template](../images/send2ue/template-save.png)

You can now give this file to others.

## Load a template

1. Click `Load` and select the file. This adds the template to the list at the top of the dialog, but doesn't change any settings yet.
2. Select the template in that list to use its settings.

## Where templates are kept

Loaded templates are in the folder for extensions of your Blender version, so an update of the add-on doesn't remove them. For a new version of Blender, load them again, or let Blender copy your settings from the previous version when you start it for the first time.

Scripts can [load and select templates](python-api.md#use-a-template) too.
