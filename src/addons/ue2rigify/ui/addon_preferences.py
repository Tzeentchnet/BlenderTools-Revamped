# Copyright Epic Games, Inc. All Rights Reserved.

import bpy

from .. import __package__ as base_package
from ..constants import ToolInfo
from ..core import features, templates


class Ue2RigifyAddonPreferences(bpy.types.AddonPreferences):
    """
    This class creates the addon preferences interface.
    """
    bl_idname = base_package

    custom_rig_template_path: bpy.props.StringProperty(
        name='Custom Templates Folder',
        description=(
            'The folder for the rig templates that you make or edit. If this is empty, they are kept in the folder that '
            'Blender has for the files of this add-on'
        ),
        subtype='DIR_PATH',
        default='',
        update=lambda self, context: templates.migrate_templates()
    )
    use_newer_blender_features: bpy.props.BoolProperty(
        name='Use Features of Newer Blender Versions',
        description=(
            'Uses parts of Blender that were added after the oldest version that this add-on works with. Turn this off '
            'if there are problems after an update of Blender'
        ),
        default=True
    )

    def draw(self, context):
        """
        Draws the preferences.

        :param Context context: The context of this interface.
        """
        layout = self.layout
        layout.use_property_split = True
        layout.use_property_decorate = False

        features.draw_link(layout.row(), 'Documentation', ToolInfo.DOCUMENTATION.value)
        layout.prop(self, 'custom_rig_template_path')
        row = layout.row()
        row.operator('ue2rigify.import_rig_template', icon='IMPORT')
        row.operator('ue2rigify.export_rig_template', icon='EXPORT')
        features.draw_features(layout, self)


def register():
    """
    Registers the addon preferences when the addon is enabled.
    """
    bpy.utils.register_class(Ue2RigifyAddonPreferences)


def unregister():
    """
    Unregisters the addon preferences when the addon is disabled.
    """
    if Ue2RigifyAddonPreferences.is_registered:
        bpy.utils.unregister_class(Ue2RigifyAddonPreferences)
