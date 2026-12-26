# Copyright Epic Games, Inc. All Rights Reserved.

import os
import importlib
import bpy
from . import constants, operators, properties
from .core import actions, export, extension, fbx, features, formatting, ingest, public_api, settings, utilities, validations
from .dependencies import remote_execution, unreal
from .ui import addon_preferences, dialog, file_browser, header_menu

# in the order that they have to be reloaded during development
modules = [
    constants,
    features,
    actions,
    unreal,
    remote_execution,
    settings,
    formatting,
    header_menu,
    utilities,
    public_api,
    extension,
    fbx,
    validations,
    ingest,
    export,
    properties,
    addon_preferences,
    file_browser,
    dialog,
    operators
]


@bpy.app.handlers.persistent
def on_load_post(*args):
    """
    Sets up the project every time that a file is opened.
    """
    utilities.setup_project()


def register():
    """
    Registers the addon classes when the addon is enabled.
    """
    # reload the submodules
    if os.environ.get('SEND2UE_DEV'):
        for module in modules:
            importlib.reload(module)

    try:
        # the preferences go first, because they have the folders that the extensions are loaded from
        addon_preferences.register()
        properties.register()
        operators.register()
        header_menu.register()
        dialog.register()
    except Exception:
        # don't leave a part of the classes behind, because then the addon can't be enabled again
        unregister()
        raise

    # add an event handler that will run on new file loads
    if on_load_post not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(on_load_post)

    # the scene is not accessible yet, so finish the setup right after the addon is enabled
    bpy.app.timers.register(utilities.addon_enabled, first_interval=0.1)


def unregister():
    """
    Unregisters the addon classes when the addon is disabled.
    """
    if on_load_post in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(on_load_post)

    if bpy.app.timers.is_registered(utilities.addon_enabled):
        bpy.app.timers.unregister(utilities.addon_enabled)

    dialog.unregister()
    header_menu.unregister()
    operators.unregister()
    properties.unregister()
    addon_preferences.unregister()

    # the extension files are loaded again when the addon is enabled
    extension.ExtensionFactory.clear_cache()
    public_api.unregister()

    # remove the temp data
    utilities.remove_temp_data()
