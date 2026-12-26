# Copyright (c) 2026 TzeentchNet. Licensed under the MIT License.
"""
Feature flags for parts of the Blender API that are newer than the oldest version this add-on supports.

A feature is used when the running Blender is new enough and really has the API, so an early build that lacks it falls
back instead of failing. All features can be turned off in the add-on preferences, and single ones with the environment
variable `BLENDER_TOOLS_DISABLED_FEATURES`, for example `ui_link,ui_multiline_label`.

This file is identical in `send2ue` and `ue2rigify`, because extensions can not share code. A test checks that they stay
the same. Features that only one of the add-ons needs are registered by the module that uses them.
"""

import os
import textwrap
from dataclasses import dataclass
from typing import Callable

import bpy

from .. import __package__ as base_package

DISABLED_FEATURES_VARIABLE = 'BLENDER_TOOLS_DISABLED_FEATURES'


@dataclass(frozen=True)
class Feature:
    """
    Describes an optional feature.

    :param str identifier: The unique name that is used in code and in the environment variable.
    :param str label: The name to show to the user.
    :param str description: What the add-on uses it for.
    :param tuple version: The first Blender version with the API.
    :param callable probe: Checks if the API is really there.
    """
    identifier: str
    label: str
    description: str
    version: tuple
    probe: Callable


_features = {}
_supported = {}


def register_feature(feature):
    """
    Adds a feature.

    :param Feature feature: A feature.
    """
    _features[feature.identifier] = feature
    _supported.pop(feature.identifier, None)


def get_features():
    """
    Gets all features.

    :return list[Feature]: The features, sorted by the version that introduced them.
    """
    return sorted(_features.values(), key=lambda feature: (feature.version, feature.label))


def is_supported(identifier):
    """
    Checks if the running Blender has the feature.

    :param str identifier: The name of the feature.
    :return bool: Whether the feature can be used.
    """
    if identifier not in _supported:
        feature = _features[identifier]
        _supported[identifier] = bpy.app.version[:2] >= feature.version and bool(feature.probe())
    return _supported[identifier]


def is_enabled(identifier):
    """
    Checks if the feature should be used.

    :param str identifier: The name of the feature.
    :return bool: Whether the feature is supported, and isn't turned off by the user.
    """
    if not is_supported(identifier):
        return False

    disabled = os.environ.get(DISABLED_FEATURES_VARIABLE, '').replace(' ', '').split(',')
    if identifier in disabled or 'all' in disabled:
        return False

    addon = bpy.context.preferences.addons.get(base_package)
    return getattr(addon and addon.preferences, 'use_newer_blender_features', True)


def _has_layout_function(name):
    return lambda: name in bpy.types.UILayout.bl_rna.functions


def _has_icon(name):
    return lambda: name in bpy.types.UILayout.bl_rna.functions['label'].parameters['icon'].enum_items


register_feature(Feature(
    'ui_link',
    'Styled links',
    'Shows links to the documentation as links instead of buttons',
    (5, 2),
    _has_layout_function('link')
))
register_feature(Feature(
    'ui_status_icons',
    'Status icons',
    'Uses the colored status icons for errors and warnings',
    (5, 2),
    _has_icon('STATUS_ERROR')
))
register_feature(Feature(
    'ui_multiline_label',
    'Wrapping labels',
    'Wraps long messages to the width of the window instead of to a fixed number of characters',
    (5, 3),
    _has_layout_function('label_multiline')
))


# ---------------- user interface ----------------
def get_icon(name):
    """
    Gets the icon for a status.

    :param str name: Either 'ERROR', 'WARNING' or 'INFO'.
    :return str: The name of an icon.
    """
    if is_enabled('ui_status_icons'):
        return f'STATUS_{name}'
    return {'WARNING': 'ERROR'}.get(name, name)


def draw_text(layout, text, icon='NONE', width=80):
    """
    Draws text that can be longer than a single line.

    :param UILayout layout: The layout to draw in.
    :param str text: The text, which can contain line breaks.
    :param str icon: The icon to show in front of the text.
    :param int width: The number of characters on a line, when Blender can't wrap the text itself.
    """
    if is_enabled('ui_multiline_label'):
        layout.label_multiline(text=text, icon=icon)
        return

    column = layout.column(align=True)
    lines = [line for paragraph in text.split('\n') for line in textwrap.wrap(paragraph, width) or ['']]
    for index, line in enumerate(lines):
        line_icon = icon
        if index and icon != 'NONE':
            # keeps the text aligned with the first line
            line_icon = 'BLANK1'
        column.label(text=line, icon=line_icon)


def draw_link(layout, text, url):
    """
    Draws a link to a website.

    :param UILayout layout: The layout to draw in.
    :param str text: The text of the link.
    :param str url: The address of the website.
    """
    if is_enabled('ui_link'):
        layout.link(url=url, text=text)
    else:
        layout.operator('wm.url_open', text=text, icon='URL').url = url


def draw_features(layout, preferences):
    """
    Draws the preference that turns the features on and off, and which ones are in use.

    :param UILayout layout: The layout to draw in.
    :param AddonPreferences preferences: The preferences of the add-on.
    """
    header, body = layout.panel(f'{base_package}_features', default_closed=True)
    header.label(text='Blender Version Features')
    if body:
        body.prop(preferences, 'use_newer_blender_features')
        column = body.column(align=True)
        for feature in get_features():
            row = column.row()
            row.active = is_enabled(feature.identifier)
            row.label(
                text=f'{feature.label} (Blender {".".join(str(number) for number in feature.version)}+)',
                icon='CHECKMARK' if is_enabled(feature.identifier) else 'REMOVE'
            )
            row.label(text=feature.description)
