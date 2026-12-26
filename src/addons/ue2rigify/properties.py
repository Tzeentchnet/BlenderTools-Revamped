# Copyright Epic Games, Inc. All Rights Reserved.

import bpy

from .constants import Modes, ToolInfo
from .core import modes, templates, utilities
from .settings import tool_tips


class UE2RigifyProperties(bpy.types.PropertyGroup):
    """
    Defines a property group that lives in the scene.
    """
    # --------------------- state ------------------
    # what the scene is set up for, which can be different from what is selected in the user interface
    previous_mode: bpy.props.StringProperty(description='The mode that the scene is in', default=Modes.SOURCE.name)
    previous_template: bpy.props.StringProperty(description='The template that the scene uses')
    previous_source_rig: bpy.props.PointerProperty(type=bpy.types.Object)

    # these are saved as json, so that they are still there after loading the file, and are part of the undo history
    control_state: bpy.props.StringProperty(description='What has to be restored after the control mode')
    viewport_state: bpy.props.StringProperty(description='The viewport settings to restore in the source mode')
    metadata_checksum: bpy.props.StringProperty(description='Shows whether the generated rig is still up to date')

    # --------------------- user interface properties ------------------
    source_rig: bpy.props.PointerProperty(
        name='Source',
        description=tool_tips.source_rig,
        poll=utilities.is_armature,
        type=bpy.types.Object,
        update=modes.on_source_rig_changed
    )
    selected_rig_template: bpy.props.EnumProperty(
        name='Template',
        description=tool_tips.rig_template_tool_tip,
        items=templates.get_selectable_template_items,
        update=modes.on_template_changed
    )
    selected_mode: bpy.props.EnumProperty(
        name='Mode',
        description=tool_tips.mode_tool_tip,
        items=templates.get_mode_items,
        update=modes.on_mode_changed
    )
    selected_starter_metarig_template: bpy.props.EnumProperty(
        name='Metarig',
        description=tool_tips.starter_metarig_template_tool_tip,
        items=templates.get_starter_metarig_items,
        update=modes.on_starter_metarig_changed
    )
    new_template_name: bpy.props.StringProperty(
        name='Template Name',
        default='',
        maxlen=35,
        description=tool_tips.new_template_name
    )
    overwrite_control_animations: bpy.props.BoolProperty(
        name='Overwrite Animation',
        default=False,
        description=tool_tips.overwrite_animation
    )
    bake_every_bone: bpy.props.BoolProperty(
        name='Bake Every Bone',
        default=True,
        description=tool_tips.bake_every_bone
    )

    # node editor properties
    mirror_constraints: bpy.props.BoolProperty(
        name='X-Axis Mirror',
        default=True,
        description=tool_tips.mirror_constraints
    )
    left_x_mirror_token: bpy.props.StringProperty(
        name='Left',
        default='_l',
        maxlen=35,
        description=tool_tips.left_x_mirror_token
    )
    right_x_mirror_token: bpy.props.StringProperty(
        name='Right',
        default='_r',
        maxlen=35,
        description=tool_tips.right_x_mirror_token
    )


def register():
    """
    Registers the property group class and adds it to the scene when the addon is enabled.
    """
    bpy.utils.register_class(UE2RigifyProperties)
    setattr(bpy.types.Scene, ToolInfo.NAME.value, bpy.props.PointerProperty(type=UE2RigifyProperties))


def unregister():
    """
    Unregisters the property group class and removes it from the scene when the addon is disabled.
    """
    if hasattr(bpy.types.Scene, ToolInfo.NAME.value):
        delattr(bpy.types.Scene, ToolInfo.NAME.value)
    if UE2RigifyProperties.is_registered:
        bpy.utils.unregister_class(UE2RigifyProperties)
