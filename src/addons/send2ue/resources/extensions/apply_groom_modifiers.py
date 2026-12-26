# Copyright Epic Games, Inc. All Rights Reserved.

import bpy
from send2ue.constants import BlenderTypes
from send2ue.core import utilities
from send2ue.core.extension import ExtensionBase

ORIGINAL_SUFFIX = '.send2ue_original'
# the modifier that Blender adds to keep hair attached to its surface
IGNORED_MODIFIERS = ['Surface Deform']


def get_modifiers_to_apply(hair_object):
    """
    Gets the names of the modifiers that have to be applied.

    :param object hair_object: A curves object.
    :return list[str]: A list of modifier names.
    """
    return [
        modifier.name for modifier in hair_object.modifiers
        if modifier.show_viewport and modifier.name not in IGNORED_MODIFIERS
    ]


def apply_groom_modifiers():
    """
    Replaces each of the curves objects by a copy that has its modifiers applied.

    :return list[tuple]: The original objects, with their names and the collections that they are in.
    """
    replaced_objects = []
    for hair_object in utilities.get_from_collection(BlenderTypes.CURVES):
        modifier_names = get_modifiers_to_apply(hair_object)
        if not modifier_names:
            continue

        name = hair_object.name
        collections = list(hair_object.users_collection)
        replaced_objects.append((hair_object, name, collections))

        # the copy takes the place of the original, since assets are named after their object
        hair_copy = hair_object.copy()
        hair_copy.data = hair_object.data.copy()
        hair_object.name = f'{name}{ORIGINAL_SUFFIX}'
        hair_copy.name = name
        for collection in collections:
            collection.objects.link(hair_copy)
            collection.objects.unlink(hair_object)
        bpy.context.view_layer.update()

        with bpy.context.temp_override(object=hair_copy, active_object=hair_copy, selected_objects=[hair_copy]):
            for modifier_name in modifier_names:
                try:
                    bpy.ops.object.modifier_apply(modifier=modifier_name)
                except RuntimeError as error:
                    # this also happens when a modifier isn't set up yet, and then it has no effect anyway
                    print(f'The modifier "{modifier_name}" of "{name}" was not applied. {error}')

    return replaced_objects


def restore_groom_modifiers(replaced_objects):
    """
    Puts the original curves objects back.

    :param list[tuple] replaced_objects: The original objects, with their names and the collections that they are in.
    """
    for hair_object, name, collections in replaced_objects:
        hair_copy = bpy.data.objects.get(name)
        if hair_copy:
            hair_copy_data = hair_copy.data
            bpy.data.objects.remove(hair_copy, do_unlink=True)
            if hair_copy_data and not hair_copy_data.users:
                bpy.data.hair_curves.remove(hair_copy_data)

        hair_object.name = name
        for collection in collections:
            if hair_object.name not in collection.objects:
                collection.objects.link(hair_object)
    bpy.context.view_layer.update()


class ApplyGroomModifiersExtension(ExtensionBase):
    name = 'applygroommodifiers'
    replaced_objects = []

    apply_groom_mods: bpy.props.BoolProperty(
        name="Apply Groom Modifiers",
        default=False,
        description=(
            "Automatically applies the modifiers of hair curves for the export. The modifiers are restored after the "
            "export finishes"
        )
    )

    def draw_export(self, dialog, layout, properties):
        """
        Draws an interface for the extension under the export tab.

        :param Send2UnrealDialog dialog: The dialog class.
        :param bpy.types.UILayout layout: The extension layout area.
        :param Send2UeSceneProperties properties: The scene property group that contains all the addon properties.
        """
        box = layout.box()
        box.label(text='Groom Modifiers:')
        dialog.draw_property(self, box, 'apply_groom_mods')

    def pre_operation(self, properties):
        """
        Applies the modifiers before anything is exported.

        :param Send2UeSceneProperties properties: The scene property group that contains all the addon properties.
        """
        ApplyGroomModifiersExtension.replaced_objects.clear()
        if self.apply_groom_mods and properties.import_grooms:
            ApplyGroomModifiersExtension.replaced_objects.extend(apply_groom_modifiers())

    def post_operation(self, properties):
        """
        Restores the original objects after everything is exported.

        :param Send2UeSceneProperties properties: The scene property group that contains all the addon properties.
        """
        restore_groom_modifiers(ApplyGroomModifiersExtension.replaced_objects)
        ApplyGroomModifiersExtension.replaced_objects.clear()
