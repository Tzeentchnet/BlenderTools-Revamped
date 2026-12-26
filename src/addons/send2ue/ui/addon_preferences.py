# Copyright Epic Games, Inc. All Rights Reserved.

import bpy
from pathlib import Path
from ..constants import ToolInfo
from ..core import features
from ..properties import Send2UeAddonProperties, ExtensionFolder
from .. import __package__ as base_package


def get_context_attr(context, data_path):
    """Return the value of a context member based on its data path."""
    return context.path_resolve(data_path)


def set_context_attr(context, data_path, value):
    """Set the value of a context member based on its data path."""
    owner_path, attr_name = data_path.rsplit('.', 1)
    owner = context.path_resolve(owner_path)
    setattr(owner, attr_name, value)


def _draw_add_remove_buttons(
    *,
    layout,
    list_path,
    active_index_path,
    list_length,
):
    """Draw the +/- buttons to add and remove list entries."""
    props = layout.operator("uilist.addon_preferences_entry_add", text="", icon='ADD')
    props.list_path = list_path
    props.active_index_path = active_index_path

    row = layout.row()
    row.enabled = list_length > 0
    props = row.operator("uilist.addon_preferences_entry_remove", text="", icon='REMOVE')
    props.list_path = list_path
    props.active_index_path = active_index_path


def draw_ui_list(
        layout,
        context,
        class_name="UI_UL_list",
        *,
        unique_id,
        list_path,
        active_index_path,
        insertion_operators=True,
        menu_class_name="",
        **kwargs,
):
    """
    This overrides the draw_ui_list function from the generic_ui_list module
    so that we can draw the add and remove buttons for a list in the addon preferences.
    By default, the generic_ui_list module buttons link to ops that receive the scene
    context, which is not what we want in this case. So we had to create new ops that
    do this job.
    """

    row = layout.row()

    list_owner_path, list_prop_name = list_path.rsplit('.', 1)
    list_owner = get_context_attr(context, list_owner_path)

    index_owner_path, index_prop_name = active_index_path.rsplit('.', 1)
    index_owner = get_context_attr(context, index_owner_path)

    list_to_draw = get_context_attr(context, list_path)

    row.template_list(
        class_name,
        unique_id,
        list_owner, list_prop_name,
        index_owner, index_prop_name,
        rows=4 if list_to_draw else 1,
        **kwargs,
    )

    col = row.column()

    if insertion_operators:
        _draw_add_remove_buttons(
            layout=col,
            list_path=list_path,
            active_index_path=active_index_path,
            list_length=len(list_to_draw),
        )
        layout.separator()

    if menu_class_name:
        col.menu(menu_class_name, icon='DOWNARROW_HLT', text="")
        col.separator()

    # Return the right-side column.
    return col


class FOLDER_UL_extension_path(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_prop_name):
        row = layout.row()
        row.alert = False
        if item.folder_path and not Path(item.folder_path).exists():
            row.alert = True
        row.prop(item, "folder_path", text="", emboss=False)


class SendToUnrealPreferences(Send2UeAddonProperties, bpy.types.AddonPreferences):
    """
    This class creates the settings interface in the send to unreal addon.
    """
    bl_idname = base_package

    def draw(self, context):
        """
        This defines the draw method, which is in all Blender UI types that create interfaces.

        :param context: The context of this interface.
        """
        layout = self.layout
        layout.use_property_split = True
        layout.use_property_decorate = False

        features.draw_link(layout.row(), 'Documentation', ToolInfo.DOCUMENTATION.value)

        header, body = layout.panel(f'{base_package}_interface')
        header.label(text='Interface')
        if body:
            body.prop(self, 'quick_access_button')
            body.prop(self, 'show_sidebar_panel')
            body.prop(self, 'automatically_create_collections')

        header, body = layout.panel(f'{base_package}_connection')
        header.label(text='Unreal Connection')
        if body:
            body.prop(self, 'rpc_response_timeout')
            body.prop(self, 'multicast_ttl')
            body.prop(self, 'multicast_group_endpoint')
            body.prop(self, 'command_endpoint')

        header, body = layout.panel(f'{base_package}_extensions')
        header.label(text='Extensions Repo Paths')
        if body:
            draw_ui_list(
                body.row(),
                context=context.preferences.addons[base_package],
                class_name="FOLDER_UL_extension_path",
                list_path="preferences.extension_folder_list",
                active_index_path="preferences.extension_folder_list_active_index",
                unique_id="extension_folder_list_id",
                insertion_operators=True
            )
            body.operator('send2ue.reload_extensions', text='Reload All Extensions', icon='FILE_REFRESH')

        features.draw_features(layout, self)

classes = [
    ExtensionFolder,
    FOLDER_UL_extension_path,
    SendToUnrealPreferences
]


def register():
    """
    Registers the addon preferences when the addon is enabled.
    """
    for preferences_class in classes:
        if not preferences_class.is_registered:
            bpy.utils.register_class(preferences_class)


def unregister():
    """
    Unregisters the addon preferences when the addon is disabled.
    """
    for preferences_class in reversed(classes):
        if preferences_class.is_registered:
            bpy.utils.unregister_class(preferences_class)
