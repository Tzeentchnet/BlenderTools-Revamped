# Copyright Epic Games, Inc. All Rights Reserved.

import os
import re
import sys
import bpy
import zlib
import inspect
import traceback
from abc import abstractmethod
from pathlib import Path
from importlib.util import module_from_spec, spec_from_file_location
from . import public_api, settings, utilities
from .. import __package__ as base_package
from ..constants import ToolInfo, Extensions, ExtensionTasks

# an extension is not allowed to add top level modules
EXTENSION_MODULE_PREFIX = f'{base_package}.loaded_extensions.'


def run_extension_filters(armature_objects, mesh_objects, hair_objects):
    """
    Runs all the filter methods on the registered extensions. The result with be the intersection of
    all filter methods.

    :param list[bpy.types.Object] armature_objects: The name space of the task to run.
    :param list[bpy.types.Object] mesh_objects: The name space of the task to run.
    :param list[Any] hair_objects: The name space of the task to run.
    :returns: A tuple which is a filtered list of armature objects, and a filtered list of meshes objects.
    :rtype: tuple(list, list)
    """
    for attribute in dir(bpy.context.scene.send2ue.extensions):
        filter_objects = getattr(
            getattr(bpy.context.scene.send2ue.extensions, attribute, object),
            ExtensionTasks.FILTER_OBJECTS.value,
            None
        )
        if filter_objects:
            filtered_armature_objects, filtered_mesh_objects, filtered_hair_objects = filter_objects(
                armature_objects,
                mesh_objects,
                hair_objects,
            )

            # get the intersection of the previous list values and the new filtered
            armature_objects = set(armature_objects).intersection(filtered_armature_objects)
            mesh_objects = set(mesh_objects).intersection(filtered_mesh_objects)
            hair_objects = set(hair_objects).intersection(filtered_hair_objects)

            # reorder the objects by name
            armature_objects = sorted(armature_objects, key=lambda obj: obj.name)
            mesh_objects = sorted(mesh_objects, key=lambda obj: obj.name)
            hair_objects = sorted(hair_objects, key=lambda obj: obj.name)

    return list(armature_objects), list(mesh_objects), list(hair_objects)


def run_extension_tasks(name_space):
    """
    Runs the task in the given name space.

    :param str name_space: The name space of the task to run.
    """
    for attribute in dir(bpy.context.scene.send2ue.extensions):
        task = getattr(getattr(bpy.context.scene.send2ue.extensions, attribute, object), name_space, None)
        if task:
            args = []
            asset_id = bpy.context.window_manager.send2ue.asset_id
            asset_data = bpy.context.window_manager.send2ue.asset_data.get(asset_id)

            # if there is current asset data add it to the args
            if name_space not in [ExtensionTasks.PRE_OPERATION.value, ExtensionTasks.POST_OPERATION.value]:
                args.append(asset_data)

            # add the addon properties to the args
            args.append(bpy.context.scene.send2ue)

            # call the task
            task(*args)


class ExtensionBase:
    # Set this to a list of operator classes that will be registered and added to the utilities submenu.
    utility_operators = []

    @property
    @abstractmethod
    def name(self):
        """
        The name of the extension that all properties and operators will be namespaced under.
        """
        raise NotImplementedError('A name must be defined for the extension class.')

    def draw_validations(self, dialog, layout, properties):
        """
        Can be overridden to draw an interface for the extension under the validations tab.

        :param Send2UnrealDialog dialog: The dialog class.
        :param bpy.types.UILayout layout: The extension layout area.
        :param Send2UeSceneProperties properties: The scene property group that contains all the addon properties.
        """
        pass

    def draw_export(self, dialog, layout, properties):
        """
        Can be overridden to draw an interface for the extension under the export tab.

        :param Send2UnrealDialog dialog: The dialog class.
        :param bpy.types.UILayout layout: The extension layout area.
        :param Send2UeSceneProperties properties: The scene property group that contains all the addon properties.
        """
        pass

    def draw_import(self, dialog, layout, properties):
        """
        Can be overridden to draw an interface for the extension under the import tab.

        :param Send2UnrealDialog dialog: The dialog class.
        :param bpy.types.UILayout layout: The extension layout area.
        :param Send2UeSceneProperties properties: The scene property group that contains all the addon properties.
        """
        pass

    def draw_paths(self, dialog, layout, properties):
        """
        Can be overridden to draw an interface for the extension under the paths tab.

        :param Send2UnrealDialog dialog: The dialog class.
        :param bpy.types.UILayout layout: The extension layout area.
        :param Send2UeSceneProperties properties: The scene property group that contains all the addon properties.
        """
        pass

    def pre_operation(self, properties):
        """
        Defines the pre operation logic that will be run before the send to unreal operation.

        :param Send2UeSceneProperties properties: The scene property group that contains all the addon properties.
        """
        pass

    def pre_validations(self, properties):
        """
        Defines the pre validation logic that will be an injected operation.

        :param Send2UeSceneProperties properties: The scene property group that contains all the addon properties.
        :returns: Whether or not the validation has passed.
        :rtype: bool
        """
        pass

    def post_validations(self,  properties):
        """
        Defines the post validation logic that will be an injected operation.

        :param Send2UeSceneProperties properties: The scene property group that contains all the addon properties.
        :returns: Whether or not the validation has passed.
        :rtype: bool
        """
        pass

    def pre_animation_export(self, asset_data, properties):
        """
        Defines the pre animation export logic that will be an injected operation.

        :param dict asset_data: A mutable dictionary of asset data for the current asset.
        :param Send2UeSceneProperties properties: The scene property group that contains all the addon properties.
        """
        pass

    def post_animation_export(self, asset_data, properties):
        """
        Defines the post animation export logic that will be an injected operation.

        :param dict asset_data: A mutable dictionary of asset data for the current asset.
        :param Send2UeSceneProperties properties: The scene property group that contains all the addon properties.
        """
        pass

    def pre_mesh_export(self, asset_data, properties):
        """
        Defines the pre mesh export logic that will be an injected operation.

        :param dict asset_data: A mutable dictionary of asset data for the current asset.
        :param Send2UeSceneProperties properties: The scene property group that contains all the addon properties.
        """
        pass

    def post_mesh_export(self, asset_data, properties):
        """
        Defines the post mesh export logic that will be an injected operation.

        :param dict asset_data: A mutable dictionary of asset data for the current asset.
        :param Send2UeSceneProperties properties: The scene property group that contains all the addon properties.
        """
        pass

    def pre_groom_export(self, asset_data, properties):
        """
        Defines the pre groom export logic that will be an injected operation.

        :param dict asset_data: A mutable dictionary of asset data for the current asset.
        :param Send2UeSceneProperties properties: The scene property group that contains all the addon properties.
        """
        pass

    def post_groom_export(self, asset_data, properties):
        """
        Defines the post groom export logic that will be an injected operation.

        :param dict asset_data: A mutable dictionary of asset data for the current asset.
        :param Send2UeSceneProperties properties: The scene property group that contains all the addon properties.
        """
        pass

    def pre_import(self, asset_data, properties):
        """
        Defines the pre import logic that will be an injected operation.

        :param dict asset_data: A mutable dictionary of asset data for the current asset.
        :param Send2UeSceneProperties properties: The scene property group that contains all the addon properties.
        """
        pass

    def post_import(self, asset_data, properties):
        """
        Defines the post import logic that will be an injected operation.

        :param dict asset_data: A mutable dictionary of asset data for the current asset.
        :param Send2UeSceneProperties properties: The scene property group that contains all the addon properties.
        """
        pass

    def post_operation(self, properties):
        """
        Defines the post operation logic that will be run after the send to unreal operation.

        :param Send2UeSceneProperties properties: The scene property group that contains all the addon properties.
        """
        pass

    def filter_objects(self, armature_objects, mesh_objects, hair_objects):
        """
        Defines a filter for the armature and mesh objects after they have been initially collected.

        :param list[object] armature_objects: A list of armature objects.
        :param list[object] mesh_objects: A list of mesh objects.
        :param list[object] hair_objects: A list of hair objects.
        :returns: A tuple which is a filtered list of armature objects, and a filtered list of meshes objects.
        :rtype: tuple(list, list, list)
        """
        return armature_objects, mesh_objects, hair_objects

    def update_asset_data(self, asset_data):
        """
        Updates the asset data dictionary on the current asset.

        :param dict asset_data: The asset data dictionary.
        """
        asset_id = bpy.context.window_manager.send2ue.asset_id
        bpy.context.window_manager.send2ue.asset_data[asset_id].update(asset_data)


def get_extension_classes_from_file(file_path):
    """
    Gets the extension classes that are defined in a python file.

    :param str file_path: The full path to a python file.
    :return list: A list of extension classes.
    """
    # this lets the file import from `send2ue`
    public_api.register()

    # the files can have the same name when they are in different folders
    name = re.sub(r'\W', '_', Path(file_path).stem)
    name = f'{EXTENSION_MODULE_PREFIX}{name}_{zlib.crc32(file_path.encode("utf-8")):08x}'
    spec = spec_from_file_location(name, file_path)
    module = module_from_spec(spec)
    # python needs to find the module by its name for some of its features, i.e. to get the source code of a function
    sys.modules[name] = module
    spec.loader.exec_module(module)

    return [
        value for value in vars(module).values()
        if inspect.isclass(value) and issubclass(value, ExtensionBase) and value.__module__ == module.__name__
    ]


class ExtensionFactory:
    # the loaded classes are shared, so that the operators and the properties of an extension come from the same module
    _extension_classes = None

    def __init__(self):
        self.source_path = Extensions.FOLDER

    @classmethod
    def clear_cache(cls):
        """
        Makes sure that the extension files are loaded again the next time that they are needed.
        """
        ExtensionFactory._extension_classes = None
        for name in list(sys.modules):
            if name.startswith(EXTENSION_MODULE_PREFIX):
                del sys.modules[name]

    @staticmethod
    def _get_utility_operators(extension_class):
        """
        Gets the utility operators that will be added to the utilities menu. This overrides the bl_idname
        so that the operators are namespaced correctly.

        :param ExtensionBase extension_class: An implement extension class.
        :return list: A list of operators.
        """
        utility_operators = []
        for operator_class in extension_class.utility_operators:
            bl_idname = (
                f'{ToolInfo.NAME.value}.{Extensions.NAME}_{extension_class.name}_{operator_class.__name__.lower()}'
            )
            operator_class.bl_idname = bl_idname[:61]
            utility_operators.append(operator_class)
        return utility_operators

    def _get_extension_files(self):
        """
        Gets the files that can have extensions in them.

        :return list[str]: The full paths of python files.
        """
        folder_paths = []

        # add in the additional extensions from the addons preferences
        addon = bpy.context.preferences.addons.get(base_package)
        if addon and addon.preferences:
            for extension_folder in addon.preferences.extension_folder_list:
                folder_path = bpy.path.abspath(extension_folder.folder_path)
                if folder_path and os.path.isdir(folder_path):
                    folder_paths.append(folder_path)

        # add in the extensions that shipped with the addon
        folder_paths.append(self.source_path)

        return [
            os.path.join(folder_path, file_name)
            for folder_path in folder_paths
            for file_name in sorted(os.listdir(folder_path))
            if file_name.endswith('.py')
        ]

    def _get_extension_classes(self):
        """
        Gets the extension classes.

        :return list: A list of extension classes.
        """
        if ExtensionFactory._extension_classes is None:
            extension_classes = {}
            for file_path in self._get_extension_files():
                try:
                    for extension_class in get_extension_classes_from_file(file_path):
                        # the extensions from the preferences go before the ones that shipped with the addon
                        extension_classes.setdefault(extension_class.name, extension_class)
                except Exception:
                    # a mistake in one extension must not disable the addon
                    print(f'{ToolInfo.LABEL.value}: The extension "{file_path}" could not be loaded!')
                    traceback.print_exc()
            ExtensionFactory._extension_classes = list(extension_classes.values())

        return ExtensionFactory._extension_classes

    def create_utility_operators(self):
        """
        Creates all the extensions utility operators.
        """
        operator_classes = []

        for extension_class in self._get_extension_classes():
            # get the utility operators on the class
            operator_classes.extend(self._get_utility_operators(extension_class))

        # register the extension utility operators
        for operator_class in operator_classes:
            if not utilities.get_operator_class_by_bl_idname(operator_class.bl_idname):
                bpy.utils.register_class(operator_class)

    def get_property_group_class(self):
        """
        Gets the property data class of the extension.
        """
        data = settings.get_settings()
        data[Extensions.NAME] = {}

        for extension_class in self._get_extension_classes():
            data[Extensions.NAME][extension_class.name] = {}

            # get the properties
            for attribute, value in inspect.get_annotations(extension_class).items():
                data[Extensions.NAME][extension_class.name][attribute] = value

            # get the extension methods and its parent class methods
            for attribute, value in extension_class.__dict__.items():
                if type(value).__name__ in ['function', 'staticmethod']:
                    data[Extensions.NAME][extension_class.name][attribute] = value

            # add the update asset method to the class
            data[Extensions.NAME][extension_class.name]['update_asset_data'] = ExtensionBase.update_asset_data

        return settings.create_property_group_class(
            class_name=f"{ToolInfo.NAME.value}SettingsGroup",
            properties=settings.convert_to_property_group(data=data)
        )

    @staticmethod
    def remove_property_data():
        """
        Removes all extension property data from the scene.
        """
        for scene in bpy.data.scenes:
            properties = getattr(scene, ToolInfo.NAME.value, None)
            if properties and hasattr(properties, Extensions.NAME):
                properties.property_unset(Extensions.NAME)

    @staticmethod
    def remove_utility_operators():
        """
        Removes all extension utility operators.
        """
        for class_name in dir(bpy.types):
            if class_name.startswith(f'{ToolInfo.NAME.value.upper()}_OT_{Extensions.NAME}_'):
                operator_class = getattr(bpy.types, class_name)
                bpy.utils.unregister_class(operator_class)
