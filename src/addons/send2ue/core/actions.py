# Copyright (c) 2026 TzeentchNet. Licensed under the MIT License.
"""
Helpers for slotted actions.

Since Blender 5.0 the animation curves of an action are stored per slot, and an action only animates an object when one
of its slots is assigned as well.

This file is identical in `send2ue` and `ue2rigify`, because extensions can not share code. A test checks that they stay
the same.
"""

from bpy_extras import anim_utils


def get_channelbags(action, slot=None):
    """
    Gets the containers of the animation curves.

    :param Action action: An action.
    :param ActionSlot slot: Only get the curves of this slot. All slots are used if not given.
    :return list[ActionChannelbag]: The containers of the animation curves.
    """
    if not action:
        return []

    return [
        channelbag
        for layer in action.layers
        for strip in layer.strips
        if strip.type == 'KEYFRAME'
        for channelbag in strip.channelbags
        if slot is None or channelbag.slot_handle == slot.handle
    ]


def get_fcurves(action, slot=None):
    """
    Gets the animation curves of an action. The list is a copy, so curves can be removed while looping over it.

    :param Action action: An action.
    :param ActionSlot slot: Only get the curves of this slot. All slots are used if not given.
    :return list[FCurve]: The animation curves.
    """
    return [fcurve for channelbag in get_channelbags(action, slot) for fcurve in channelbag.fcurves]


def remove_fcurves(action, condition, slot=None):
    """
    Removes all animation curves that meet a condition.

    :param Action action: An action.
    :param callable condition: A function that is called with an animation curve, and returns whether to remove it.
    :param ActionSlot slot: Only remove the curves of this slot. All slots are used if not given.
    :return int: The number of removed curves.
    """
    count = 0
    for channelbag in get_channelbags(action, slot):
        for fcurve in list(channelbag.fcurves):
            if condition(fcurve):
                channelbag.fcurves.remove(fcurve)
                count += 1
    return count


def get_suitable_slot(action, scene_object):
    """
    Gets the slot of the action that animates the object.

    :param Action action: An action.
    :param Object scene_object: The animated object.
    :return ActionSlot: The slot, or None if the action has no slot for objects.
    """
    if not action or not scene_object:
        return None

    animation_data = scene_object.animation_data
    if animation_data:
        # the slot that is in use is always the best match
        if animation_data.action == action and animation_data.action_slot:
            return animation_data.action_slot

        for nla_track in animation_data.nla_tracks:
            for strip in nla_track.strips:
                if strip.action == action and strip.action_slot:
                    return strip.action_slot

    # then the slot that was created for this object
    for slot in action.slots:
        if slot.target_id_type == 'OBJECT' and slot.name_display == scene_object.name:
            return slot

    return anim_utils.action_get_first_suitable_slot(action, 'OBJECT')


def assign_action(scene_object, action, slot=None):
    """
    Sets the active action of an object, and makes sure that it animates the object.

    :param Object scene_object: An object.
    :param Action action: An action, or None to clear the active action.
    :param ActionSlot slot: The slot to use. Picks the most suitable one if not given.
    """
    if not action:
        if scene_object.animation_data:
            scene_object.animation_data.action = None
        return

    slot = slot or get_suitable_slot(action, scene_object)
    animation_data = scene_object.animation_data or scene_object.animation_data_create()
    animation_data.action = action
    if slot and animation_data.action_slot != slot:
        animation_data.action_slot = slot


def new_strip(scene_object, nla_track, action, name='', start=None, slot=None):
    """
    Creates a strip that animates the object.

    :param Object scene_object: The object that has the track.
    :param NlaTrack nla_track: The track to add the strip to.
    :param Action action: An action.
    :param str name: The name of the strip. Uses the name of the action if not given.
    :param int start: The first frame. Uses the start of the action if not given.
    :param ActionSlot slot: The slot to use. Picks the most suitable one if not given.
    :return NlaStrip: The new strip.
    """
    slot = slot or get_suitable_slot(action, scene_object)
    if start is None:
        start = int(action.frame_range[0])

    strip = nla_track.strips.new(name=name or action.name, start=int(start), action=action)
    if slot and strip.action_slot != slot:
        strip.action_slot = slot
    return strip
