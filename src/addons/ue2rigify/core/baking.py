# Copyright Epic Games, Inc. All Rights Reserved.
"""
Copies the animation from one rig to the other one.
"""

import bpy
from bpy_extras import anim_utils

from . import actions as action_utilities
from . import templates, utilities
from ..constants import Modes, Nodes, SOURCE_ACTION_PREFIX


def bake_action(rig, action, frames, bone_names, bake_object):
    """
    Bakes the visual transforms to an action.

    :param Object rig: The rig that is moved by its constraints.
    :param Action action: The active action of the rig.
    :param range frames: The frames to bake.
    :param set[str] bone_names: The bones to bake.
    :param bool bake_object: Whether to bake the transforms of the object too.
    """
    if not bone_names and not bake_object:
        return

    # only replace the curves that are baked, so that for example curves of custom properties are kept
    baked_names = bone_names | ({Nodes.OBJECT_SOCKET} if bake_object else set())
    action_utilities.remove_fcurves(
        action,
        lambda fcurve: utilities.get_animated_name(fcurve) in baked_names,
        slot=rig.animation_data.action_slot
    )

    selected_names = {bone.name for bone in rig.pose.bones if bone.select}
    try:
        for bone in rig.pose.bones:
            bone.select = bone.name in bone_names

        anim_utils.bake_action(
            rig,
            action=action,
            frames=frames,
            bake_options=anim_utils.BakeOptions(
                only_selected=True,
                do_pose=bool(bone_names),
                do_object=bake_object,
                do_visual_keying=True,
                do_constraint_clear=False,
                do_parents_clear=False,
                do_clean=False,
                do_location=True,
                do_rotation=True,
                do_scale=True,
                do_bbone=False,
                do_custom_props=False
            )
        )
    finally:
        for bone in rig.pose.bones:
            bone.select = bone.name in selected_names


def get_bake_names(to_rig, animated_names, links, bake_to_source, bake_every_bone):
    """
    Gets what has to be baked.

    :param Object to_rig: The rig to bake to.
    :param set[str] animated_names: What is animated on the other rig.
    :param list[dict] links: The links from the other rig to this one.
    :param bool bake_to_source: Whether this bakes to the source rig.
    :param bool bake_every_bone: Whether to include bones that are not linked to an animated bone.
    :return set[str]: The names of the bones, and of the object socket.
    """
    names = {
        link['to_socket'] for link in links
        if bake_every_bone or link['from_socket'] in animated_names
    }
    if bake_every_bone and bake_to_source:
        names.update(bone.name for bone in to_rig.pose.bones)

    return {name for name in names if name == Nodes.OBJECT_SOCKET or name in to_rig.pose.bones}


def get_action_pair(from_action, to_rig, bake_to_source):
    """
    Gets the action to bake to.

    :param Action from_action: The action to bake.
    :param Object to_rig: The rig to bake to.
    :param bool bake_to_source: Whether this bakes to the source rig.
    :return tuple: The action, and whether it already existed.
    """
    if bake_to_source:
        name = f'{SOURCE_ACTION_PREFIX}{from_action.name}'
    else:
        if not from_action.name.startswith(SOURCE_ACTION_PREFIX):
            from_action.name = f'{SOURCE_ACTION_PREFIX}{from_action.name}'
        name = from_action.name.removeprefix(SOURCE_ACTION_PREFIX)

    action = bpy.data.actions.get(name)
    if action:
        return action, True

    action = bpy.data.actions.new(name)
    action.slots.new('OBJECT', to_rig.name)
    return action, False


def bake_between_rigs(from_rig, to_rig, properties, bake_to_source=False):
    """
    Bakes all actions of a rig to the rig that is constrained to it.

    :param Object from_rig: The rig that has the animation.
    :param Object to_rig: The rig that is constrained to the other one.
    :param PropertyGroup properties: The properties of the add-on.
    :param bool bake_to_source: Whether this bakes from the control rig to the source rig.
    """
    if not from_rig.animation_data:
        return

    links = templates.get_links(
        properties.previous_template,
        Modes.FK_TO_SOURCE.name,
        reverse=not bake_to_source
    )
    if not links:
        return

    utilities.stash_active_action(from_rig)
    active_action = from_rig.animation_data.action
    from_strips = {}
    for _, strip in utilities.get_strips(from_rig):
        from_strips.setdefault(strip.action, strip.action_slot)
    attributes = {
        action: utilities.get_strip_attributes(from_rig)[action.name] for action in from_strips
    }

    if not to_rig.animation_data:
        to_rig.animation_data_create()

    # the strips must not have an effect on the action that is baked
    use_nla = [(rig.animation_data, rig.animation_data.use_nla) for rig in (from_rig, to_rig)]
    frame = bpy.context.scene.frame_current
    new_active_action = None
    try:
        for animation_data, _ in use_nla:
            animation_data.use_nla = False

        for from_action, from_slot in from_strips.items():
            is_active = from_action == active_action
            to_action, exists = get_action_pair(from_action, to_rig, bake_to_source)
            action_utilities.assign_action(to_rig, to_action)
            action_utilities.assign_action(from_rig, from_action, from_slot)

            if bake_to_source or properties.overwrite_control_animations or not exists:
                names = get_bake_names(
                    to_rig,
                    utilities.get_animated_names(from_action, from_slot),
                    links,
                    bake_to_source,
                    properties.bake_every_bone
                )
                bake_action(
                    to_rig,
                    to_action,
                    utilities.get_frame_range(attributes[from_action]),
                    names - {Nodes.OBJECT_SOCKET},
                    Nodes.OBJECT_SOCKET in names
                )

            if bake_to_source:
                # the action of the control rig isn't needed anymore, so the original action gets its name back
                name = from_action.name
                action_attributes = attributes.pop(from_action)
                bpy.data.actions.remove(from_action)
                to_action.name = name
            else:
                # the control rig is removed in the other modes, so nothing else keeps its actions
                to_action.use_fake_user = True
                action_attributes = attributes[from_action]

            utilities.set_action_strip(to_rig, to_action, action_attributes)
            if is_active:
                new_active_action = to_action
    finally:
        for animation_data, value in use_nla:
            animation_data.use_nla = value
        if not bake_to_source:
            action_utilities.assign_action(from_rig, active_action)
        action_utilities.assign_action(to_rig, new_active_action)
        bpy.context.scene.frame_set(frame)
