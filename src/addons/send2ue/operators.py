# Copyright Epic Games, Inc. All Rights Reserved.

import os
import bpy
import queue
import threading
import traceback
from .constants import ToolInfo, ExtensionTasks
from .core import export, utilities, settings, validations, extension
from .ui import file_browser, dialog, addon_preferences
from .dependencies.rpc import blender_server
from .properties import register_scene_properties, unregister_scene_properties
from . import __package__ as base_package


class Send2Ue(bpy.types.Operator):
    """Push your assets to disk and/or an open unreal editor instance"""
    bl_idname = "wm.send2ue"
    bl_label = "Push Assets"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.timer = None
        self.max_step = 0
        self.state = {'description': ''}

        # the queue is shared with the functions that add the jobs
        self.execution_queue = bpy.app.driver_namespace.setdefault(ToolInfo.EXECUTION_QUEUE.value, queue.Queue())

    def show_progress(self, context):
        """
        Shows the progress in the status bar.
        """
        # Blender only accepts a function here, a method gives an error on each redraw
        def draw(header, draw_context):
            progress = draw_context.window_manager.send2ue.progress
            row = header.layout.row()
            row.progress(factor=progress / 100, text=f'{progress:.0f}%')
            row.label(text=state['description'])
            row.label(text='Cancel', icon='EVENT_ESC')

        state = self.state
        context.workspace.status_text_set(draw)

    def clear_queue(self):
        """
        Removes all jobs from the queue in a thread safe manner.
        """
        with self.execution_queue.mutex:
            self.execution_queue.queue.clear()

    def run_next_job(self, context):
        """
        Runs the first job in the queue.
        """
        window_properties = context.window_manager.send2ue
        function, args, kwargs, message, asset_id, attribute = self.execution_queue.get()

        # set the current asset id
        window_properties.asset_id = asset_id
        # run the function
        function(*args, **kwargs)

        # update the progress
        if self.max_step:
            window_properties.progress = (1 - self.execution_queue.qsize() / self.max_step) * 100
        file_name = window_properties.asset_data.get(asset_id, {}).get(attribute)
        self.state['description'] = message.format(attribute=utilities.get_asset_name_from_file_name(file_name))

    def modal(self, context, event):
        if event.type == 'ESC':
            self.finish(context)
            self.report({'WARNING'}, 'Cancelled. Assets that were already sent are not removed.')
            return {'CANCELLED'}

        if event.type == 'TIMER':
            if self.execution_queue.empty():
                self.finish(context)
                self.report({'INFO'}, 'Finished!')
                return {'FINISHED'}

            try:
                self.run_next_job(context)
            except Exception as error:
                self.finish(context)
                return self.report_exception(error)

            utilities.refresh_all_areas()

        return {'RUNNING_MODAL'}

    def invoke(self, context, event):
        if not utilities.is_unreal_connected():
            return {'CANCELLED'}

        # run the full send to unreal operation which queues all the jobs
        self.clear_queue()
        context.window_manager.send2ue.progress = 0
        try:
            self.pre_operation()
            export.send2ue(context.scene.send2ue)
        # if validations fail
        except Exception as error:
            self.finish(context)
            return self.report_exception(error)

        self.max_step = self.execution_queue.qsize()
        if not self.max_step:
            self.finish(context)
            self.report({'WARNING'}, 'Nothing was sent. Check the assets in the Export collection and the validations.')
            return {'CANCELLED'}

        # start a timer in the operators modal that processes the queued jobs
        context.window_manager.modal_handler_add(self)
        self.timer = context.window_manager.event_timer_add(0.01, window=context.window)
        self.show_progress(context)
        return {'RUNNING_MODAL'}

    def execute(self, context):
        if not utilities.is_unreal_connected():
            return {'CANCELLED'}

        self.clear_queue()
        try:
            self.pre_operation()
            export.send2ue(context.scene.send2ue)

            # process the queued functions
            while not self.execution_queue.empty():
                self.run_next_job(context)
        finally:
            self.finish(context)
        return {'FINISHED'}

    def report_exception(self, error):
        """
        Shows an error to the user.

        :param Exception error: The error.
        """
        # if in dev mode raise the error instead of reporting it
        if os.environ.get('SEND2UE_DEV'):
            raise error

        # the full details go to the console
        traceback.print_exception(error)
        self.report({'ERROR'}, str(error))
        return {'CANCELLED'}

    def finish(self, context):
        """
        Stops the operation and restores the scene.
        """
        self.clear_queue()
        if self.timer:
            context.window_manager.event_timer_remove(self.timer)
            self.timer = None
            context.workspace.status_text_set(None)
        self.post_operation()

    def pre_operation(self):
        # get the current state of the scene and its objects
        self.state['context'] = utilities.get_current_context()

        # unpack the textures for export if needed
        self.state['unpacked_images'] = utilities.unpack_textures()

        # sets the current frame to 0
        bpy.context.scene.frame_current = 0

        # run the pre export extensions
        extension.run_extension_tasks(ExtensionTasks.PRE_OPERATION.value)

    def post_operation(self):
        # each of these has to be done, even if one of the others fails
        try:
            # run the post export extensions
            extension.run_extension_tasks(ExtensionTasks.POST_OPERATION.value)
        finally:
            try:
                utilities.restore_unpacked_textures(self.state.get('unpacked_images', []))
            finally:
                # restore the previous state of the scene and its objects
                if self.state.get('context'):
                    utilities.set_context(self.state['context'])

                # the override is only meant for a single operation
                bpy.context.window_manager.send2ue.object_collection_override.clear()


class SettingsDialog(bpy.types.Operator, dialog.Send2UnrealDialog):
    """Open the settings dialog to modify the tool properties"""
    bl_idname = "wm.settings_dialog"
    bl_label = "Settings Dialog"

    def execute(self, context):
        return {'FINISHED'}

    def invoke(self, context, event):
        return context.window_manager.invoke_popup(self, width=600)


class ImportAsset(bpy.types.Operator, file_browser.ImportAsset):
    """Import a file that came from unreal"""
    bl_idname = "wm.import_asset"
    bl_label = "Import Asset"
    bl_options = {'REGISTER', 'UNDO'}
    filename_ext = ".fbx"

    def execute(self, context):
        properties = bpy.context.scene.send2ue
        validation_manager = validations.ValidationManager(properties)
        if not validation_manager.validate_scene_scale():
            return {'CANCELLED'}
        utilities.import_asset(self.filepath, bpy.context.window_manager.send2ue)
        return {'FINISHED'}


class CreatePredefinedCollections(bpy.types.Operator):
    """Creates the pre-defined collection 'Export' that is needed to collect asset data."""
    bl_options = {'REGISTER', 'UNDO'}
    bl_idname = "send2ue.create_predefined_collections"
    bl_label = "Create Pre-defined Collections"

    def execute(self, context):
        utilities.create_collections()
        return {'FINISHED'}


class SaveTemplate(bpy.types.Operator, file_browser.ExportTemplate):
    """Saves the current state of the properties to the specified template file"""
    bl_idname = 'send2ue.save_template'
    bl_label = 'Save Template'
    filename_ext = '.json'

    def execute(self, context):
        settings.save_template(self.filepath)
        return {'FINISHED'}


class LoadTemplate(bpy.types.Operator, file_browser.ImportTemplate):
    """Loads the specified template file into the template folder location"""
    bl_idname = 'send2ue.load_template'
    bl_label = 'Load Template'
    filename_ext = '.json'

    def execute(self, context):
        settings.load_template(self.filepath)
        return {'FINISHED'}


class RemoveTemplate(bpy.types.Operator):
    """Remove the selected settings template"""
    bl_idname = "send2ue.remove_template"
    bl_label = "Delete this template?"

    def execute(self, context):
        properties = bpy.context.scene.send2ue
        settings.remove_template(properties)
        return {'FINISHED'}

    def invoke(self, context, event):
        wm = context.window_manager
        return wm.invoke_confirm(self, event)


class ReloadExtensions(bpy.types.Operator):
    """Reload the extensions files"""
    bl_idname = "send2ue.reload_extensions"
    bl_label = "Reload Extensions"

    def execute(self, context):
        addon = bpy.context.preferences.addons.get(base_package)
        if addon:
            for extension_folder in addon.preferences.extension_folder_list:
                if extension_folder.folder_path:
                    if not os.path.isdir(bpy.path.abspath(extension_folder.folder_path)):
                        self.report({'ERROR'}, f'"{extension_folder.folder_path}" is not a folder path on disk.')
                        return {'CANCELLED'}

        extension_factory = extension.ExtensionFactory()

        # remove the extension operators
        extension_factory.remove_utility_operators()

        # remove the properties
        unregister_scene_properties()

        # load the files again
        extension_factory.clear_cache()

        # re-create the utility operators
        extension_factory.create_utility_operators()

        # re-create the properties again
        register_scene_properties()

        return {'FINISHED'}


class StartRPCServers(bpy.types.Operator):
    """Bootstraps unreal and blender with rpc server threads, so that they are ready for remote calls."""
    bl_idname = 'send2ue.start_rpc_servers'
    bl_label = 'Start RPC Servers'

    def execute(self, context):
        # ensure the open unreal editor is bootstrapped with the rpc server
        if not utilities.is_unreal_connected():
            return {'CANCELLED'}

        # start the blender rpc server if its not already running
        if 'BlenderRPCServer' not in [thread.name for thread in threading.enumerate()]:
            rpc_server = blender_server.RPCServer()
            rpc_server.start(threaded=True)

        return {'FINISHED'}


class GenericUIListOperator:
    """Mix-in class containing functionality shared by operators
    that deal with managing Blender list entries."""
    bl_options = {'REGISTER', 'UNDO', 'INTERNAL'}

    list_path: bpy.props.StringProperty()
    active_index_path: bpy.props.StringProperty()

    def get_list(self, context):
        return addon_preferences.get_context_attr(context, self.list_path)

    def get_active_index(self, context):
        return addon_preferences.get_context_attr(context, self.active_index_path)

    def set_active_index(self, context, index):
        addon_preferences.set_context_attr(context, self.active_index_path, index)


class UILIST_ADDON_PREFERENCES_OT_entry_remove(GenericUIListOperator, bpy.types.Operator):
    """Remove the selected entry from the list"""

    bl_idname = "uilist.addon_preferences_entry_remove"
    bl_label = "Remove Selected Entry"

    def execute(self, context):
        addon_preferences = context.preferences.addons[base_package]
        my_list = self.get_list(addon_preferences)
        active_index = self.get_active_index(addon_preferences)

        my_list.remove(active_index)
        to_index = min(active_index, len(my_list) - 1)
        self.set_active_index(addon_preferences, to_index)

        return {'FINISHED'}


class UILIST_ADDON_PREFERENCES_OT_entry_add(GenericUIListOperator, bpy.types.Operator):
    """Add an entry to the list after the current active item"""

    bl_idname = "uilist.addon_preferences_entry_add"
    bl_label = "Add Entry"

    def execute(self, context):
        addon_preferences = context.preferences.addons[base_package]
        my_list = self.get_list(addon_preferences)
        active_index = self.get_active_index(addon_preferences)

        to_index = min(len(my_list), active_index + 1)

        my_list.add()
        my_list.move(len(my_list) - 1, to_index)
        self.set_active_index(addon_preferences, to_index)

        return {'FINISHED'}


operator_classes = [
    Send2Ue,
    SettingsDialog,
    ImportAsset,
    CreatePredefinedCollections,
    RemoveTemplate,
    SaveTemplate,
    LoadTemplate,
    ReloadExtensions,
    StartRPCServers,
    UILIST_ADDON_PREFERENCES_OT_entry_remove,
    UILIST_ADDON_PREFERENCES_OT_entry_add,
]


def register():
    """
    Registers the operators.
    """
    for operator_class in operator_classes:
        if not utilities.get_operator_class_by_bl_idname(operator_class.bl_idname):
            bpy.utils.register_class(operator_class)

    # register the extension utility operators
    extension_factory = extension.ExtensionFactory()
    extension_factory.create_utility_operators()


def unregister():
    """
    Unregisters the operators.
    """
    # remove the extension operators
    extension_factory = extension.ExtensionFactory()
    extension_factory.remove_utility_operators()

    # unregister the classes
    for operator_class in operator_classes:
        if utilities.get_operator_class_by_bl_idname(operator_class.bl_idname):
            bpy.utils.unregister_class(operator_class)
