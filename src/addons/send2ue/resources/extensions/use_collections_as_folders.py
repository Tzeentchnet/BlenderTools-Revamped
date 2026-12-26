# Copyright Epic Games, Inc. All Rights Reserved.

import bpy
import os
from send2ue.core.extension import ExtensionBase
from send2ue.core import utilities
from send2ue.constants import ToolInfo, UnrealTypes


class UseCollectionsAsFoldersExtension(ExtensionBase):
    name = 'use_collections_as_folders'
    use_collections_as_folders: bpy.props.BoolProperty(
        name="Use collections as folders",
        default=False,
        description=(
            "This uses the collection hierarchy in your scene as sub folders from "
            "the specified mesh folder in your unreal project"
        )
    )

    def _set_export_folder(self, asset_data, scene_object, properties):
        """
        Puts the exported file in a folder that is named after the collections of the object.

        :param dict asset_data: A mutable dictionary of asset data for the current asset.
        :param object scene_object: The object that is in the collections.
        :param Send2UeSceneProperties properties: The scene property group that contains all the addon properties.
        """
        if self.use_collections_as_folders and scene_object:
            export_path = self.get_full_export_path(properties, asset_data['_asset_type'], scene_object)
            # another extension could have changed the name, so only change the folder
            file_name = os.path.basename(asset_data['file_path'])
            self.update_asset_data({
                'file_path': os.path.join(export_path, file_name)
            })

    @staticmethod
    def _get_scene_object(asset_data):
        """
        Gets the object that determines which collections are used for an asset.

        :param dict asset_data: The asset data of the current asset.
        :return object: A object, or None if it does not exist.
        """
        asset_type = asset_data.get('_asset_type')
        if asset_type == UnrealTypes.ANIM_SEQUENCE:
            # an action isn't in any collection, but its armature is
            return bpy.data.objects.get(asset_data.get('_armature_object_name', ''))

        if asset_type == UnrealTypes.GROOM:
            object_name = asset_data.get('_object_name', '')
            if asset_data.get('_particle_object_name'):
                return utilities.get_mesh_object_for_groom_name(object_name)
            return bpy.data.objects.get(object_name)

        return bpy.data.objects.get(asset_data.get('_mesh_object_name', ''))

    def pre_animation_export(self, asset_data, properties):
        """
        Defines the pre animation export logic that uses blender collections as unreal folders

        :param dict asset_data: A mutable dictionary of asset data for the current asset.
        :param Send2UeSceneProperties properties: The scene property group that contains all the addon properties.
        """
        self._set_export_folder(asset_data, self._get_scene_object(asset_data), properties)

    def pre_mesh_export(self, asset_data, properties):
        """
        Defines the pre mesh export logic that uses blender collections as unreal folders

        :param dict asset_data: A mutable dictionary of asset data for the current asset.
        :param Send2UeSceneProperties properties: The scene property group that contains all the addon properties.
        """
        self._set_export_folder(asset_data, self._get_scene_object(asset_data), properties)

    def pre_groom_export(self, asset_data, properties):
        """
        Defines the pre groom export logic that uses blender collections as unreal folders

        :param dict asset_data: A mutable dictionary of asset data for the current asset.
        :param Send2UeSceneProperties properties: The scene property group that contains all the addon properties.
        """
        self._set_export_folder(asset_data, self._get_scene_object(asset_data), properties)

    def get_full_export_path(self, properties, asset_type, scene_object):
        """
        Gets the unreal export path when use_collections_as_folders extension is active.

        :param object properties: The property group that contains variables that maintain the addon's correct state.
        :param str asset_type: The unreal type of asset.
        :param object scene_object: A object.
        :return str: The full export path for the given asset.
        """
        game_path = utilities.get_export_folder_path(properties, asset_type)
        sub_path = self.get_collections_as_path(scene_object, properties)
        export_path = os.path.join(game_path, sub_path)
        return export_path

    def pre_import(self, asset_data, properties):
        """
        Defines the pre import logic that uses blender collections as unreal folders

        :param dict asset_data: A mutable dictionary of asset data for the current asset.
        :param Send2UeSceneProperties properties: The scene property group that contains all the addon properties.
        """
        scene_object = self._get_scene_object(asset_data)
        if not self.use_collections_as_folders or not scene_object:
            return

        asset_type = asset_data['_asset_type']
        # another extension could have changed the name, so only change the folder
        asset_name = asset_data['asset_path'].split('/')[-1]
        import_path = self.get_full_import_path(properties, asset_type, scene_object)
        self.update_asset_data({
            'asset_folder': import_path,
            'asset_path': f'{import_path}{asset_name}'
        })

        if asset_type == UnrealTypes.ANIM_SEQUENCE:
            # update skeletal asset path now that it is under new collections path
            self.update_asset_data({
                'skeleton_asset_path': utilities.get_skeleton_asset_path(
                    scene_object,
                    properties,
                    self.get_full_import_path,
                    scene_object,
                )
            })

    def get_full_import_path(self, properties, asset_type, scene_object):
        """
        Gets the unreal import path when use_collections_as_folders extension is active.

        :param object properties: The property group that contains variables that maintain the addon's correct state.
        :param str asset_type: The unreal type of asset.
        :param object scene_object: A object.
        :return str: The full import path for the given asset.
        """
        game_path = utilities.get_import_path(properties, asset_type)
        sub_path = self.get_collections_as_path(scene_object, properties)
        if sub_path:
            import_path = f'{game_path}{sub_path}/'
        else:
            import_path = f'{game_path}'
        return import_path

    def get_collections_as_path(self, scene_object, properties):
        """
        Walks the collection hierarchy till it finds the given scene object.

        :param object scene_object: A object.
        :param Send2UeSceneProperties properties: The scene property group that contains all the addon properties.
        :return str: The sub path to the given scene object.
        """
        parent_names = []
        if self.use_collections_as_folders and len(scene_object.users_collection) > 0:
            parent_collection = scene_object.users_collection[0]
            parent_collection_name = utilities.get_asset_name(parent_collection.name, properties)
            if parent_collection_name != ToolInfo.EXPORT_COLLECTION.value:
                parent_names.append(parent_collection_name)
            if len(parent_names) > 0:
                self.set_parent_collection_names(parent_collection, parent_names, properties)
                parent_names.reverse()
                return '/'.join(parent_names).replace(f'{ToolInfo.EXPORT_COLLECTION.value}/', '')

        return ''

    def set_parent_collection_names(self, collection, parent_names, properties):
        """
        This function recursively adds the parent collection names to the given list until.

        :param object collection: A collection.
        :param list parent_names: A list of parent collection names.
        :param Send2UeSceneProperties properties: The scene property group that contains all the addon properties.
        :return list: A list of parent collection names.
        """
        for parent_collection in bpy.data.collections:
            if collection.name in parent_collection.children.keys():
                parent_collection_name = utilities.get_asset_name(parent_collection.name, properties)
                if parent_collection_name != ToolInfo.EXPORT_COLLECTION.value:
                    parent_names.append(parent_collection_name)
                self.set_parent_collection_names(parent_collection, parent_names, properties)
                return None

    def draw_paths(self, dialog, layout, properties):
        """
        Draws an interface for the use_collections_as_folders option under the paths tab.

        :param Send2UnrealDialog dialog: The dialog class.
        :param bpy.types.UILayout layout: The extension layout area.
        :param Send2UeSceneProperties properties: The scene property group that contains all the addon properties.
        """
        dialog.draw_property(self, layout, 'use_collections_as_folders')
