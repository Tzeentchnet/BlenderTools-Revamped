# Copyright Epic Games, Inc. All Rights Reserved.
import bpy
from ..constants import ToolInfo, Extensions


class TOPBAR_MT_Import(bpy.types.Menu):
    """
    This defines a new class that will be the menu, "Import".
    """
    bl_idname = "TOPBAR_MT_Import"
    bl_label = "Import"

    def draw(self, context):
        self.layout.operator('wm.import_asset')


class TOPBAR_MT_Export(bpy.types.Menu):
    """
    This defines a new class that will be the menu, "Export".
    """
    bl_idname = "TOPBAR_MT_Export"
    bl_label = "Export"

    def draw(self, context):
        self.layout.operator('wm.send2ue')
        self.layout.operator('wm.settings_dialog')


class TOPBAR_MT_Utilities(bpy.types.Menu):
    """
    This defines a new class that will be the menu, "Utilities".
    """
    bl_idname = "TOPBAR_MT_Utilities"
    bl_label = "Utilities"

    def draw(self, context):
        self.layout.operator('send2ue.create_predefined_collections')
        self.layout.operator('send2ue.start_rpc_servers')

        operator_namespace = getattr(bpy.ops, ToolInfo.NAME.value, None)
        if operator_namespace:
            for namespace in dir(operator_namespace):
                if namespace.startswith(f'{Extensions.NAME}_'):
                    self.layout.operator(f'{ToolInfo.NAME.value}.{namespace}')


class TOPBAR_MT_Pipeline(bpy.types.Menu):
    """
    This defines a new class that will be the top most parent menu, "Pipeline".
    All the other action menu items are children of this.
    """
    bl_idname = "TOPBAR_MT_Pipeline"
    bl_label = "Pipeline"

    def draw(self, context):
        pass


def quick_access(self, context):
    self.layout.operator('wm.send2ue')

def add_quick_access_button():
    """
    Adds the push button next to the pipeline menu.
    """
    remove_quick_access_button()
    bpy.types.TOPBAR_MT_editor_menus.append(quick_access)


def remove_quick_access_button():
    """
    Removes the push button. Nothing happens if there is none.
    """
    bpy.types.TOPBAR_MT_editor_menus.remove(quick_access)


def pipeline_menu(self, context):
    """
    Creates the pipeline menu item. This will be referenced in other functions
    as a means of appending and removing it's contents from the top bar editor class
    definition.

    :param object self: This refers the the Menu class definition that this function will
    be appended to.
    :param object context: This parameter will take the current blender context by default,
    or can be passed an explicit context.
    """
    self.layout.menu(TOPBAR_MT_Pipeline.bl_idname)


def import_menu(self, context):
    """
    Creates the import menu item. This will be referenced in other functions
    as a means of appending and removing it's contents from the top bar editor class
    definition.

    :param object self: This refers the the Menu class definition that this function will
    be appended to.
    :param object context: This parameter will take the current blender context by default,
    or can be passed an explicit context.
    """
    self.layout.menu(TOPBAR_MT_Import.bl_idname)


def export_menu(self, context):
    """
    Creates the export menu item. This will be referenced in other functions
    as a means of appending and removing it's contents from the top bar editor class
    definition.

    :param object self: This refers the the Menu class definition that this function will
    be appended to.
    :param object context: This parameter will take the current blender context by default,
    or can be passed an explicit context.
    """
    self.layout.menu(TOPBAR_MT_Export.bl_idname)


def utilities_menu(self, context):
    """
    Creates the utilities menu item. This will be referenced in other functions
    as a means of appending and removing it's contents from the top bar editor class
    definition.

    :param object self: This refers the the Menu class definition that this function will
    be appended to.
    :param object context: This parameter will take the current blender context by default,
    or can be passed an explicit context.
    """
    self.layout.menu(TOPBAR_MT_Utilities.bl_idname)


def add_pipeline_menu():
    """
    Adds the Parent "Pipeline" menu item by appending the pipeline_menu()
    function to the top bar editor class definition.
    """
    # the menu can also have been created by another tool
    if not hasattr(bpy.types, TOPBAR_MT_Pipeline.bl_idname):
        bpy.utils.register_class(TOPBAR_MT_Pipeline)
        bpy.types.TOPBAR_MT_editor_menus.append(pipeline_menu)

    for draw_function in pipeline_menu_items:
        # removing does nothing if it isn't there yet
        bpy.types.TOPBAR_MT_Pipeline.remove(draw_function)
        bpy.types.TOPBAR_MT_Pipeline.append(draw_function)


def remove_parent_menu():
    """
    Removes the Parent "Pipeline" menu item by removing the pipeline_menu()
    function from the top bar editor class definition.
    """
    pipeline_class = getattr(bpy.types, TOPBAR_MT_Pipeline.bl_idname, None)
    if pipeline_class:
        for draw_function in pipeline_menu_items:
            pipeline_class.remove(draw_function)

    if TOPBAR_MT_Pipeline.is_registered:
        bpy.types.TOPBAR_MT_editor_menus.remove(pipeline_menu)
        bpy.utils.unregister_class(TOPBAR_MT_Pipeline)


pipeline_menu_items = [
    import_menu,
    export_menu,
    utilities_menu
]

menu_classes = [
    TOPBAR_MT_Export,
    TOPBAR_MT_Import,
    TOPBAR_MT_Utilities
]


def register():
    """
    Registers the menu classes when the addon is enabled.
    """
    for menu_class in menu_classes:
        if not hasattr(bpy.types, menu_class.bl_idname):
            bpy.utils.register_class(menu_class)


def unregister():
    """
    Unregisters the menu classes when the addon is disabled.
    """
    remove_quick_access_button()
    remove_parent_menu()

    for menu_class in menu_classes:
        if hasattr(bpy.types, menu_class.bl_idname):
            bpy.utils.unregister_class(menu_class)
