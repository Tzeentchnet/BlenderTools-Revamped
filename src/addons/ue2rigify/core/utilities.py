# Copyright Epic Games, Inc. All Rights Reserved.

import math

import bpy

from . import actions as action_utilities
from ..constants import NODE_MODES, Rigify, SOURCE_ACTION_PREFIX

TRANSFORM_PROPERTIES = ['location', 'rotation_euler', 'rotation_quaternion', 'rotation_axis_angle', 'scale']


class RigError(Exception):
    """
    Raised when something is wrong with the rigs of the user.

    :param str title: A short description.
    :param str message: What is wrong, and how to fix it.
    :param str bone_name: The bone of the metarig that caused it.
    """
    def __init__(self, title, message, bone_name=''):
        super().__init__(f'{title}: {message}')
        self.title = title
        self.message = message
        self.bone_name = bone_name


def report_error(title, message, bone_name=''):
    """
    Shows an error to the user.

    :param str title: A short description.
    :param str message: What is wrong, and how to fix it.
    :param str bone_name: The bone of the metarig that can be shown to the user.
    """
    print(f'UE to Rigify: {title}: {message}')
    if not bpy.app.background:
        bpy.ops.ue2rigify.report_error('INVOKE_DEFAULT', title=title, message=message, bone_name=bone_name)


# ---------------- objects ----------------
def is_armature(self, scene_object):
    """
    Checks if the object can be used as a source rig.

    :param PropertyGroup self: The properties.
    :param Object scene_object: An object.
    :return bool: Whether the object is an armature that this add-on didn't make.
    """
    return scene_object.type == 'ARMATURE' and scene_object.name not in [Rigify.CONTROL_RIG_NAME, Rigify.META_RIG_NAME]


def is_rigify_enabled():
    """
    Checks if the Rigify add-on is enabled.

    :return bool: Whether the control rig can be generated.
    """
    return any(name.split('.')[-1] == 'rigify' for name in bpy.context.preferences.addons.keys())


def get_control_rig():
    """
    Gets the generated rig.

    :return Object: The control rig, or None.
    """
    return bpy.data.objects.get(Rigify.CONTROL_RIG_NAME)


def is_editing_nodes():
    """
    Checks if the links between the bones are being edited.

    :return bool: Whether the add-on is in one of the modes for this.
    """
    properties = getattr(bpy.context.scene, 'ue2rigify', None)
    return bool(properties and properties.previous_mode in NODE_MODES)


def is_in_view_layer(scene_object):
    """
    Checks if an object can be selected.

    :param Object scene_object: An object.
    :return bool: Whether the object is in the view layer.
    """
    return bpy.context.view_layer.objects.get(scene_object.name) == scene_object


def set_active_object(scene_object):
    """
    Selects a single object and makes it active, and leaves the mode that any other object is in.

    :param Object scene_object: An object, or None.
    """
    exit_modes()
    for selected_object in bpy.context.view_layer.objects.selected[:]:
        selected_object.select_set(False)
    if scene_object:
        scene_object.hide_set(False)
        scene_object.select_set(True)
    bpy.context.view_layer.objects.active = scene_object


def exit_modes():
    """
    Puts all objects in object mode.
    """
    view_layer = bpy.context.view_layer
    active_object = view_layer.objects.active
    for scene_object in view_layer.objects[:]:
        if scene_object.mode != 'OBJECT':
            view_layer.objects.active = scene_object
            bpy.ops.object.mode_set(mode='OBJECT')
    view_layer.objects.active = active_object


def remove_objects(objects):
    """
    Removes objects, and their data if nothing else uses it.

    :param list[Object] objects: The objects.
    """
    objects = list(objects)
    data_blocks = {scene_object.data for scene_object in objects if scene_object.data}
    bpy.data.batch_remove(objects)
    bpy.data.batch_remove([data_block for data_block in data_blocks if data_block.users == 0])


def remove_collection(name):
    """
    Removes a collection and all objects in it.

    :param str name: The name of the collection.
    """
    collection = bpy.data.collections.get(name)
    if collection:
        remove_objects(collection.objects)
        bpy.data.collections.remove(collection)


def move_to_collection(data_block, collection):
    """
    Moves an object or a collection to a collection.

    :param ID data_block: An object or a collection.
    :param Collection collection: The new parent.
    """
    attribute = 'objects' if isinstance(data_block, bpy.types.Object) else 'children'
    for parent in [bpy.context.scene.collection, *bpy.data.collections]:
        children = getattr(parent, attribute)
        if parent != collection and data_block.name in children:
            children.unlink(data_block)

    if data_block.name not in getattr(collection, attribute):
        getattr(collection, attribute).link(data_block)


# ---------------- animation ----------------
def get_strips(scene_object):
    """
    Gets the strips that have an action.

    :param Object scene_object: An object.
    :return list[tuple]: The tracks and strips.
    """
    if not scene_object or not scene_object.animation_data:
        return []
    return [
        (nla_track, strip)
        for nla_track in scene_object.animation_data.nla_tracks for strip in nla_track.strips
        if strip.action
    ]


def get_strip_attributes(scene_object):
    """
    Gets the settings of the strips and their tracks.

    :param Object scene_object: An object.
    :return dict: The settings for each action name.
    """
    return {
        strip.action.name: {
            'mute': nla_track.mute,
            'is_solo': nla_track.is_solo,
            'frame_start': strip.frame_start,
            'frame_end': strip.frame_end,
            'action_frame_start': strip.action_frame_start,
            'action_frame_end': strip.action_frame_end
        } for nla_track, strip in get_strips(scene_object)
    }


def set_strip_attributes(nla_track, strip, attributes):
    """
    Changes the settings of a strip and its track.

    :param NlaTrack nla_track: The track.
    :param NlaStrip strip: The strip.
    :param dict attributes: The settings from `get_strip_attributes`.
    """
    nla_track.mute = attributes['mute']
    # setting this to false would end the solo of another track
    if attributes['is_solo']:
        nla_track.is_solo = True

    # the end can't be in front of the start, so make room first
    strip.frame_end = max(strip.frame_end, attributes['frame_end'])
    strip.frame_start = attributes['frame_start']
    strip.frame_end = attributes['frame_end']


def remove_strips(scene_object, condition):
    """
    Removes strips, and the tracks that are empty afterward.

    :param Object scene_object: An object.
    :param callable condition: Is called with a strip, and returns whether to remove it.
    """
    nla_tracks = scene_object.animation_data.nla_tracks
    for nla_track in list(nla_tracks):
        for strip in list(nla_track.strips):
            if condition(strip):
                nla_track.strips.remove(strip)
        if not nla_track.strips:
            nla_tracks.remove(nla_track)


def stash_active_action(scene_object):
    """
    Makes sure that the active action is also in a strip.

    :param Object scene_object: An object.
    """
    animation_data = scene_object.animation_data
    if not animation_data or not animation_data.action:
        return

    action = animation_data.action
    if any(strip.action == action for _, strip in get_strips(scene_object)):
        return

    nla_track = animation_data.nla_tracks.new()
    nla_track.name = action.name
    action_utilities.new_strip(scene_object, nla_track, action, slot=animation_data.action_slot)


def set_action_strip(scene_object, action, attributes):
    """
    Puts an action in a track of its own.

    :param Object scene_object: An object.
    :param Action action: An action.
    :param dict attributes: The settings from `get_strip_attributes`.
    """
    name = action.name.removeprefix(SOURCE_ACTION_PREFIX)
    remove_strips(scene_object, lambda strip: strip.action == action)
    nla_track = scene_object.animation_data.nla_tracks.new()
    nla_track.name = name
    strip = action_utilities.new_strip(
        scene_object,
        nla_track,
        action,
        name=name,
        start=attributes['frame_start']
    )
    set_strip_attributes(nla_track, strip, attributes)


def sync_strips(control_rig, source_rig):
    """
    Gives the source rig the same tracks and strips as the control rig, with its own actions in them.

    :param Object control_rig: The control rig.
    :param Object source_rig: The source rig.
    """
    if not control_rig.animation_data:
        return

    animation_data = source_rig.animation_data or source_rig.animation_data_create()
    # find the slots before the strips are gone
    slots = {strip.action.name: strip.action_slot for _, strip in get_strips(source_rig)}
    for nla_track in list(animation_data.nla_tracks):
        animation_data.nla_tracks.remove(nla_track)

    for control_track in control_rig.animation_data.nla_tracks:
        source_track = animation_data.nla_tracks.new()
        source_track.name = control_track.name
        source_track.select = False

        for control_strip in control_track.strips:
            if not control_strip.action:
                continue

            action_name = f'{SOURCE_ACTION_PREFIX}{control_strip.action.name}'
            action = bpy.data.actions.get(action_name)
            if not action:
                # the animation was made on the control rig. The bones follow it because of their constraints, so the
                # action can stay empty
                action = bpy.data.actions.new(action_name)
                action.slots.new('OBJECT', source_rig.name)

            source_strip = action_utilities.new_strip(
                source_rig,
                source_track,
                action,
                name=control_strip.name,
                start=control_strip.frame_start,
                slot=slots.get(action_name)
            )
            set_strip_attributes(source_track, source_strip, {
                'mute': control_track.mute,
                'is_solo': control_track.is_solo,
                'frame_start': control_strip.frame_start,
                'frame_end': control_strip.frame_end
            })
            source_strip.select = False


def get_animated_names(action, slot):
    """
    Gets the bones that have transform animation.

    :param Action action: An action.
    :param ActionSlot slot: The slot that animates the rig.
    :return set[str]: The names of the bones. Has the name of the object socket when the object itself is animated.
    """
    names = set()
    for fcurve in action_utilities.get_fcurves(action, slot):
        name = get_animated_name(fcurve)
        if name:
            names.add(name)
    return names


def get_animated_name(fcurve):
    """
    Gets the bone that is moved by an animation curve.

    :param FCurve fcurve: An animation curve.
    :return str: The name of a bone, 'object' for the object itself, or None if the curve animates something else.
    """
    path, _, attribute = fcurve.data_path.rpartition('.')
    if attribute not in TRANSFORM_PROPERTIES:
        return None
    if not path:
        return 'object'
    if path.startswith('pose.bones["') and path.endswith('"]'):
        return bpy.utils.unescape_identifier(path[len('pose.bones["'):-len('"]')])
    return None


def get_frame_range(attributes):
    """
    Gets all whole frames of an action.

    :param dict attributes: The settings from `get_strip_attributes`.
    :return range: The frames.
    """
    start = math.floor(attributes['action_frame_start'])
    end = math.ceil(attributes['action_frame_end'])
    return range(start, max(start, end) + 1)
