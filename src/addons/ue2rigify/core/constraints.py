# Copyright Epic Games, Inc. All Rights Reserved.
"""
Constrains the bones of one rig to the bones of another one.

The bones of the rigs have different orientations. So for each link there is an empty that follows the bone of the
driving rig, and a child of it that has the orientation of the driven bone.
"""

import bpy
from mathutils import Matrix

from . import features, templates, utilities
from ..constants import Collections, Modes, Nodes

features.register_feature(features.Feature(
    'named_constraints',
    'Named constraints',
    'Gives constraints their name while they are created',
    (5, 3),
    lambda: 'name' in bpy.types.ObjectConstraints.bl_rna.functions['new'].parameters
))


def add_constraint(owner, target, subtarget=''):
    """
    Adds a constraint that copies the transforms of the target.

    :param Object or PoseBone owner: What to constrain.
    :param Object target: The object to follow.
    :param str subtarget: The bone to follow.
    """
    name = Collections.CONSTRAINTS_COLLECTION_NAME
    if features.is_enabled('named_constraints'):
        constraint = owner.constraints.new('COPY_TRANSFORMS', name=name)
    else:
        constraint = owner.constraints.new('COPY_TRANSFORMS')
        constraint.name = name
    constraint.target = target
    if subtarget:
        constraint.subtarget = subtarget


def get_extras_collection():
    """
    Gets the collection for everything that the add-on creates.

    :return Collection: The collection.
    """
    collection = bpy.data.collections.get(Collections.EXTRAS_COLLECTION_NAME)
    if not collection:
        collection = bpy.data.collections.new(Collections.EXTRAS_COLLECTION_NAME)
    if collection not in bpy.context.scene.collection.children_recursive:
        bpy.context.scene.collection.children.link(collection)
    return collection


def get_rest_matrix(rig, socket_name):
    """
    Gets where the bone is when the rig isn't posed.

    :param Object rig: A rig.
    :param str socket_name: The name of a bone, or of the object socket.
    :return Matrix: The matrix relative to the rig, or None if the bone doesn't exist.
    """
    if socket_name == Nodes.OBJECT_SOCKET:
        return Matrix.Identity(4)
    bone = rig.data.bones.get(socket_name)
    return bone.matrix_local if bone else None


def remove_constraints(*rigs):
    """
    Removes the constraints, and the empties that they need.

    :param Object rigs: The rigs to remove the constraints from.
    """
    for rig in rigs:
        if not rig:
            continue
        for owner in [rig, *rig.pose.bones]:
            for constraint in list(owner.constraints):
                is_own_name = constraint.name.split('.')[0] == Collections.CONSTRAINTS_COLLECTION_NAME
                if constraint.type == 'COPY_TRANSFORMS' and is_own_name:
                    owner.constraints.remove(constraint)

    utilities.remove_collection(Collections.CONSTRAINTS_COLLECTION_NAME)


def constrain(driven_rig, driving_rig, links):
    """
    Constrains the bones of a rig.

    :param Object driven_rig: The rig that will follow the other one. It has the bones on the from side of the links.
    :param Object driving_rig: The rig to follow. It has the bones on the to side of the links.
    :param list[dict] links: The links between the bones.
    """
    remove_constraints(driven_rig, driving_rig)
    if not links:
        return

    collection = bpy.data.collections.new(Collections.CONSTRAINTS_COLLECTION_NAME)
    get_extras_collection().children.link(collection)
    source_rig = bpy.context.scene.ue2rigify.source_rig

    linked_names = set()
    for link in links:
        driven_name = link['from_socket']
        driving_name = link['to_socket']
        driven_matrix = get_rest_matrix(driven_rig, driven_name)
        driving_matrix = get_rest_matrix(driving_rig, driving_name)
        # a bone can only follow a single other bone
        if driven_matrix is None or driving_matrix is None or driven_name in linked_names:
            continue
        linked_names.add(driven_name)

        parent = bpy.data.objects.new(f'parent_{driving_name}', None)
        child = bpy.data.objects.new(f'child_{driven_name}', None)
        collection.objects.link(parent)
        collection.objects.link(child)

        # both rigs are at the same place when they are not posed, so only the difference between the bones matters
        child.parent = parent
        child.matrix_basis = driving_matrix.inverted_safe() @ driven_matrix

        # the object socket always belongs to the source rig
        if driving_name == Nodes.OBJECT_SOCKET:
            add_constraint(parent, source_rig)
        else:
            add_constraint(parent, driving_rig, driving_name)

        if driven_name == Nodes.OBJECT_SOCKET:
            add_constraint(source_rig, child)
        else:
            add_constraint(driven_rig.pose.bones[driven_name], child)

    collection.hide_viewport = True


def constrain_for_mode(source_rig, control_rig, mode, links=None):
    """
    Constrains the rigs in the direction of the mode.

    :param Object source_rig: The source rig.
    :param Object control_rig: The control rig.
    :param str mode: One of the modes with links.
    :param list[dict] links: The links between the bones. Uses the ones of the active template if not given.
    """
    if links is None:
        links = templates.get_links(bpy.context.scene.ue2rigify.previous_template, mode)

    if mode == Modes.FK_TO_SOURCE.name:
        constrain(control_rig, source_rig, links)
    else:
        constrain(source_rig, control_rig, links)
