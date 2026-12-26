# Copyright Epic Games, Inc. All Rights Reserved.
"""
FBX export tuned for Unreal Engine.

Blender's own FBX exporter does all of the work here. While an export is running a handful of its helpers are
wrapped, so that armatures, bones, bind poses and object origins come out the way Unreal expects them. Wrapping the
helpers, rather than keeping modified copies of the exporter's functions, means this keeps working when Blender
changes the body of those functions.
"""

import contextlib
import importlib
from dataclasses import dataclass

import bpy
from mathutils import Matrix, Vector

from ..constants import UnrealTypes

# Blender works in meters and Unreal in centimeters
SCALE_FACTOR = 100


class FbxExportError(RuntimeError):
    """
    Raised when the Blender FBX exporter reports an error or doesn't have the functions that need to be wrapped.
    """


@dataclass(frozen=True)
class UnrealFbxOptions:
    """
    The options that are specific to exporting for Unreal.

    :param bool use_object_origin: Whether to center the export on the object origin instead of the world origin.
    :param str root_name: The name to give the armature object in the file, which unreal uses as the root bone name.
    :param bool object_name_as_root: Whether to use the name of the armature object as the root bone name.
    :param str asset_type: The unreal type of the asset that is being exported.
    :param str pivot_name: The name of the object that static meshes are centered on.
    :param bool is_instance: Whether the asset gets placed in the level with the transforms of the pivot. If so then
    the rotation and scale of the pivot must not be baked into the file as well.
    """
    use_object_origin: bool = False
    root_name: str = ''
    object_name_as_root: bool = False
    asset_type: str = ''
    pivot_name: str = ''
    is_instance: bool = False

    @classmethod
    def from_context(cls):
        """
        Creates the options from the addon properties and the asset that is currently being processed.

        :return UnrealFbxOptions: The options.
        """
        properties = bpy.context.scene.send2ue
        window_properties = bpy.context.window_manager.send2ue
        asset_data = window_properties.asset_data.get(window_properties.asset_id) or {}
        instance_assets = getattr(properties.extensions, 'instance_assets', None)
        return cls(
            use_object_origin=properties.use_object_origin,
            root_name=properties.export_custom_root_name,
            object_name_as_root=properties.export_object_name_as_root,
            asset_type=asset_data.get('_asset_type', ''),
            pivot_name=asset_data.get('empty_object_name') or asset_data.get('_mesh_object_name', ''),
            is_instance=bool(instance_assets and instance_assets.place_in_active_level)
        )

    def get_armature_name(self, name):
        """
        Gets the name that the armature object should have in the file. Unreal ignores an armature object named
        'Armature', otherwise it becomes the root bone.

        :param str name: The name of the armature object.
        :return str: The name to use in the file.
        """
        if self.root_name:
            return self.root_name
        if self.object_name_as_root:
            return 'root' if name.lower() == 'armature' else name
        return 'Armature'


def scale_matrix(matrix, location=1.0, scale=1.0):
    """
    Multiplies the location and scale of a matrix.

    :param Matrix matrix: A matrix.
    :param float location: The value to multiply the location by.
    :param float scale: The value to multiply the scale by.
    :return Matrix: A new matrix.
    """
    return Matrix.LocRotScale(
        matrix.to_translation() * location,
        matrix.to_quaternion(),
        Vector([value * scale for value in matrix.to_scale()])
    )


class _ExporterHooks:
    """
    Wraps the functions of the Blender FBX exporter for the duration of a single export.
    """
    def __init__(self, export_module, options):
        """
        :param module export_module: The `io_scene_fbx.export_fbx_bin` module.
        :param UnrealFbxOptions options: The unreal specific options.
        """
        self.module = export_module
        self.options = options
        # the name of the exporter function that is currently running
        self.stage = ''
        self.bind_matrix_count = 0
        self.original = {}

    # ---------------- installing ----------------
    @contextlib.contextmanager
    def installed(self):
        """
        Installs the hooks and always restores the exporter, since the regular FBX export uses the same module.
        https://github.com/EpicGamesExt/BlenderTools/issues/598
        """
        wrapper_class = getattr(self.module, 'ObjectWrapper', None)
        targets = [
            (self.module, 'fbx_animations_do', self._stage_wrapper('animation')),
            (self.module, 'fbx_data_armature_elements', self._stage_wrapper('armature')),
            (self.module, 'fbx_data_object_elements', self._object_elements),
            (self.module, 'fbx_data_bindpose_element', self._stage_wrapper('bindpose')),
            (self.module, 'elem_props_template_set', self._elem_props_template_set),
            (self.module, 'elem_data_single_float64_array', self._elem_data_single_float64_array),
            (wrapper_class, 'fbx_object_tx', self._make_object_tx()),
        ]
        missing = [name for owner, name, _ in targets if not hasattr(owner, name)]
        if missing:
            raise FbxExportError(
                f'The FBX exporter in Blender {bpy.app.version_string} is not supported. It has no '
                f'{", ".join(missing)}.'
            )

        self.original = {name: getattr(owner, name) for owner, name, _ in targets}
        try:
            for owner, name, replacement in targets:
                setattr(owner, name, replacement)
            yield
        finally:
            for owner, name, _ in targets:
                setattr(owner, name, self.original[name])

    @contextlib.contextmanager
    def _in_stage(self, stage):
        previous = self.stage, self.bind_matrix_count
        self.stage, self.bind_matrix_count = stage, 0
        try:
            yield
        finally:
            self.stage, self.bind_matrix_count = previous

    def _stage_wrapper(self, stage):
        names = {
            'animation': 'fbx_animations_do',
            'armature': 'fbx_data_armature_elements',
            'bindpose': 'fbx_data_bindpose_element'
        }

        def wrapper(*args, **kwargs):
            with self._in_stage(stage):
                return self.original[names[stage]](*args, **kwargs)
        return wrapper

    # ---------------- elements ----------------
    def _object_elements(self, root, ob_obj, scene_data):
        if ob_obj.type == 'ARMATURE':
            ob_obj.name = self.options.get_armature_name(ob_obj.name)

        with self._in_stage('object'):
            return self.original['fbx_data_object_elements'](root, ob_obj, scene_data)

    def _elem_props_template_set(self, template, elem, ptype_name, name, value, *args, **kwargs):
        if self.stage == 'armature' and name == b'Size':
            value = value * SCALE_FACTOR
        return self.original['elem_props_template_set'](template, elem, ptype_name, name, value, *args, **kwargs)

    def _elem_data_single_float64_array(self, elem, name, data):
        if self.stage == 'armature' and name == b'Transform':
            data = self._convert_matrix_array(data, location=SCALE_FACTOR, scale=SCALE_FACTOR)

        elif self.stage == 'bindpose' and name == b'Matrix':
            # the first matrix is the mesh, all the ones that follow are the armature and its bones
            if self.bind_matrix_count > 0:
                data = self._convert_matrix_array(data, scale=1 / SCALE_FACTOR)
            self.bind_matrix_count += 1

        return self.original['elem_data_single_float64_array'](elem, name, data)

    @staticmethod
    def _convert_matrix_array(data, **kwargs):
        # FBX stores matrices column by column
        values = tuple(data)
        matrix = Matrix([values[i:i + 4] for i in range(0, 16, 4)]).transposed()
        matrix = scale_matrix(matrix, **kwargs)
        return tuple(value for column in matrix.transposed() for value in column)

    # ---------------- transforms ----------------
    def _make_object_tx(self):
        hooks = self

        def fbx_object_tx(ob_obj, scene_data, rest=False, rot_euler_compat=None):
            result = hooks.original['fbx_object_tx'](
                ob_obj,
                scene_data,
                rest=rest,
                rot_euler_compat=rot_euler_compat
            )
            if hooks.stage == 'object':
                return hooks._get_object_transforms(ob_obj, scene_data, *result)
            # the previous rotation is only passed in when the frames are baked
            if hooks.stage == 'animation' and rot_euler_compat is not None:
                return hooks._get_frame_transforms(ob_obj, *result)
            return result
        return fbx_object_tx

    def _get_frame_transforms(self, ob_obj, location, rotation, scale, *extra):
        """
        Gets the transforms of an object or bone for a single frame of an animation.
        """
        if ob_obj.type == 'ARMATURE' and self.options.use_object_origin:
            location = Vector((0, 0, 0))

        if ob_obj.is_object:
            scale = scale / SCALE_FACTOR
        else:
            location = location * SCALE_FACTOR
        return location, rotation, scale, *extra

    def _get_object_transforms(self, ob_obj, scene_data, location, rotation, scale, *extra):
        """
        Gets the static transforms of an object or bone.
        """
        if ob_obj.type == 'ARMATURE':
            scale = scale / SCALE_FACTOR

        if self.options.use_object_origin:
            if ob_obj.type in {'ARMATURE', 'EMPTY'}:
                location = Vector((0, 0, 0))

            elif ob_obj.type == 'MESH':
                if self.options.asset_type == UnrealTypes.STATIC_MESH:
                    location, rotation, scale = self._center_on_pivot(
                        ob_obj, scene_data, location, rotation, scale
                    )
                elif self.options.asset_type:
                    location = Vector((0, 0, 0))

        return location, rotation, scale, *extra

    def _center_on_pivot(self, ob_obj, scene_data, location, rotation, scale):
        """
        Centers a static mesh, its lods and its collisions on the pivot object.
        """
        pivot = bpy.data.objects.get(self.options.pivot_name)
        # objects with an exported parent are relative to that parent, and move along with it
        if not pivot or ob_obj.has_valid_parent(scene_data.objects):
            return location, rotation, scale

        global_matrix = scene_data.settings.global_matrix
        if self.options.is_instance:
            matrix = global_matrix
            if ob_obj.bdata != pivot:
                matrix = matrix @ pivot.matrix_world.inverted_safe() @ ob_obj.matrix_global
            if ob_obj.use_bake_space_transform(scene_data):
                matrix = matrix @ scene_data.settings.global_matrix_inv
            location, rotation, scale = matrix.decompose()
            return location, rotation.to_euler('XYZ'), scale

        return location - (global_matrix @ pivot.matrix_world.to_translation()), rotation, scale


def _get_exporter_module():
    """
    Gets the module of the Blender FBX exporter.

    :return module: The `io_scene_fbx.export_fbx_bin` module.
    """
    try:
        return importlib.import_module('io_scene_fbx.export_fbx_bin')
    except ModuleNotFoundError as error:
        raise FbxExportError(
            'The "FBX format" add-on that ships with Blender could not be found. It is needed to export FBX files.'
        ) from error


class _ExportReporter:
    """
    Stands in for the export operator, which is what the exporter reports its messages to.
    """
    def __init__(self):
        self.errors = []

    def report(self, levels, message):
        if 'ERROR' in levels:
            self.errors.append(message)
        else:
            print(f'FBX export {", ".join(sorted(levels)).lower()}: {message}')


def export(filepath, options=None, **keywords):
    """
    Exports a FBX file that can be imported into Unreal without any changes to its scale or origin.

    :param str filepath: The full path to the file.
    :param UnrealFbxOptions options: The unreal specific options. Read from the current context if not given.
    :param keywords: The same settings as the `export_scene.fbx` operator.
    """
    from bpy_extras.io_utils import axis_conversion

    export_module = _get_exporter_module()
    hooks = _ExporterHooks(export_module, options or UnrealFbxOptions.from_context())
    reporter = _ExportReporter()

    keywords['global_matrix'] = axis_conversion(
        to_forward=keywords.get('axis_forward', 'Y'),
        to_up=keywords.get('axis_up', 'Z')
    ).to_4x4()

    with hooks.installed():
        result = export_module.save(reporter, bpy.context, filepath=filepath, **keywords)

    if reporter.errors or result != {'FINISHED'}:
        raise FbxExportError(
            f'Failed to export "{filepath}". {" ".join(reporter.errors)}'.strip()
        )
