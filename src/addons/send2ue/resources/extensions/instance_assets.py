# Copyright Epic Games, Inc. All Rights Reserved.

import bpy
import os
from send2ue.constants import UnrealTypes
from send2ue.core.actions import get_fcurves, get_suitable_slot
from send2ue.core.extension import ExtensionBase
from send2ue.core.utilities import (
    convert_blender_rotation_to_unreal_rotation,
    convert_blender_to_unreal_location,
    get_armature_modifier_rig_object,
    get_asset_name
)
from send2ue.dependencies.unreal import UnrealRemoteCalls as UnrealCalls
from send2ue.dependencies.rpc.factory import make_remote

# the asset data of the first object that uses each of the instanced meshes
INSTANCED_ASSETS = {}


class InstanceAssetsExtension(ExtensionBase):
    name = 'instance_assets'

    # ------------ read/write ---------------
    use_object_origin_state: bpy.props.BoolProperty(default=False)

    # ------------ ui -----------------------
    place_in_active_level: bpy.props.BoolProperty(
        default=False,
        name='Place in active level',
        description='Spawns assets in the active level at the same location they are positioned in the blender scene'
    )
    use_mesh_instances: bpy.props.BoolProperty(
        default=False,
        name='Use mesh instances',
        description=(
            'Instances static and skeletal meshes in the active level. If the data on an object is linked it will not '
            'be re-imported, just instanced. Note that this will force the asset to take on the name of its mesh data, '
            'rather than its object name, and the actors in the unreal level will match the blender object name'
        )
    )

    @staticmethod
    def _rename_asset(asset_data, name, properties):
        """
        Renames the asset data with the given name.

        :param dict asset_data: A mutable dictionary of asset data for the current asset.
        :param str name: The new name of the asset.
        """
        asset_name = get_asset_name(name, properties)

        # rename the asset path to the mesh data name instead of the object name
        asset_path_parts = asset_data['asset_path'].split('/')
        asset_path_parts[-1] = asset_name
        asset_data['asset_path'] = '/'.join(asset_path_parts)

        # rename the file path to the mesh data name instead of the object name
        file_path = asset_data['file_path']
        _, ext = os.path.splitext(file_path)
        asset_data['file_path'] = os.path.join(
            os.path.dirname(file_path),
            f'{asset_name}{ext}'
        )

    def pre_operation(self, properties):
        """
        Defines the pre operation logic that stores the scene property group as accessible data for the extension.

        :param Send2UeSceneProperties properties: The scene property group that contains all the addon properties.
        """
        INSTANCED_ASSETS.clear()
        if self.place_in_active_level:
            self.use_object_origin_state = properties.use_object_origin
            properties.use_object_origin = True

    def post_operation(self, properties):
        """
        Defines the post operation logic that will be run after the send to unreal operation.

        :param Send2UeSceneProperties properties: The scene property group that contains all the addon properties.
        """
        if self.place_in_active_level:
            properties.use_object_origin = self.use_object_origin_state

    def pre_mesh_export(self, asset_data, properties):
        """
        Defines the pre mesh export logic that will be an injected operation.

        :param dict asset_data: A mutable dictionary of asset data for the current asset.
        :param Send2UeSceneProperties properties: The scene property group that contains all the addon properties.
        """
        if self.use_mesh_instances:
            mesh_object = bpy.data.objects.get(asset_data['_mesh_object_name'])
            mesh_instance_name = mesh_object.data.name

            # the same mesh on another rig is a different skeletal mesh
            instance_key = (mesh_instance_name, None)
            if asset_data['_asset_type'] == UnrealTypes.SKELETAL_MESH:
                rig_object = get_armature_modifier_rig_object(mesh_object) or mesh_object.parent
                if rig_object and rig_object.data:
                    instance_key = (mesh_instance_name, rig_object.data.name)

            # don't export this mesh again
            if instance_key in INSTANCED_ASSETS:
                asset_data['skip'] = True

            self._rename_asset(asset_data, mesh_instance_name, properties)
            # the asset paths can still change after this, so keep the data instead of the path
            asset_data['_instance_key'] = list(instance_key)
            INSTANCED_ASSETS.setdefault(instance_key, asset_data)

    def post_import(self, asset_data, properties):
        """
        Defines the post import logic that will be an injected operation.

        :param dict asset_data: A mutable dictionary of asset data for the current asset.
        :param Send2UeSceneProperties properties: The scene property group that contains all the addon properties.
        """
        if self.place_in_active_level:
            unique_name = None
            location = [0, 0, 0]
            rotation = [0, 0, 0]
            scale = [1, 1, 1]

            asset_type = asset_data['_asset_type']

            # static and skeletal meshes use the mesh objects transforms
            if asset_type in [
                UnrealTypes.STATIC_MESH,
                UnrealTypes.SKELETAL_MESH
            ]:
                scene_object = bpy.data.objects.get(asset_data['_mesh_object_name'])
                if scene_object.parent and scene_object.parent.type == 'EMPTY':
                    scene_object = scene_object.parent

                unique_name = scene_object.name
                location = scene_object.matrix_world.translation[:]
                if asset_type == UnrealTypes.STATIC_MESH:
                    # these also include the transforms of the parents
                    rotation = scene_object.matrix_world.to_euler()
                    scale = scene_object.matrix_world.to_scale()[:]
                else:
                    # the transforms of the armature are already part of the skeletal mesh
                    rotation = scene_object.matrix_local.to_euler()
                    scale = scene_object.matrix_local.to_scale()[:]

            # anim sequences use the transforms of the first frame of the action
            if asset_type == UnrealTypes.ANIM_SEQUENCE:
                # the transforms default to the armature object location
                scene_object = bpy.data.objects.get(asset_data['_armature_object_name'])
                location = list(scene_object.matrix_world.translation)
                rotation = scene_object.matrix_local.to_euler()
                scale = scene_object.matrix_local.to_scale()[:]

                action = bpy.data.actions.get(asset_data['_action_name'])
                unique_name = action.name

                # otherwise the if location is in the action curves, that first frame determines
                # the actors location in the level
                for fcurve in get_fcurves(action, get_suitable_slot(action, scene_object)):
                    if fcurve.data_path == 'location':
                        location[fcurve.array_index] = fcurve.evaluate(action.frame_range[0])

            if unique_name:
                # an instance uses the asset that was imported for the first object with the same mesh
                instance_key = tuple(asset_data.get('_instance_key', []))
                instanced_asset = INSTANCED_ASSETS.get(instance_key, asset_data)
                make_remote(UnrealCalls).instance_asset(
                    instanced_asset['asset_path'],
                    convert_blender_to_unreal_location(location),
                    convert_blender_rotation_to_unreal_rotation(rotation),
                    list(scale),
                    unique_name
                )

    def draw_import(self, dialog, layout, properties):
        """
        Defines the draw method for the extension under the `Export` tab.
        """
        box = layout.box()
        box.label(text='Instance Assets:')
        row = box.row()
        dialog.draw_property(self, row, 'place_in_active_level')
        row = box.row()
        if not self.place_in_active_level:
            row.enabled = False
        dialog.draw_property(self, row, 'use_mesh_instances')
