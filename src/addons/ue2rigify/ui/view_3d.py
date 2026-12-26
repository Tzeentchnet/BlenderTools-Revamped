# Copyright Epic Games, Inc. All Rights Reserved.

import bpy

from ..constants import Modes, NODE_MODES, Template, ToolInfo
from ..core import features, templates, utilities

_key_map_items = []


class UE2RIGIFY_PT_toolkit(bpy.types.Panel):
    """
    This class defines the user interface for the panel in the tab in the 3d view
    """
    bl_label = 'UE to Rigify Toolkit'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = ToolInfo.LABEL.value

    def draw(self, context):
        """
        Draws the panel.

        :param Context context: The 3d view context.
        """
        properties = context.scene.ue2rigify
        layout = self.layout
        layout.use_property_split = True
        layout.use_property_decorate = False

        if not utilities.is_rigify_enabled():
            column = layout.column()
            column.alert = True
            features.draw_text(column, 'The Rigify add-on is disabled', icon=features.get_icon('ERROR'), width=35)
            layout.operator('preferences.addon_enable', text='Enable Rigify').module = 'rigify'
            return

        is_new = properties.selected_rig_template == Template.CREATE_NEW
        mode = properties.previous_mode

        row = layout.row()
        # everything that is generated belongs to this rig
        row.enabled = mode == Modes.SOURCE.name
        row.prop(properties, 'source_rig')

        layout = layout.column()
        layout.enabled = bool(properties.source_rig)
        if not properties.selected_rig_template:
            # the template was removed since the file was saved
            features.draw_text(
                layout,
                'The template of this file does not exist anymore',
                icon=features.get_icon('WARNING'),
                width=35
            )
            layout.operator('ue2rigify.set_default')
            return

        row = layout.row(align=True)
        row.prop(properties, 'selected_rig_template')
        if not is_new and templates.is_edited(properties.selected_rig_template):
            is_bundled = templates.is_bundled(properties.selected_rig_template)
            row.operator('ue2rigify.remove_rig_template', text='', icon='LOOP_BACK' if is_bundled else 'TRASH')
        if not is_new:
            layout.prop(properties, 'selected_mode')

        layout.separator()
        if mode == Modes.METARIG.name:
            if is_new:
                layout.prop(properties, 'selected_starter_metarig_template')
                layout.prop(properties, 'new_template_name')
            self.draw_button(layout, 'ue2rigify.save_metarig', 'FILE_TICK')

        elif mode in NODE_MODES:
            self.draw_button(layout, 'ue2rigify.save_rig_nodes', 'FILE_TICK')

        elif mode == Modes.CONTROL.name:
            layout.prop(properties, 'bake_every_bone')
            row = layout.row()
            row.scale_y = 1.5
            row.operator('ue2rigify.revert_to_source_rig', icon='LOOP_BACK')
            row.operator('ue2rigify.bake_from_rig_to_rig', icon='ACTION')

        else:
            layout.prop(properties, 'overwrite_control_animations')
            self.draw_button(layout, 'ue2rigify.convert_to_control_rig', 'ARMATURE_DATA')

    @staticmethod
    def draw_button(layout, operator, icon):
        """
        Draws the main button of a mode.
        """
        row = layout.row()
        row.scale_y = 1.5
        row.operator(operator, icon=icon)


class UE2RIGIFY_MT_link_bones(bpy.types.Menu):
    """
    This class defines the pie menu that links the selected bones
    """
    bl_label = 'Link Bones'

    def draw(self, context):
        """
        Draws the pie menu.

        :param Context context: The 3d view context.
        """
        pie = self.layout.menu_pie()
        pie.operator('ue2rigify.create_nodes_from_selected_bones')
        pie.operator('ue2rigify.create_link_from_selected_bones')


classes = [
    UE2RIGIFY_PT_toolkit,
    UE2RIGIFY_MT_link_bones
]


def register():
    """
    Registers the user interface of the 3d view when the addon is enabled.
    """
    for view_class in classes:
        bpy.utils.register_class(view_class)

    # Blender has no key configurations in the background
    key_config = bpy.context.window_manager.keyconfigs.addon
    if key_config:
        # the operator only works while the links are edited. In other modes the shortcut keeps its normal function
        key_map = key_config.keymaps.new(name='Pose')
        key_map_item = key_map.keymap_items.new('ue2rigify.link_pie_menu', 'ONE', 'PRESS', alt=True)
        _key_map_items.append((key_map, key_map_item))


def unregister():
    """
    Unregisters the user interface of the 3d view when the addon is disabled.
    """
    for key_map, key_map_item in _key_map_items:
        key_map.keymap_items.remove(key_map_item)
    _key_map_items.clear()

    for view_class in reversed(classes):
        if view_class.is_registered:
            bpy.utils.unregister_class(view_class)
