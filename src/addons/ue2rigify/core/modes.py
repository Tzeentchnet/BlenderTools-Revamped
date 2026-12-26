# Copyright Epic Games, Inc. All Rights Reserved.
"""
Switches between the modes of the add-on.

`selected_mode`, `selected_rig_template` and `source_rig` are what the user picked. `previous_mode`,
`previous_template` and `previous_source_rig` are what the scene is set up for, so they are used to clean up the mode
that is left.
"""

import json
import re
import zlib
from contextlib import contextmanager

import bpy
from mathutils import Matrix

from . import actions as action_utilities
from . import baking, constraints, nodes, templates, utilities, viewport
from .utilities import RigError
from ..constants import Collections, Modes, NODE_MODES, Nodes, Rigify, Template
from ..settings import viewport_settings

_is_switching = False


# ---------------- property callbacks ----------------
@contextmanager
def ignore_property_changes():
    """
    Keeps the property callbacks from starting another switch.
    """
    global _is_switching
    previous_value = _is_switching
    _is_switching = True
    try:
        yield
    finally:
        _is_switching = previous_value


def on_mode_changed(self=None, context=None):
    """
    Is called by Blender when the user selects a mode.
    """
    if _is_switching:
        return
    try:
        switch_modes(bpy.context.scene.ue2rigify)
    except (RigError, templates.TemplateError) as error:
        utilities.report_error(
            getattr(error, 'title', 'Rig Template Error'),
            getattr(error, 'message', str(error)),
            getattr(error, 'bone_name', '')
        )


def on_template_changed(self=None, context=None):
    """
    Is called by Blender when the user selects a template.
    """
    if _is_switching:
        return
    properties = bpy.context.scene.ue2rigify
    is_new = properties.selected_rig_template == Template.CREATE_NEW
    # this is always assigned, because the template has to be left as well
    properties.selected_mode = Modes.METARIG.name if is_new else Modes.SOURCE.name


def on_source_rig_changed(self=None, context=None):
    """
    Is called by Blender when the user selects a source rig.
    """
    properties = bpy.context.scene.ue2rigify
    if not _is_switching and properties.previous_mode != Modes.SOURCE.name:
        properties.selected_mode = Modes.SOURCE.name


def on_starter_metarig_changed(self=None, context=None):
    """
    Is called by Blender when the user selects what a new template is made from.
    """
    properties = bpy.context.scene.ue2rigify
    if properties.previous_mode == Modes.METARIG.name and properties.previous_template == Template.CREATE_NEW:
        utilities.exit_modes()
        remove_metarig()
        try:
            edit_metarig(properties)
        except (RuntimeError, templates.TemplateError) as error:
            utilities.report_error('Rig Template Error', str(error))


# ---------------- switching ----------------
def switch_modes(properties):
    """
    Leaves the current mode, and sets the scene up for the selected one.

    :param PropertyGroup properties: The properties of the add-on.
    """
    # files from older versions don't have these
    if properties.previous_mode != Modes.SOURCE.name and not properties.previous_template:
        properties.previous_template = properties.selected_rig_template
        properties.previous_source_rig = properties.source_rig

    with ignore_property_changes():
        try:
            validate(properties)
        except RigError:
            # stay in the current mode
            properties.selected_mode = properties.previous_mode
            properties.selected_rig_template = properties.previous_template or Template.DEFAULT_MALE_TEMPLATE
            raise

        leave_mode(properties)
        properties.previous_mode = properties.selected_mode
        properties.previous_template = properties.selected_rig_template
        properties.previous_source_rig = properties.source_rig

        try:
            enter_mode(properties)
        except Exception as error:
            # don't leave a scene behind that is only partly set up
            properties.previous_mode = properties.selected_mode = Modes.SOURCE.name
            clean_up(properties, properties.source_rig)
            if isinstance(error, (RigError, templates.TemplateError)):
                raise
            raise RigError('The mode could not be changed', str(error)) from error


def validate(properties):
    """
    Checks that the selected mode can be used.

    :param PropertyGroup properties: The properties of the add-on.
    """
    if properties.selected_mode == Modes.SOURCE.name:
        return

    source_rig = properties.source_rig
    if not source_rig:
        raise RigError('No Source Rig', 'Select a source rig first')
    if not utilities.is_rigify_enabled():
        raise RigError('Rigify Is Disabled', 'Enable the Rigify add-on in the preferences')
    if not source_rig.is_editable:
        raise RigError('Linked Source Rig', f'"{source_rig.name}" is linked from another file and can not be changed')
    if not utilities.is_in_view_layer(source_rig):
        raise RigError('Hidden Source Rig', f'"{source_rig.name}" is not in the active view layer')

    is_hidden = source_rig.hide_get()
    source_rig.hide_set(False)
    is_visible = source_rig.visible_get()
    source_rig.hide_set(is_hidden)
    if not is_visible:
        raise RigError('Hidden Source Rig', f'Make sure that "{source_rig.name}" and its collection are not hidden')

    scale = [round(value, 2) for value in source_rig.scale]
    if scale != [1, 1, 1]:
        raise RigError('Invalid Scale', f'The source rig "{source_rig.name}" has a scale of {scale}, it must be 1')

    # the names are needed for the generated rigs
    if properties.previous_mode == Modes.SOURCE.name:
        for name in [Rigify.CONTROL_RIG_NAME, Rigify.META_RIG_NAME]:
            if name in bpy.data.objects:
                raise RigError('Name In Use', f'Rename the object "{name}", because UE to Rigify needs this name')


def leave_mode(properties):
    """
    Saves everything that was made in the current mode, and removes the generated objects.

    :param PropertyGroup properties: The properties of the add-on.
    """
    mode = properties.previous_mode
    if mode == Modes.SOURCE.name:
        return

    if mode == Modes.METARIG.name:
        utilities.exit_modes()
        save_metarig(properties)
    elif mode in NODE_MODES:
        nodes.save_nodes(properties)
    elif mode == Modes.CONTROL.name:
        save_control_state(properties)

    clean_up(properties, properties.previous_source_rig)


def clean_up(properties, source_rig):
    """
    Removes all generated objects.

    :param PropertyGroup properties: The properties of the add-on.
    :param Object source_rig: The source rig that the objects were made for.
    """
    utilities.exit_modes()
    nodes.remove_node_tree()
    constraints.remove_constraints(source_rig)
    control_rig = utilities.get_control_rig()
    if control_rig:
        utilities.remove_objects([control_rig])
    utilities.remove_collection(Rigify.WIDGETS_COLLECTION_NAME)
    remove_metarig()

    extras_collection = bpy.data.collections.get(Collections.EXTRAS_COLLECTION_NAME)
    if extras_collection and not extras_collection.objects and not extras_collection.children:
        bpy.data.collections.remove(extras_collection)

    viewport.restore_state(properties, source_rig)
    if source_rig and utilities.is_in_view_layer(source_rig):
        utilities.set_active_object(source_rig)


def enter_mode(properties):
    """
    Sets the scene up for the selected mode.

    :param PropertyGroup properties: The properties of the add-on.
    """
    mode = properties.selected_mode
    if mode == Modes.SOURCE.name:
        return

    viewport.save_state(properties, properties.source_rig)
    if mode == Modes.METARIG.name:
        edit_metarig(properties)
    elif mode in NODE_MODES:
        edit_nodes(properties)
    elif mode == Modes.CONTROL.name:
        convert_to_control_rig(properties)


# ---------------- metarig ----------------
def remove_metarig():
    """
    Removes the metarig.
    """
    metarig = bpy.data.objects.get(Rigify.META_RIG_NAME)
    if metarig:
        utilities.remove_objects([metarig])


def create_metarig(template):
    """
    Creates the metarig of a template.

    :param str template: The name of a template, or of one of the metarigs that come with Rigify.
    :return Object: The metarig.
    """
    utilities.set_active_object(None)

    if template in templates.STARTER_METARIGS:
        getattr(bpy.ops.object, template)()
    else:
        file_path = templates.get_file_path(template, Template.METARIG_FILE)
        if not file_path.is_file():
            raise templates.TemplateError(f'The template "{template}" has no metarig')

        armature = bpy.data.armatures.new(Rigify.META_RIG_NAME)
        metarig = bpy.data.objects.new(Rigify.META_RIG_NAME, armature)
        bpy.context.scene.collection.objects.link(metarig)
        utilities.set_active_object(metarig)

        # the file is a script that was generated by Rigify
        namespace = {'__name__': Rigify.META_RIG_NAME, '__file__': str(file_path)}
        exec(compile(file_path.read_text(encoding='utf-8'), str(file_path), 'exec'), namespace)
        namespace['create'](metarig)

    utilities.exit_modes()
    metarig = bpy.data.objects[Rigify.META_RIG_NAME]
    apply_scale(metarig, 1 / bpy.context.scene.unit_settings.scale_length)
    return metarig


def apply_scale(rig, factor):
    """
    Scales a rig, and applies its scale to the bones.

    :param Object rig: A rig.
    :param float factor: How much to scale the rig.
    """
    matrix = Matrix.Diagonal((*(rig.scale * factor), 1))
    if matrix != Matrix.Identity(4):
        rig.data.transform(matrix)
        rig.scale = (1, 1, 1)


def edit_metarig(properties):
    """
    Lets the user edit the metarig.

    :param PropertyGroup properties: The properties of the add-on.
    """
    template = properties.previous_template
    if template == Template.CREATE_NEW:
        template = properties.selected_starter_metarig_template or Template.DEFAULT_MALE_TEMPLATE

    metarig = create_metarig(template)
    settings = viewport_settings.metarig_mode_settings
    viewport.apply_settings([(properties.source_rig, settings['source_rig']), (metarig, settings['metarig'])])


def save_metarig(properties):
    """
    Saves the metarig to the template.

    :param PropertyGroup properties: The properties of the add-on.
    """
    metarig = bpy.data.objects.get(Rigify.META_RIG_NAME)
    if not metarig:
        return

    template = properties.previous_template
    if template == Template.CREATE_NEW:
        # the user went on without saving the new template
        if properties.selected_rig_template != Template.CREATE_NEW:
            return
        error = templates.get_name_error(properties.new_template_name)
        if error:
            properties.selected_rig_template = Template.DEFAULT_MALE_TEMPLATE
            utilities.report_error('The template was not saved', error)
            return
        template = templates.parse_template_name(properties.new_template_name)

    # templates don't depend on the unit scale of the scene
    apply_scale(metarig, bpy.context.scene.unit_settings.scale_length)

    text_name = f'{Rigify.META_RIG_NAME}.py'
    is_new_text = text_name not in bpy.data.texts
    utilities.set_active_object(metarig)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.armature.rigify_encode_metarig()
    bpy.ops.object.mode_set(mode='OBJECT')
    text = bpy.data.texts[text_name]
    templates.write_file(template, Template.METARIG_FILE, text.as_string())
    if is_new_text:
        bpy.data.texts.remove(text)

    if properties.selected_rig_template == Template.CREATE_NEW:
        properties.selected_rig_template = template
        properties.new_template_name = ''


# ---------------- control rig ----------------
def create_control_rig(properties):
    """
    Generates the control rig from the metarig of the template.

    :param PropertyGroup properties: The properties of the add-on.
    :return Object: The control rig.
    """
    metarig = create_metarig(properties.previous_template)
    utilities.set_active_object(metarig)
    try:
        bpy.ops.pose.rigify_generate()
    except RuntimeError as error:
        message = re.sub(r'^.*(RIGIFY ERROR|has thrown an exception):\s*', '', str(error).strip(), flags=re.DOTALL)
        bone_name = re.search(r"Bone '([^']+)'", message)
        raise RigError('Rigify Error', message, bone_name.group(1) if bone_name else '') from error
    finally:
        utilities.exit_modes()
        remove_metarig()

    control_rig = utilities.get_control_rig()
    if not control_rig:
        raise RigError('Rigify Error', 'Rigify did not generate a control rig')

    # keep the generated objects together
    collection = constraints.get_extras_collection()
    utilities.move_to_collection(control_rig, collection)
    widgets_collection = bpy.data.collections.get(Rigify.WIDGETS_COLLECTION_NAME)
    if widgets_collection:
        utilities.move_to_collection(widgets_collection, collection)

    # this shows the rigs on top of each other. The constraints don't need it
    control_rig.matrix_world = properties.source_rig.matrix_world
    return control_rig


def edit_nodes(properties):
    """
    Lets the user edit how the bones are linked.

    :param PropertyGroup properties: The properties of the add-on.
    """
    mode = properties.selected_mode
    source_rig = properties.source_rig
    control_rig = create_control_rig(properties)

    link_data = templates.get_links(properties.previous_template, mode)
    constraints.constrain_for_mode(source_rig, control_rig, mode, link_data)
    nodes.populate_node_tree(templates.get_nodes(properties.previous_template, mode), link_data)

    if mode == Modes.FK_TO_SOURCE.name:
        settings = viewport_settings.fk_to_source_mode_settings
        rigs = [(control_rig, settings['control_rig']), (source_rig, settings['source_rig'])]
    else:
        settings = viewport_settings.source_to_deform_mode_settings
        rigs = [(source_rig, settings['source_rig']), (control_rig, settings['control_rig'])]
    viewport.apply_settings(rigs)


def convert_to_control_rig(properties):
    """
    Generates the control rig, gives it the animation of the source rig, and lets it drive the source rig.

    :param PropertyGroup properties: The properties of the add-on.
    """
    source_rig = properties.source_rig
    template = properties.previous_template
    control_rig = create_control_rig(properties)

    # the animation is baked to the FK bones
    for bone in control_rig.pose.bones:
        if isinstance(bone.get('IK_FK'), float):
            bone['IK_FK'] = 1.0

    # the keys of the source rig object can only be copied to the bone when both have the same rotation mode
    for link in templates.get_links(template, Modes.SOURCE_TO_DEFORM.name):
        bone = control_rig.pose.bones.get(link['to_socket'])
        if link['from_socket'] == Nodes.OBJECT_SOCKET and bone:
            bone.rotation_mode = source_rig.rotation_mode

    if utilities.get_strips(source_rig) or (source_rig.animation_data and source_rig.animation_data.action):
        constraints.constrain_for_mode(source_rig, control_rig, Modes.FK_TO_SOURCE.name)
        baking.bake_between_rigs(source_rig, control_rig, properties)

    constraints.remove_constraints(control_rig)
    constraints.constrain_for_mode(source_rig, control_rig, Modes.SOURCE_TO_DEFORM.name)

    settings = viewport_settings.control_mode_settings
    viewport.apply_settings([(source_rig, settings['source_rig']), (control_rig, settings['control_rig'])])
    load_metadata(template, control_rig)
    properties.metadata_checksum = get_checksum(get_metadata(control_rig))
    load_control_state(properties, control_rig)


def bake_to_source_rig(properties):
    """
    Bakes the animation of the control rig to the source rig, and goes back to source mode.

    :param PropertyGroup properties: The properties of the add-on.
    """
    control_rig = utilities.get_control_rig()
    utilities.exit_modes()
    # hidden objects are not always evaluated
    properties.source_rig.hide_set(False)
    baking.bake_between_rigs(control_rig, properties.source_rig, properties, bake_to_source=True)
    properties.selected_mode = Modes.SOURCE.name


# ---------------- state of the control rig ----------------
def save_control_state(properties):
    """
    Remembers the active action and the custom properties of the control rig, and saves its look to the template.

    :param PropertyGroup properties: The properties of the add-on.
    """
    control_rig = utilities.get_control_rig()
    if not control_rig:
        return

    action = control_rig.animation_data and control_rig.animation_data.action
    properties.control_state = json.dumps({
        'template': properties.previous_template,
        'active_action': action.name if action else '',
        'properties': {
            bone.name: {
                key: value for key, value in bone.items() if isinstance(value, (bool, int, float, str))
            } for bone in control_rig.pose.bones if bone.keys()
        }
    })

    metadata = get_metadata(control_rig)
    if get_checksum(metadata) != properties.metadata_checksum:
        templates.write_json(properties.previous_template, Template.METADATA_FILE, metadata)


def load_control_state(properties, control_rig):
    """
    Restores what `save_control_state` remembered.

    :param PropertyGroup properties: The properties of the add-on.
    :param Object control_rig: The control rig.
    """
    if not properties.control_state:
        return
    state = json.loads(properties.control_state)
    if state['template'] != properties.previous_template:
        return

    for _, strip in utilities.get_strips(control_rig):
        if strip.action.name == state['active_action']:
            action_utilities.assign_action(control_rig, strip.action, strip.action_slot)
            break

    for bone_name, bone_properties in state['properties'].items():
        bone = control_rig.pose.bones.get(bone_name)
        for key, value in bone_properties.items():
            if bone and key in bone:
                bone[key] = value


def get_checksum(metadata):
    """
    Gets a number to see if the look of the control rig was changed.

    :param dict metadata: The data from `get_metadata`.
    :return str: The number.
    """
    return str(zlib.crc32(json.dumps(metadata).encode()))


def get_metadata(rig):
    """
    Gets the look of the control rig.

    :param Object rig: The control rig.
    :return dict: The settings of the object and the armature, and the custom shapes of the bones.
    """
    return {
        'object': {'show_in_front': rig.show_in_front},
        'armature': {
            'show_names': rig.data.show_names,
            'show_bone_custom_shapes': rig.data.show_bone_custom_shapes,
            'show_bone_colors': rig.data.show_bone_colors
        },
        'bones': {
            bone.name: {
                'custom_shape': {
                    'name': bone.custom_shape.name,
                    'translation': list(bone.custom_shape_translation),
                    'rotation': list(bone.custom_shape_rotation_euler),
                    'scale': list(bone.custom_shape_scale_xyz),
                    'use_bone_size': bone.use_custom_shape_bone_size
                }
            } for bone in rig.pose.bones if bone.custom_shape
        }
    }


def load_metadata(template, rig):
    """
    Restores the look of the control rig.

    :param str template: The name of a template.
    :param Object rig: The control rig.
    """
    metadata = templates.read_json(template, Template.METADATA_FILE, {})
    for data_block, key in [(rig, 'object'), (rig.data, 'armature')]:
        for attribute, value in metadata.get(key, {}).items():
            # templates from older versions have settings that are gone
            if hasattr(data_block, attribute):
                setattr(data_block, attribute, value)

    for bone_name, bone_data in metadata.get('bones', {}).items():
        bone = rig.pose.bones.get(bone_name)
        shape_data = bone_data.get('custom_shape', {})
        custom_shape = bpy.data.objects.get(shape_data.get('name', ''))
        if bone and custom_shape:
            bone.custom_shape = custom_shape
            bone.custom_shape_translation = shape_data['translation']
            bone.custom_shape_rotation_euler = shape_data['rotation']
            bone.custom_shape_scale_xyz = shape_data['scale']
            bone.use_custom_shape_bone_size = shape_data['use_bone_size']


# ---------------- handlers ----------------
@bpy.app.handlers.persistent
def on_undo(*args):
    """
    Makes the constraints match the nodes again.
    """
    nodes.reset_state()


def register():
    """
    Adds the handlers when the add-on is enabled.
    """
    bpy.app.handlers.undo_post.append(on_undo)
    bpy.app.handlers.redo_post.append(on_undo)


def unregister():
    """
    Removes the handlers when the add-on is disabled.
    """
    for handlers in [bpy.app.handlers.undo_post, bpy.app.handlers.redo_post]:
        if on_undo in handlers:
            handlers.remove(on_undo)
