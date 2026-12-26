# Copyright Epic Games, Inc. All Rights Reserved.

import bpy
from bpy_extras.io_utils import ExportHelper, ImportHelper

from .constants import Modes, Nodes, Rigify, Template
from .core import constraints, features, modes, nodes, templates, utilities


class ModeOperator:
    """
    Base class for the operators that go to a mode.
    """
    bl_options = {'UNDO'}

    def set_mode(self, context, mode):
        """
        Switches to a mode. Any errors are shown by the update function of the property.

        :param Context context: The context.
        :param str mode: The name of the mode.
        :return set: The result of the operator.
        """
        properties = context.scene.ue2rigify
        try:
            properties.selected_mode = mode
        except TypeError:
            self.report({'ERROR'}, f'The mode "{mode}" can not be used with this template')
            return {'CANCELLED'}
        return {'FINISHED'} if properties.previous_mode == mode else {'CANCELLED'}


class SetDefault(bpy.types.Operator):
    """Go back to source mode and the default template"""
    bl_idname = 'ue2rigify.set_default'
    bl_label = 'Default'
    bl_options = {'UNDO'}

    def execute(self, context):
        # this also goes to source mode
        context.scene.ue2rigify.selected_rig_template = Template.DEFAULT_MALE_TEMPLATE
        return {'FINISHED'}


class SwitchModes(ModeOperator, bpy.types.Operator):
    """Switch to the given mode"""
    bl_idname = 'ue2rigify.switch_modes'
    bl_label = 'Switch Modes'

    mode: bpy.props.StringProperty(default=Modes.SOURCE.name)

    def execute(self, context):
        return self.set_mode(context, self.mode)


class ConvertToRigifyRig(ModeOperator, bpy.types.Operator):
    """Generate the control rig, and copy the animation of the source rig to it"""
    bl_idname = 'ue2rigify.convert_to_control_rig'
    bl_label = 'Convert'

    def execute(self, context):
        return self.set_mode(context, Modes.CONTROL.name)


class RevertToSourceRig(ModeOperator, bpy.types.Operator):
    """Remove the control rig without changing the animation of the source rig"""
    bl_idname = 'ue2rigify.revert_to_source_rig'
    bl_label = 'Revert'

    def execute(self, context):
        return self.set_mode(context, Modes.SOURCE.name)


class BakeActionsToSourceRig(bpy.types.Operator):
    """Copy the animation of the control rig to the source rig, and remove the control rig"""
    bl_idname = 'ue2rigify.bake_from_rig_to_rig'
    bl_label = 'Bake'
    bl_options = {'UNDO'}

    @classmethod
    def poll(cls, context):
        properties = context.scene.ue2rigify
        if properties.previous_mode != Modes.CONTROL.name or not properties.source_rig:
            cls.poll_message_set('This only works in control mode')
            return False
        return bool(utilities.get_control_rig())

    def invoke(self, context, event):
        return context.window_manager.invoke_confirm(
            self,
            event,
            title='Bake to the source rig?',
            message='This removes the animations of the control rig',
            confirm_text='Bake'
        )

    def execute(self, context):
        modes.bake_to_source_rig(context.scene.ue2rigify)
        return {'FINISHED'}


class SaveMetarig(ModeOperator, bpy.types.Operator):
    """Save the metarig to the template"""
    bl_idname = 'ue2rigify.save_metarig'
    bl_label = 'Save Metarig'

    @classmethod
    def poll(cls, context):
        return context.scene.ue2rigify.previous_mode == Modes.METARIG.name

    def execute(self, context):
        properties = context.scene.ue2rigify
        if properties.previous_template == Template.CREATE_NEW:
            error = templates.get_name_error(properties.new_template_name)
            if error:
                self.report({'ERROR'}, error)
                return {'CANCELLED'}
        return self.set_mode(context, Modes.SOURCE.name)


class SaveRigNodes(ModeOperator, bpy.types.Operator):
    """Save the nodes to the template"""
    bl_idname = 'ue2rigify.save_rig_nodes'
    bl_label = 'Save Nodes'

    @classmethod
    def poll(cls, context):
        return utilities.is_editing_nodes()

    def execute(self, context):
        return self.set_mode(context, Modes.SOURCE.name)


class SyncRigActions(bpy.types.Operator):
    """Give the source rig the same tracks and strips as the control rig"""
    bl_idname = 'ue2rigify.sync_rig_actions'
    bl_label = 'Sync Rig Actions'
    bl_options = {'UNDO'}

    def execute(self, context):
        source_rig = context.scene.ue2rigify.source_rig
        control_rig = utilities.get_control_rig()
        if not source_rig:
            self.report({'ERROR'}, 'No source rig was found!')
            return {'CANCELLED'}
        if not control_rig:
            self.report({'ERROR'}, f'No control rig named "{Rigify.CONTROL_RIG_NAME}" was found!')
            return {'CANCELLED'}

        # the active action also needs a strip to be exported, unless the user turned this off in Send to Unreal
        send2ue_properties = getattr(context.scene, 'send2ue', None)
        if getattr(send2ue_properties, 'auto_stash_active_action', True):
            utilities.stash_active_action(control_rig)
        utilities.sync_strips(control_rig, source_rig)
        return {'FINISHED'}


# ---------------- templates ----------------
class RemoveRigTemplate(bpy.types.Operator):
    """Remove this rig template. A template that came with the add-on goes back to its original state"""
    bl_idname = 'ue2rigify.remove_rig_template'
    bl_label = 'Remove Template'

    template: bpy.props.StringProperty(default='', options={'SKIP_SAVE'})

    def invoke(self, context, event):
        name = self.template or context.scene.ue2rigify.selected_rig_template
        action = 'Reset' if templates.is_bundled(name) else 'Remove'
        return context.window_manager.invoke_confirm(
            self,
            event,
            title=f'{action} the template "{templates.get_title(name)}"?',
            message='The files of the template are deleted. This can not be undone',
            confirm_text=action,
            icon='WARNING'
        )

    def execute(self, context):
        properties = context.scene.ue2rigify
        name = self.template or properties.selected_rig_template
        if not templates.is_edited(name):
            self.report({'ERROR'}, f'There is no template named "{name}" that can be removed')
            return {'CANCELLED'}

        # leave the template first, because that saves it
        if properties.selected_rig_template == name:
            properties.selected_rig_template = Template.DEFAULT_MALE_TEMPLATE
        try:
            templates.remove_template(name)
        except (OSError, templates.TemplateError) as error:
            self.report({'ERROR'}, str(error))
            return {'CANCELLED'}
        return {'FINISHED'}


class ExportRigTemplate(bpy.types.Operator, ExportHelper):
    """Save a rig template to a zip file"""
    bl_idname = 'ue2rigify.export_rig_template'
    bl_label = 'Export Template'

    filename_ext = '.zip'
    filter_glob: bpy.props.StringProperty(default='*.zip', options={'HIDDEN'})
    template: bpy.props.EnumProperty(name='Template', items=templates.get_rig_template_items)

    def invoke(self, context, event):
        self.filepath = f'{self.template}.zip'
        return super().invoke(context, event)

    def execute(self, context):
        try:
            templates.export_template(self.template, self.filepath)
        except OSError as error:
            self.report({'ERROR'}, str(error))
            return {'CANCELLED'}
        self.report({'INFO'}, f'Exported "{templates.get_title(self.template)}"')
        return {'FINISHED'}


class ImportRigTemplate(bpy.types.Operator, ImportHelper):
    """Add a rig template from a zip file. A template contains a script, so only import files that you trust"""
    bl_idname = 'ue2rigify.import_rig_template'
    bl_label = 'Import Template'
    bl_options = {'UNDO'}

    filename_ext = '.zip'
    filter_glob: bpy.props.StringProperty(default='*.zip', options={'HIDDEN'})

    def execute(self, context):
        try:
            name = templates.import_template(self.filepath)
        except (OSError, templates.TemplateError) as error:
            self.report({'ERROR'}, str(error))
            return {'CANCELLED'}
        # don't interrupt the user when they are working on something
        properties = context.scene.ue2rigify
        if properties.previous_mode == Modes.SOURCE.name:
            properties.selected_rig_template = name
        self.report({'INFO'}, f'Imported "{templates.get_title(name)}"')
        return {'FINISHED'}


# ---------------- nodes ----------------
class NodeModeOperator:
    """
    Base class for the operators that need both rigs and the node tree.
    """
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        if not utilities.is_editing_nodes():
            cls.poll_message_set('This only works while the bone links are edited')
            return False
        return bool(context.scene.ue2rigify.source_rig and utilities.get_control_rig())


class NodeEditorOperator(NodeModeOperator):
    """
    Base class for the operators in the node editor.
    """
    @classmethod
    def poll(cls, context):
        space = context.space_data
        return (
            super().poll(context)
            and space and space.type == 'NODE_EDITOR'
            and space.node_tree and space.node_tree.bl_idname == Nodes.TREE_TYPE
        )


class CreateNodesFromSelectedBones(NodeModeOperator, bpy.types.Operator):
    """Create nodes that have the selected bones as sockets"""
    bl_idname = 'ue2rigify.create_nodes_from_selected_bones'
    bl_label = 'Nodes From Selected Bones'

    def execute(self, context):
        if not nodes.create_nodes_from_selected_bones():
            self.report({'ERROR'}, 'Select at least one bone')
            return {'CANCELLED'}
        return {'FINISHED'}


class CreateLinkFromSelectedBones(NodeModeOperator, bpy.types.Operator):
    """Link the selected bone of the source rig to the selected bone of the control rig"""
    bl_idname = 'ue2rigify.create_link_from_selected_bones'
    bl_label = 'Link Selected Bones'

    def execute(self, context):
        if not nodes.create_link_from_selected_bones():
            self.report({'ERROR'}, 'Select one bone of the source rig and one bone of the control rig')
            return {'CANCELLED'}
        return {'FINISHED'}


class LinkPieMenu(NodeModeOperator, bpy.types.Operator):
    """Open the menu with the ways to link bones"""
    bl_idname = 'ue2rigify.link_pie_menu'
    bl_label = 'Link Bones'
    # the menu has the operators that change something
    bl_options = {'INTERNAL'}

    def execute(self, context):
        return bpy.ops.wm.call_menu_pie(name='UE2RIGIFY_MT_link_bones')


class CombineSelectedNodes(NodeEditorOperator, bpy.types.Operator):
    """Combine the selected nodes into a new node that has the name of the active node"""
    bl_idname = 'ue2rigify.combine_selected_nodes'
    bl_label = 'Combine Selected Nodes'

    def execute(self, context):
        if not nodes.combine_nodes(context.selected_nodes, context.active_node):
            self.report({'ERROR'}, 'Select at least two nodes that either have only inputs or only outputs')
            return {'CANCELLED'}
        return {'FINISHED'}


class AlignActiveNodeSockets(NodeEditorOperator, bpy.types.Operator):
    """Align the sockets of the active node with the sockets of the nodes that it is linked to"""
    bl_idname = 'ue2rigify.align_active_node_sockets'
    bl_label = 'Align Active Node Sockets'

    @classmethod
    def poll(cls, context):
        return super().poll(context) and context.active_node

    def execute(self, context):
        nodes.align_active_node_sockets(context.active_node)
        return {'FINISHED'}


# Blender doesn't keep the strings of dynamic enum items
_bone_items = []


def get_bone_items(self, context):
    """
    Gets the enum items for the bones of a rig.
    """
    global _bone_items
    properties = bpy.context.scene.ue2rigify
    rig = properties.source_rig if self.rig == 'SOURCE' else utilities.get_control_rig()
    names = []
    if rig and utilities.is_editing_nodes():
        names = nodes.get_linkable_bones(rig, properties.previous_mode)
        if self.rig == 'SOURCE':
            names.insert(0, Nodes.OBJECT_SOCKET)
    _bone_items = [(name, name, '') for name in names]
    return _bone_items


class AddBoneNode(NodeEditorOperator, bpy.types.Operator):
    """Search for a bone, and add a node for it"""
    bl_idname = 'ue2rigify.add_bone_node'
    bl_label = 'Add Bone Node'
    bl_property = 'bone'

    rig: bpy.props.EnumProperty(items=[
        ('SOURCE', 'Source Rig', 'Add a node for a bone of the source rig'),
        ('CONTROL', 'Control Rig', 'Add a node for a bone of the control rig')
    ], options={'SKIP_SAVE'})
    bone: bpy.props.EnumProperty(name='Bone', items=get_bone_items, options={'SKIP_SAVE'})

    def invoke(self, context, event):
        # the menu closes before a bone is picked, so remember the position now
        context.space_data.cursor_location_from_region(event.mouse_region_x, event.mouse_region_y)
        context.window_manager.invoke_search_popup(self)
        return {'RUNNING_MODAL'}

    def execute(self, context):
        rig = context.scene.ue2rigify.source_rig if self.rig == 'SOURCE' else utilities.get_control_rig()
        for node in context.selected_nodes:
            node.select = False
        node = nodes.create_bone_node(rig, [self.bone], context.space_data.cursor_location)
        node.select = True
        context.space_data.node_tree.nodes.active = node
        return {'FINISHED'}


# ---------------- constraints ----------------
class ConstraintOperator:
    """
    Base class for the operators that change the constraints. Scripts can give the names of other rigs.
    """
    bl_options = {'UNDO'}

    control_rig_name: bpy.props.StringProperty(default='', options={'SKIP_SAVE'})
    source_rig_name: bpy.props.StringProperty(default='', options={'SKIP_SAVE'})

    def get_rigs(self, context):
        """
        Gets the rigs, and reports an error if one of them doesn't exist.

        :param Context context: The context.
        :return tuple: The source rig and the control rig, or None.
        """
        source_rig = context.scene.ue2rigify.source_rig
        if self.source_rig_name:
            source_rig = bpy.data.objects.get(self.source_rig_name)
        control_rig = bpy.data.objects.get(self.control_rig_name or Rigify.CONTROL_RIG_NAME)
        if not source_rig or not control_rig:
            self.report({'ERROR'}, f'No {"control" if source_rig else "source"} rig was found!')
            return None
        return source_rig, control_rig


class ConstrainSourceToDeform(ConstraintOperator, bpy.types.Operator):
    """Constrain the source bones to the deform bones"""
    bl_idname = 'ue2rigify.constrain_source_to_deform'
    bl_label = 'Constrain Source to Deform'

    def execute(self, context):
        rigs = self.get_rigs(context)
        if not rigs:
            return {'CANCELLED'}
        template = context.scene.ue2rigify.selected_rig_template
        links = templates.get_links(template, Modes.SOURCE_TO_DEFORM.name)
        constraints.constrain_for_mode(*rigs, Modes.SOURCE_TO_DEFORM.name, links)
        return {'FINISHED'}


class RemoveConstraints(ConstraintOperator, bpy.types.Operator):
    """Remove the constraints that this add-on made from the source rig and the control rig"""
    bl_idname = 'ue2rigify.remove_constraints'
    bl_label = 'Remove Constraints'

    def execute(self, context):
        rigs = self.get_rigs(context)
        if not rigs:
            return {'CANCELLED'}
        constraints.remove_constraints(*rigs)
        return {'FINISHED'}


# ---------------- errors ----------------
class ReportError(bpy.types.Operator):
    """Show an error"""
    bl_idname = 'ue2rigify.report_error'
    bl_label = 'Error'
    bl_options = {'INTERNAL'}

    title: bpy.props.StringProperty()
    message: bpy.props.StringProperty()
    bone_name: bpy.props.StringProperty()

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(
            self,
            width=500,
            title=self.title,
            confirm_text='Show Bone' if self.bone_name else 'OK'
        )

    def draw(self, context):
        features.draw_text(self.layout, self.message, icon=features.get_icon('ERROR'), width=85)

    def execute(self, context):
        if self.bone_name:
            self.show_bone(context)
        return {'FINISHED'}

    def show_bone(self, context):
        """
        Shows the settings of the bone that caused the error.
        """
        context.scene.ue2rigify.selected_mode = Modes.METARIG.name
        metarig = bpy.data.objects.get(Rigify.META_RIG_NAME)
        if not metarig or self.bone_name not in metarig.pose.bones:
            return

        utilities.set_active_object(metarig)
        bpy.ops.object.mode_set(mode='POSE')
        for bone in metarig.pose.bones:
            bone.select = bone.name == self.bone_name
        metarig.data.bones.active = metarig.data.bones[self.bone_name]

        for area in context.screen.areas:
            if area.type == 'PROPERTIES':
                try:
                    area.spaces.active.context = 'BONE'
                except TypeError:
                    # this editor is pinned to something else
                    pass
            if area.type == 'VIEW_3D':
                region = next(region for region in area.regions if region.type == 'WINDOW')
                with context.temp_override(area=area, region=region):
                    bpy.ops.view3d.view_selected()


classes = [
    SetDefault,
    SwitchModes,
    ConvertToRigifyRig,
    RevertToSourceRig,
    BakeActionsToSourceRig,
    SaveMetarig,
    SaveRigNodes,
    SyncRigActions,
    RemoveRigTemplate,
    ExportRigTemplate,
    ImportRigTemplate,
    CreateNodesFromSelectedBones,
    CreateLinkFromSelectedBones,
    LinkPieMenu,
    CombineSelectedNodes,
    AlignActiveNodeSockets,
    AddBoneNode,
    ConstrainSourceToDeform,
    RemoveConstraints,
    ReportError
]


def register():
    """
    Registers the operators.
    """
    for operator_class in classes:
        bpy.utils.register_class(operator_class)


def unregister():
    """
    Unregisters the operators.
    """
    for operator_class in reversed(classes):
        if operator_class.is_registered:
            bpy.utils.unregister_class(operator_class)
