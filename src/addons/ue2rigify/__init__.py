# Copyright Epic Games, Inc. All Rights Reserved.

import importlib
import os

from . import constants, operators, properties
from .core import actions, baking, constraints, features, modes, nodes, templates, utilities, viewport
from .settings import tool_tips, viewport_settings
from .ui import addon_preferences, node_editor, view_3d

# in the order that they have to be reloaded during development
modules = [
    constants,
    tool_tips,
    viewport_settings,
    features,
    actions,
    utilities,
    templates,
    constraints,
    baking,
    nodes,
    viewport,
    modes,
    properties,
    addon_preferences,
    node_editor,
    view_3d,
    operators
]

# in the order that they have to be registered
registered_modules = [
    addon_preferences,
    nodes,
    properties,
    operators,
    view_3d,
    node_editor,
    modes
]


def register():
    """
    Registers the addon classes when the addon is enabled.
    """
    # reload the submodules
    if os.environ.get('UE2RIGIFY_DEV'):
        for module in modules:
            importlib.reload(module)

    registered = []
    try:
        for module in registered_modules:
            registered.append(module)
            module.register()
    except Exception:
        # don't leave a part of the classes behind, because then the addon can't be enabled again
        for module in reversed(registered):
            module.unregister()
        raise

    templates.migrate_templates()


def unregister():
    """
    Unregisters the addon classes when the addon is disabled.
    """
    for module in reversed(registered_modules):
        module.unregister()
