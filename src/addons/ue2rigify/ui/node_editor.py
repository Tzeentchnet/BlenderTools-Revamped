# Copyright Epic Games, Inc. All Rights Reserved.

import bpy

from ..constants import Nodes
from ..core import utilities


def is_bone_node_editor(context):
    """
    Checks if the node editor shows the links between the bones.

    :param Context context: The context.
    :return bool: Whether the links can be edited.
    """
    return context.space_data.tree_type == Nodes.TREE_TYPE and utilities.is_editing_nodes()


class UE2RIGIFY_PT_node_tools(bpy.types.Panel):
    """
    This class defines the user interface for the panel in the tool tab in the node editor
    """
    bl_label = 'Node Tools'
    bl_space_type = 'NODE_EDITOR'
    bl_region_type = 'UI'
    bl_category = 'Tool'

    @classmethod
    def poll(cls, context):
        return is_bone_node_editor(context)

    def draw(self, context):
        """
        Draws the panel.

        :param Context context: The node editor context.
        """
        properties = context.scene.ue2rigify
        layout = self.layout
        layout.use_property_split = True
        layout.use_property_decorate = False

        layout.prop(properties, 'mirror_constraints')
        column = layout.column(align=True)
        column.enabled = properties.mirror_constraints
        column.prop(properties, 'left_x_mirror_token')
        column.prop(properties, 'right_x_mirror_token')

        column = layout.column()
        column.scale_y = 1.5
        column.operator('ue2rigify.align_active_node_sockets')
        column.operator('ue2rigify.combine_selected_nodes')
        column.operator('ue2rigify.save_rig_nodes', icon='FILE_TICK')


def draw_add_menu(self, context):
    """
    Adds the bones to the menu that adds nodes.
    """
    if is_bone_node_editor(context):
        # these open a search popup, which needs the invoke function
        self.layout.operator_context = 'INVOKE_DEFAULT'
        self.layout.operator('ue2rigify.add_bone_node', text='Source Rig Bone...').rig = 'SOURCE'
        self.layout.operator('ue2rigify.add_bone_node', text='Control Rig Bone...').rig = 'CONTROL'


def register():
    """
    Registers the user interface of the node editor when the addon is enabled.
    """
    bpy.utils.register_class(UE2RIGIFY_PT_node_tools)
    bpy.types.NODE_MT_add.append(draw_add_menu)


def unregister():
    """
    Unregisters the user interface of the node editor when the addon is disabled.
    """
    # removing it is an error when it was never added
    if draw_add_menu in getattr(bpy.types.NODE_MT_add.draw, '_draw_funcs', []):
        bpy.types.NODE_MT_add.remove(draw_add_menu)
    if UE2RIGIFY_PT_node_tools.is_registered:
        bpy.utils.unregister_class(UE2RIGIFY_PT_node_tools)
