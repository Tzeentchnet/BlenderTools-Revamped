# Copyright Epic Games, Inc. All Rights Reserved.
"""
Changes how the rigs are shown in each mode, and restores the settings of the user afterward.
"""

import json

import bpy

from . import utilities
from ..constants import Viewport


def get_spaces():
    """
    Gets all 3D views.

    :return list[SpaceView3D]: The 3D views.
    """
    return [
        space for screen in bpy.data.screens for area in screen.areas for space in area.spaces
        if space.type == 'VIEW_3D'
    ]


def get_rig_state(rig):
    """
    Gets how a rig is shown.

    :param Object rig: A rig.
    :return dict: The settings.
    """
    return {
        'object': {
            'display_type': rig.display_type,
            'show_in_front': rig.show_in_front
        },
        'armature': {
            'pose_position': rig.data.pose_position,
            'show_names': rig.data.show_names,
            'use_mirror_x': rig.data.use_mirror_x,
            'show_bone_colors': rig.data.show_bone_colors
        },
        'hidden': {scene_object.name: scene_object.hide_get() for scene_object in get_family(rig)},
        'bones': {
            bone.name: {
                'custom_shape': bone.custom_shape.name if bone.custom_shape else None,
                'scale': list(bone.custom_shape_scale_xyz),
                'palette': bone.color.palette
            } for bone in rig.pose.bones
        }
    }


def set_rig_state(rig, state):
    """
    Restores how a rig is shown.

    :param Object rig: A rig.
    :param dict state: The settings from `get_rig_state`.
    """
    for attribute, value in state['object'].items():
        setattr(rig, attribute, value)
    for attribute, value in state['armature'].items():
        setattr(rig.data, attribute, value)
    for scene_object in get_family(rig):
        scene_object.hide_set(state['hidden'].get(scene_object.name, scene_object.hide_get()))
    for bone in rig.pose.bones:
        bone_state = state['bones'].get(bone.name)
        if bone_state:
            bone.custom_shape = bpy.data.objects.get(bone_state['custom_shape'] or '')
            bone.custom_shape_scale_xyz = bone_state['scale']
            bone.color.palette = bone_state['palette']


def get_family(rig):
    """
    Gets the rig and its meshes.

    :param Object rig: A rig.
    :return list[Object]: The objects that can be hidden.
    """
    return [scene_object for scene_object in [rig, *rig.children] if utilities.is_in_view_layer(scene_object)]


def save_state(properties, rig):
    """
    Remembers the settings of the user.

    :param PropertyGroup properties: The properties of the add-on.
    :param Object rig: The source rig.
    """
    tool_settings = bpy.context.scene.tool_settings
    spaces = get_spaces()
    properties.viewport_state = json.dumps({
        'use_snap': tool_settings.use_snap,
        'snap_elements': sorted(tool_settings.snap_elements),
        'relationship_lines': spaces[0].overlay.show_relationship_lines if spaces else True,
        'rig': get_rig_state(rig)
    })


def restore_state(properties, rig):
    """
    Restores the settings of the user.

    :param PropertyGroup properties: The properties of the add-on.
    :param Object rig: The source rig.
    """
    if not properties.viewport_state:
        return

    state = json.loads(properties.viewport_state)
    properties.viewport_state = ''
    tool_settings = bpy.context.scene.tool_settings
    tool_settings.snap_elements = set(state['snap_elements'])
    tool_settings.use_snap = state['use_snap']
    for space in get_spaces():
        space.overlay.show_relationship_lines = state['relationship_lines']
    if rig:
        set_rig_state(rig, state['rig'])

    display_object = bpy.data.objects.get(Viewport.DISPLAY_SPHERE)
    if display_object and display_object.users == 0:
        bpy.data.objects.remove(display_object)


def apply_settings(rig_settings):
    """
    Changes how rigs are shown, selects them and sets their mode. The last one becomes the active object.

    :param list[tuple] rig_settings: Each rig with its settings from `settings/viewport_settings.py`.
    """
    utilities.set_active_object(None)
    tool_settings = bpy.context.scene.tool_settings

    for rig, settings in rig_settings:
        rig.display_type = settings['display_type']
        rig.show_in_front = settings['show_in_front']
        rig.data.pose_position = settings['pose_position']
        rig.data.show_names = settings['show_names']
        rig.data.use_mirror_x = settings['use_mirror_x']
        tool_settings.use_snap = settings['use_snap']
        tool_settings.snap_elements = settings['snap_elements']
        for space in get_spaces():
            space.overlay.show_relationship_lines = settings['relationship_lines']
        for child in rig.children:
            if utilities.is_in_view_layer(child):
                child.hide_set(settings['hide_rig_mesh'])

        if settings['red_sphere_bones']:
            show_spheres(rig)

        visible_collections = settings.get('visible_bone_collections')
        if visible_collections:
            for collection in rig.data.collections_all:
                collection.is_visible = collection.name in visible_collections

        # hidden objects can't have a mode
        rig.hide_set(settings['hidden'])
        if settings['hidden']:
            continue
        rig.select_set(settings['selected'])
        bpy.context.view_layer.objects.active = rig
        if settings['mode'] != 'OBJECT':
            bpy.ops.object.mode_set(mode=settings['mode'])
            if settings['mode'] == 'POSE':
                for bone in rig.pose.bones:
                    bone.select = False


def show_spheres(rig):
    """
    Shows the bones as red spheres, which makes it easy to tell them from the bones of the control rig.

    :param Object rig: A rig.
    """
    display_object = bpy.data.objects.get(Viewport.DISPLAY_SPHERE)
    if not display_object:
        display_object = bpy.data.objects.new(Viewport.DISPLAY_SPHERE, None)
        display_object.empty_display_type = 'SPHERE'

    rig.data.show_bone_colors = True
    for bone in rig.pose.bones:
        bone.custom_shape = display_object
        bone.custom_shape_scale_xyz = (0.1, 0.1, 0.1)
        bone.color.palette = 'THEME01'
