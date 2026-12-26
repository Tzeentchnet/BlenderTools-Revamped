# Copyright Epic Games, Inc. All Rights Reserved.

import bpy
import os
import shutil
from send2ue.core import utilities, formatting
from send2ue.constants import BlenderTypes, UnrealTypes
from send2ue.core.extension import ExtensionBase


def get_mesh_affix(mesh_object, affixes):
    """
    Gets the affix for a mesh, which depends on the type of asset that it becomes in unreal.

    :param object mesh_object: A mesh object.
    :param object affixes: The properties of this extension.
    :return str: The affix.
    """
    if utilities.get_mesh_unreal_type(mesh_object) == UnrealTypes.SKELETAL_MESH:
        return affixes.skeletal_mesh_name_affix
    return affixes.static_mesh_name_affix


def get_all_actions(rig_object, properties):
    """
    Gets the actions of the rig that are exported.

    :param object rig_object: A object of type armature.
    :param object properties: The property group that contains variables that maintain the addon's correct state.
    :return list: A list of actions, without duplicates.
    """
    actions = utilities.get_actions(rig_object, properties.export_all_actions)
    if rig_object.animation_data and rig_object.animation_data.action:
        actions.append(rig_object.animation_data.action)
    return list(dict.fromkeys(actions))


def rename_mesh(mesh_object, rename_function, affix, properties):
    """
    Renames a mesh together with its collisions, because unreal finds these by the name of the mesh.

    :param object mesh_object: A mesh object.
    :param callable rename_function: Either the function that appends, or the one that discards the affix.
    :param str affix: The affix.
    :param object properties: The property group that contains variables that maintain the addon's correct state.
    """
    old_asset_name = utilities.get_asset_name(mesh_object.name, properties)
    collisions = utilities.get_asset_collisions(old_asset_name, properties)

    old_name = mesh_object.name
    rename_function(mesh_object, affix)
    if old_name == mesh_object.name:
        return

    new_asset_name = utilities.get_asset_name(mesh_object.name, properties)
    for collision in collisions:
        # the name consists of the type of collision, the name of the mesh and optionally a number
        prefix, _, name = collision.name.partition('_')
        for old, new in [(old_name, mesh_object.name), (old_asset_name, new_asset_name)]:
            if name.startswith(old):
                collision.name = f'{prefix}_{new}{name[len(old):]}'
                break


def add_affixes():
    """
    Adds the defined affixes to the objects selected for export.
    """
    properties = bpy.context.scene.send2ue
    affixes = properties.extensions.affixes

    for mesh_object in utilities.get_from_collection(BlenderTypes.MESH):
        rename_mesh(mesh_object, append_affix, get_mesh_affix(mesh_object, affixes), properties)

        for slot in mesh_object.material_slots:
            if slot.material:
                append_affix(slot.material, affixes.material_name_affix)

        rename_textures(get_texture_images(mesh_object), affixes.texture_name_affix)

    for rig_object in utilities.get_from_collection(BlenderTypes.SKELETON):
        for action in get_all_actions(rig_object, properties):
            append_affix(action, affixes.animation_sequence_name_affix)


def remove_affixes():
    """
    Removes the defined affixes from the objects selected for export.
    """
    properties = bpy.context.scene.send2ue
    affixes = properties.extensions.affixes

    for mesh_object in utilities.get_from_collection(BlenderTypes.MESH):
        # the type of the mesh can have changed since the affix was added
        for affix in [affixes.static_mesh_name_affix, affixes.skeletal_mesh_name_affix]:
            rename_mesh(mesh_object, discard_affix, affix, properties)

        for slot in mesh_object.material_slots:
            if slot.material:
                discard_affix(slot.material, affixes.material_name_affix)

        for image in get_texture_images(mesh_object):
            discard_affix(image, affixes.texture_name_affix, is_image=True)

    for rig_object in utilities.get_from_collection(BlenderTypes.SKELETON):
        for action in get_all_actions(rig_object, properties):
            discard_affix(action, affixes.animation_sequence_name_affix)


def split_name(name, is_image):
    """
    Splits the file extension from the name of an image. Other names can have a dot as well, i.e. `Cube.001`.

    :param str name: The name of a data block.
    :param bool is_image: Indicates whether the name is that of an image.
    :return tuple(str, str): The name and the extension.
    """
    return os.path.splitext(name) if is_image else (name, '')


def append_affix(scene_object, affix, is_image=False):
    """
    Appends the affix to the object. Nothing changes if it is already there.

    :param object scene_object: A object.
    :param str affix: The affix to either prepend or append, depending on whether it's a prefix or suffix.
    :param bool is_image: Indicates whether the object is an image.
    :return str: The new object name.
    """
    name, ext = split_name(scene_object.name, is_image)

    # Prefix
    if affix.endswith("_"):
        if not name.startswith(affix):
            scene_object.name = affix + name + ext
    # Suffix
    elif not name.endswith(affix):
        scene_object.name = name + affix + ext

    return scene_object.name


def discard_affix(scene_object, affix, is_image=False):
    """
    Discards the affix on the object.

    :param object scene_object: A object.
    :param str affix: The affix to either prepend or append, depending on whether it's a prefix or suffix.
    :param bool is_image: Indicates whether the object is an image.
    :return str: The new object name.
    """
    name, ext = split_name(scene_object.name, is_image)

    # Prefix
    if affix.endswith("_"):
        new_name = name.removeprefix(affix)
    # Suffix
    else:
        new_name = name.removesuffix(affix)

    # there has to be a name left
    if new_name and new_name != name:
        scene_object.name = new_name + ext

    return scene_object.name


def get_texture_images(mesh_object):
    """
    Iterates over all materials of the mesh object and returns the names of its textures.

    :param object mesh_object: A mesh object selected for export.
    :return list: A list of textures used in the materials.
    """
    images = []

    for material_slot in mesh_object.material_slots:
        if material_slot.material and material_slot.material.node_tree:
            for node in material_slot.material.node_tree.nodes:
                if node.type == 'TEX_IMAGE' and node.image and node.image not in images:
                    images.append(node.image)

    return images


def rename_textures(images, affix):
    """
    Prepares the textures by renaming them for the export.

    :param list images: A list of texture images that are exported.
    :param str affix: The affix.
    """
    errors = []

    for image in images:
        new_name = append_affix(image, affix, is_image=True)
        try:
            use_renamed_file(image, new_name)
        except OSError as error:
            errors.append(str(error))

    if errors:
        utilities.report_error(
            "Failed to rename the following texture images:",
            ', '.join(errors)
        )


def use_renamed_file(image, new_name):
    """
    Lets the image use a copy of its file that has the new name, because unreal names the texture after the file.

    :param object image: A texture image that is exported.
    :param str new_name: New name for the texture including the affix.
    """
    file_path = image.filepath_from_user()
    if image.source != 'FILE' or not os.path.exists(file_path):
        return

    extension = os.path.splitext(file_path)[1]
    if not new_name.lower().endswith(extension.lower()):
        new_name = new_name + extension

    if os.path.basename(file_path) == new_name:
        return

    new_path = os.path.join(utilities.get_session_folder('affix_textures'), new_name)
    os.makedirs(os.path.dirname(new_path), exist_ok=True)
    shutil.copy(file_path, new_path)

    AffixesExtension.original_image_paths.setdefault(image.name, image.filepath)
    image.filepath = new_path


def restore_texture_paths():
    """
    Lets the images use their own files again.
    """
    for image_name, file_path in AffixesExtension.original_image_paths.items():
        image = bpy.data.images.get(image_name)
        if image:
            image.filepath = file_path
    AffixesExtension.original_image_paths.clear()


def check_asset_affixes(self, context=None):
    """
    Checks the affix names on a property update.

    :param object self: This is a reference to the property group class this functions in appended to.
    :param object context: The context.
    """
    AffixesExtension.validate_asset_affixes(bpy.context.scene.send2ue.extensions.affixes)


class AddAssetAffixes(bpy.types.Operator):
    """Adds the defined asset name affixes to Meshes, Textures, Materials etc."""
    bl_label = "Add Asset Affixes"

    def execute(self, context):
        add_affixes()
        return {'FINISHED'}


class RemoveAssetAffixes(bpy.types.Operator):
    """Removes the defined asset name affixes to Meshes, Textures, Materials etc."""
    bl_label = "Remove Asset Affixes"

    def execute(self, context):
        remove_affixes()
        return {'FINISHED'}


class AffixesExtension(ExtensionBase):
    name = 'affixes'
    utility_operators = [
        AddAssetAffixes,
        RemoveAssetAffixes
    ]
    # the file paths of the images that use a renamed copy during the export
    original_image_paths = {}

    # ---------------------------- name affix settings --------------------------------
    auto_add_asset_name_affixes: bpy.props.BoolProperty(
        name="Automatically add affixes on export",
        description=(
            "Whether or not to add the affixes (prefix, suffix) to the asset names before the export. "
            "Prefixes end with an underscore (e.g. Prefix_) and suffixes start with an underscore (e.g. _Suffix)"
        ),
        default=False,
    )
    auto_remove_asset_name_affixes: bpy.props.BoolProperty(
        name="Remove affixes after export",
        description=(
            "Whether or not to remove the affixes (prefix, suffix) from the asset names after the export, "
            + "basically restoring the original names."
        ),
        default=False,
    )
    static_mesh_name_affix: bpy.props.StringProperty(
        name="Static Mesh Affix",
        default="SM_",
        update=check_asset_affixes,
        description="The prefix or suffix to use for exported static mesh assets. Prefixes end with an "
                    "underscore (e.g. Prefix_) and suffixes start with an underscore (e.g. _Suffix)"
    )
    material_name_affix: bpy.props.StringProperty(
        name="Material Affix",
        default="M_",
        update=check_asset_affixes,
        description="The prefix or suffix to use for exported material assets. Prefixes end with an "
                    "underscore (e.g. Prefix_) and suffixes start with an underscore (e.g. _Suffix)"
    )
    texture_name_affix: bpy.props.StringProperty(
        name="Texture Affix",
        default="T_",
        update=check_asset_affixes,
        description="The prefix or suffix to use for exported texture assets. Prefixes end with an "
                    "underscore (e.g. Prefix_) and suffixes start with an underscore (e.g. _Suffix)"
    )
    skeletal_mesh_name_affix: bpy.props.StringProperty(
        name="Skeletal Mesh Affix",
        default="SK_",
        update=check_asset_affixes,
        description="The prefix or suffix to use for exported skeletal mesh assets. Prefixes end with an "
                    "underscore (e.g. Prefix_) and suffixes start with an underscore (e.g. _Suffix)"
    )
    animation_sequence_name_affix: bpy.props.StringProperty(
        name="Animation Sequence Affix",
        default="Anim_",
        update=check_asset_affixes,
        description="The prefix or suffix to use for exported animation sequence assets. Prefixes end with an "
                    "underscore (e.g. Prefix_) and suffixes start with an underscore (e.g. _Suffix)"
    )

    def draw_export(self, dialog, layout, properties):
        """
        Draws all the Affix settings in the export extensions panel.

        :param Send2UnrealDialog dialog: The dialog class.
        :param bpy.types.UILayout layout: The extension layout area.
        :param Send2UeSceneProperties properties: The scene property group that contains all the addon properties.
        """
        box = layout.box()
        box.label(text='Affixes:')
        dialog.draw_property(self, box, 'auto_add_asset_name_affixes')
        dialog.draw_property(self, box, 'auto_remove_asset_name_affixes')
        dialog.draw_property(self, box, 'static_mesh_name_affix')
        dialog.draw_property(self, box, 'skeletal_mesh_name_affix')
        dialog.draw_property(self, box, 'animation_sequence_name_affix')
        dialog.draw_property(self, box, 'material_name_affix')
        dialog.draw_property(self, box, 'texture_name_affix')

    def pre_operation(self, properties):
        """
        Defines the pre operation logic that will be run before the operation.
        """
        AffixesExtension.original_image_paths.clear()
        if self.auto_add_asset_name_affixes:
            add_affixes()

    def post_operation(self, properties):
        """
        Defines the post operation logic that will be run after the operation.
        """
        # the paths are stored by the current name of the image
        restore_texture_paths()

        if self.auto_remove_asset_name_affixes:
            remove_affixes()

    def pre_validations(self, properties):
        """
        Defines the pre validation logic that will be an injected operation.
        """
        error_message = self.validate_asset_affixes()
        if error_message:
            utilities.report_error(error_message)
            return False
        return True

    def validate_asset_affixes(self):
        """
        Checks the affix names.
        """
        for property_name in [
            'static_mesh_name_affix',
            'skeletal_mesh_name_affix',
            'animation_sequence_name_affix',
            'material_name_affix',
            'texture_name_affix'
        ]:
            error_message = ''
            affix_value = getattr(self, property_name)

            if not affix_value:
                error_message = f'The affix "{property_name}" must not be empty.'
            elif not affix_value.startswith("_") and not affix_value.endswith("_"):
                error_message = (
                    f'The affix "{property_name}" value "{affix_value}" does not start or end with an underscore.'
                )
            elif affix_value.startswith("_") and affix_value.endswith("_"):
                error_message = (
                    f'The affix "{property_name}" value "{affix_value}" can not both start and end with an underscore.'
                )

            formatting.set_property_error_message(property_name, error_message)
            if error_message:
                return error_message
        return ''
