# Copyright Epic Games, Inc. All Rights Reserved.
"""
The node tree in which the links between the bones are edited.

Every socket stands for a bone. The outputs belong to the rig that is constrained, and the inputs to the rig that it
follows.
"""

import re

import bpy

from . import constraints, templates, utilities
from ..constants import Modes, NODE_MODES, Nodes, Rigify

# the bones of the control rig that make sense to link
CONTROL_BONES_REGEX = {
    Modes.FK_TO_SOURCE.name: re.compile(r'^(?!VIS|DEF|ORG|MCH|ik)'),
    Modes.SOURCE_TO_DEFORM.name: re.compile(r'(DEF|ORG-eye|root)')
}

# the nodes and links that the constraints were made for
_applied_state = None


# ---------------- node types ----------------
class BoneRemappingNodes(bpy.types.NodeTree):
    """Links the bones of the source rig and the control rig"""
    bl_idname = Nodes.TREE_TYPE
    bl_label = Nodes.TREE_NAME
    bl_icon = 'NODETREE'

    @classmethod
    def get_from_context(cls, context):
        """
        Gets what a node editor of this type shows, so that the user doesn't have to look for the node tree.
        """
        return get_node_tree(), None, None

    def update(self):
        """
        Is called by Blender every time that the nodes or links change.
        """
        schedule_update()


class BoneNodeSocket(bpy.types.NodeSocket):
    """Stands for a bone"""
    bl_idname = Nodes.SOCKET_TYPE
    bl_label = 'Bone Node Socket'

    def draw(self, context, layout, node, text):
        """
        Draws the name of the bone, and which bone it is linked to.
        """
        if self.is_linked and not self.is_output:
            text = f'{self.links[0].from_socket.name}  →  {self.name}'
        layout.label(text=text)

    def draw_color(self, context, node):
        """
        Gets the color of the socket, which is different for the source rig object.
        """
        if self.name == Nodes.OBJECT_SOCKET:
            return 1.0, 0.627, 0.0, 0.75
        return self.draw_color_simple()

    @classmethod
    def draw_color_simple(cls):
        """
        Gets the default color of the socket.
        """
        return 0.314, 0.784, 1.0, 0.5


class BoneRemappingNode(bpy.types.Node):
    """Has sockets for bones of one of the rigs"""
    bl_idname = Nodes.NODE_TYPE
    bl_label = 'Bones'
    bl_icon = 'BONE_DATA'
    bl_width_default = 200

    @classmethod
    def poll(cls, node_tree):
        """
        Checks if the node can be added to the node tree.
        """
        return node_tree.bl_idname == Nodes.TREE_TYPE

    def draw_label(self):
        """
        Gets the label for nodes that the user didn't give one.
        """
        return self.name


# ---------------- reading ----------------
def get_node_tree(create=False):
    """
    Gets the node tree.

    :param bool create: Whether to make the node tree when it doesn't exist.
    :return NodeTree: The node tree, or None.
    """
    for node_tree in bpy.data.node_groups:
        if node_tree.bl_idname == Nodes.TREE_TYPE:
            return node_tree
    if create:
        return bpy.data.node_groups.new(Nodes.TREE_NAME, Nodes.TREE_TYPE)


def get_node_data():
    """
    Gets the attributes of all nodes.

    :return list[dict]: The attributes of the nodes.
    """
    node_tree = get_node_tree()
    if not node_tree:
        return []

    node_data = []
    for node in node_tree.nodes:
        data = {
            'name': node.name,
            'label': node.label,
            'color': list(node.color),
            'use_custom_color': node.use_custom_color,
            'location': list(node.location_absolute),
            'width': node.width,
            'height': node.height,
            'type': node.type,
            'inputs': [socket.name for socket in node.inputs],
            'outputs': [socket.name for socket in node.outputs],
            'mode': bpy.context.scene.ue2rigify.previous_mode
        }
        if node.parent:
            data['parent'] = node.parent.name
        if node.type == 'FRAME':
            data['shrink'] = node.shrink
            data['label_size'] = node.label_size
            if node.text:
                data['text'] = node.text.name
        node_data.append(data)
    return node_data


def get_link_data(links=None):
    """
    Gets the links between the nodes.

    :param list[NodeLink] links: The links. Uses all links if not given.
    :return list[dict]: The links.
    """
    if links is None:
        node_tree = get_node_tree()
        links = node_tree.links if node_tree else []

    return [{
        'from_node': link.from_node.name,
        'to_node': link.to_node.name,
        'from_socket': link.from_socket.name,
        'to_socket': link.to_socket.name
    } for link in links]


def is_output_rig(rig, mode):
    """
    Checks on which side of the links the rig is.

    :param Object rig: The source rig or the control rig.
    :param str mode: One of the modes with links.
    :return bool: Whether the bones of the rig are outputs. Otherwise, they are inputs.
    """
    is_source_rig = rig == bpy.context.scene.ue2rigify.source_rig
    return is_source_rig == (mode == Modes.SOURCE_TO_DEFORM.name)


def get_linkable_bones(rig, mode):
    """
    Gets the bones that can be linked in a mode.

    :param Object rig: The source rig or the control rig.
    :param str mode: One of the modes with links.
    :return list[str]: The names of the bones.
    """
    names = [bone.name for bone in rig.data.bones]
    if rig == bpy.context.scene.ue2rigify.source_rig:
        return names
    return [name for name in names if CONTROL_BONES_REGEX[mode].search(name)]


# ---------------- creating ----------------
def get_node_name(rig, bone_name):
    """
    Gets the name of a node.

    :param Object rig: The source rig or the control rig.
    :param str bone_name: The bone that the node is named after.
    :return str: The name.
    """
    if bone_name == Nodes.OBJECT_SOCKET:
        return 'Source Rig Object'
    kind = 'Source' if rig == bpy.context.scene.ue2rigify.source_rig else 'Control'
    return f'{kind} Rig {bone_name}'


def create_node(node_data):
    """
    Creates a node.

    :param dict node_data: The attributes of the node, where only the name is required.
    :return Node: The new node.
    """
    node_tree = get_node_tree(create=True)
    node = node_tree.nodes.new('NodeFrame' if node_data.get('type') == 'FRAME' else Nodes.NODE_TYPE)
    node.name = node_data['name']
    node.select = False

    for attribute in ['label', 'color', 'use_custom_color', 'width', 'height', 'shrink', 'label_size']:
        if node_data.get(attribute) is not None and hasattr(node, attribute):
            setattr(node, attribute, node_data[attribute])

    if node_data.get('text'):
        node.text = bpy.data.texts.get(node_data['text'])
    if node_data.get('location'):
        node.location_absolute = node_data['location']

    for socket_name in node_data.get('inputs', []):
        node.inputs.new(Nodes.SOCKET_TYPE, socket_name)
    for socket_name in node_data.get('outputs', []):
        node.outputs.new(Nodes.SOCKET_TYPE, socket_name)
    return node


def create_bone_node(rig, bone_names, location):
    """
    Creates a node for bones of a rig.

    :param Object rig: The source rig or the control rig.
    :param list[str] bone_names: The names of the bones.
    :param tuple location: Where to put the node.
    :return Node: The new node.
    """
    is_output = is_output_rig(rig, bpy.context.scene.ue2rigify.previous_mode)
    return create_node({
        'name': get_node_name(rig, bone_names[-1]),
        'location': location,
        'outputs' if is_output else 'inputs': bone_names
    })


def create_links(link_data):
    """
    Links the sockets of existing nodes.

    :param list[dict] link_data: The links.
    """
    node_tree = get_node_tree()
    for link in link_data:
        from_node = node_tree.nodes.get(link['from_node'])
        to_node = node_tree.nodes.get(link['to_node'])
        if from_node and to_node:
            from_socket = from_node.outputs.get(link['from_socket'])
            to_socket = to_node.inputs.get(link['to_socket'])
            if from_socket and to_socket:
                node_tree.links.new(to_socket, from_socket)


def populate_node_tree(node_data, link_data):
    """
    Creates the node tree, and shows it in the open node editors.

    :param list[dict] node_data: The attributes of the nodes.
    :param list[dict] link_data: The links.
    """
    global _applied_state
    remove_node_tree()
    node_tree = get_node_tree(create=True)
    for data in node_data:
        create_node(data)

    # a node can be in the list before its frame
    for data in node_data:
        node = node_tree.nodes.get(data['name'])
        parent = node_tree.nodes.get(data.get('parent', ''))
        if node and parent:
            node.parent = parent
            node.location_absolute = data['location']

    create_links(link_data)
    set_active_node_tree(node_tree)
    _applied_state = get_state()


def set_active_node_tree(node_tree):
    """
    Shows the node tree in all node editors of this type.

    :param NodeTree node_tree: A node tree.
    """
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.ui_type == Nodes.TREE_TYPE:
                area.spaces.active.node_tree = node_tree


def remove_node_tree():
    """
    Removes the node tree.
    """
    for node_tree in list(bpy.data.node_groups):
        if node_tree.bl_idname == Nodes.TREE_TYPE:
            bpy.data.node_groups.remove(node_tree)


# ---------------- updating ----------------
def get_state():
    """
    Gets the part of the node tree that has an effect on the constraints or on the saved template.

    :return tuple: The nodes and the links.
    """
    return get_node_data(), get_link_data()


def reset_state():
    """
    Makes the constraints again, for when they may not match the nodes anymore.
    """
    global _applied_state
    _applied_state = None
    schedule_update()


def schedule_update():
    """
    Updates the constraints as soon as Blender is done with changing the nodes. The node tree can't be changed before.
    """
    if utilities.is_editing_nodes() and not bpy.app.background:
        if not bpy.app.timers.is_registered(update_constraints):
            bpy.app.timers.register(update_constraints, first_interval=0)


def update_constraints(force=False):
    """
    Saves the nodes to the template, and constrains the rigs in the way that the nodes are linked.

    :param bool force: Whether to do this even if nothing changed.
    """
    global _applied_state
    if not utilities.is_editing_nodes():
        return

    properties = bpy.context.scene.ue2rigify
    source_rig = properties.source_rig
    control_rig = utilities.get_control_rig()
    if not source_rig or not control_rig:
        return

    remove_invalid_links(source_rig, control_rig)
    state = get_state()
    if state == _applied_state and not force:
        return

    save_nodes(properties)
    if force or not _applied_state or state[1] != _applied_state[1]:
        constraints.constrain_for_mode(source_rig, control_rig, properties.previous_mode, links=state[1])
    _applied_state = state


def save_nodes(properties):
    """
    Saves the nodes to the template that is being edited.

    :param PropertyGroup properties: The properties of the add-on.
    """
    if properties.previous_mode in NODE_MODES and get_node_tree():
        templates.save_nodes_and_links(
            properties.previous_template,
            properties.previous_mode,
            get_node_data(),
            get_link_data()
        )


def remove_invalid_links(source_rig, control_rig):
    """
    Removes links between bones that don't exist, and links that are there more than once.

    :param Object source_rig: The source rig.
    :param Object control_rig: The control rig.
    """
    node_tree = get_node_tree()
    if not node_tree:
        return

    source_names = {bone.name for bone in source_rig.data.bones} | {Nodes.OBJECT_SOCKET}
    control_names = {bone.name for bone in control_rig.data.bones}
    is_source_output = is_output_rig(source_rig, bpy.context.scene.ue2rigify.previous_mode)

    linked_names = set()
    invalid_links = []
    # the newest link is the one that the user wants
    for link in reversed(node_tree.links):
        names = (link.from_socket.name, link.to_socket.name)
        source_name, control_name = names if is_source_output else reversed(names)
        if source_name not in source_names or control_name not in control_names or names in linked_names:
            invalid_links.append(link)
        linked_names.add(names)

    for link in invalid_links:
        node_tree.links.remove(link)


# ---------------- editing ----------------
def get_selected_bones():
    """
    Gets the selected bones of both rigs.

    :return dict: The names of the selected bones for each rig that has any.
    """
    properties = bpy.context.scene.ue2rigify
    selected_bones = {}
    for rig in [properties.source_rig, utilities.get_control_rig()]:
        if rig and rig.select_get():
            names = [bone.name for bone in rig.pose.bones if bone.select]
            if names:
                selected_bones[rig] = names
    return selected_bones


def get_new_node_position():
    """
    Gets a position above all nodes.

    :return float: The vertical position.
    """
    node_tree = get_node_tree(create=True)
    return max([node.location_absolute.y + node.height + 20 for node in node_tree.nodes], default=0)


def create_nodes_from_selected_bones():
    """
    Creates a node for each rig, with the selected bones as its sockets.

    :return bool: Whether any bones were selected.
    """
    selected_bones = get_selected_bones()
    mode = bpy.context.scene.ue2rigify.previous_mode
    position = get_new_node_position()
    for rig, bone_names in selected_bones.items():
        create_bone_node(rig, bone_names, (-300 if is_output_rig(rig, mode) else 300, position))
    update_constraints()
    return bool(selected_bones)


def create_link_from_selected_bones():
    """
    Links the selected bone of the source rig to the selected bone of the control rig.

    :return bool: Whether exactly one bone was selected on both rigs.
    """
    selected_bones = get_selected_bones()
    if [len(names) for names in selected_bones.values()] != [1, 1]:
        return False

    properties = bpy.context.scene.ue2rigify
    source_rig = properties.source_rig
    control_rig = utilities.get_control_rig()
    pairs = [(selected_bones[source_rig][0], selected_bones[control_rig][0])]
    if properties.mirror_constraints:
        mirrored_pair = get_mirrored_bones(*pairs[0], properties)
        if mirrored_pair:
            pairs.append(mirrored_pair)

    position = get_new_node_position()
    is_source_output = is_output_rig(source_rig, properties.previous_mode)
    source_node = create_bone_node(source_rig, [pair[0] for pair in pairs], (-300 if is_source_output else 300, position))
    control_node = create_bone_node(control_rig, [pair[1] for pair in pairs], (300 if is_source_output else -300, position))
    from_node, to_node = (source_node, control_node) if is_source_output else (control_node, source_node)
    for from_socket, to_socket in zip(from_node.outputs, to_node.inputs):
        get_node_tree().links.new(to_socket, from_socket)

    update_constraints()
    return True


def get_mirrored_bones(source_name, control_name, properties):
    """
    Gets the bones on the other side of the rigs.

    :param str source_name: A bone of the source rig.
    :param str control_name: A bone of the control rig.
    :param PropertyGroup properties: The properties of the add-on.
    :return tuple: The names of the source bone and the control bone, or None if they don't have another side.
    """
    left_token = properties.left_x_mirror_token
    right_token = properties.right_x_mirror_token
    if not left_token or not right_token:
        return None

    for control_tokens, source_tokens in [
        ((Rigify.LEFT_TOKEN, Rigify.RIGHT_TOKEN), (left_token, right_token)),
        ((Rigify.RIGHT_TOKEN, Rigify.LEFT_TOKEN), (right_token, left_token))
    ]:
        if control_tokens[0] in control_name and source_tokens[0] in source_name:
            mirrored_control_name = control_name.replace(*control_tokens)
            # only the last one, because the token can also be a part of the name of the bone, i.e. `l_leg_l`
            start, _, end = source_name.rpartition(source_tokens[0])
            mirrored_source_name = f'{start}{source_tokens[1]}{end}'

            if (
                mirrored_control_name in utilities.get_control_rig().data.bones
                and mirrored_source_name in properties.source_rig.data.bones
            ):
                return mirrored_source_name, mirrored_control_name
    return None


def align_sockets(links):
    """
    Orders the sockets on both sides of the links in the same way, so that the links don't cross each other.

    :param list[dict] links: The links.
    """
    node_tree = get_node_tree()
    counts = {}
    for link in links:
        for node_name, attribute, socket_name in [
            (link['from_node'], 'outputs', link['from_socket']),
            (link['to_node'], 'inputs', link['to_socket'])
        ]:
            node = node_tree.nodes.get(node_name)
            if not node:
                continue
            sockets = getattr(node, attribute)
            index = sockets.find(socket_name)
            new_index = counts.get((node_name, attribute), 0)
            # a socket with more links was moved already
            if index >= new_index:
                sockets.move(index, new_index)
                counts[(node_name, attribute)] = new_index + 1


def align_active_node_sockets(active_node):
    """
    Aligns the sockets of a node with the ones that they are linked to.

    :param Node active_node: A node.
    """
    links = [link for socket in [*active_node.inputs, *active_node.outputs] for link in socket.links]
    align_sockets(get_link_data(links))
    update_constraints()


def combine_nodes(nodes, active_node):
    """
    Replaces nodes with a single one that has all of their sockets.

    :param list[Node] nodes: The nodes.
    :param Node active_node: The node that has the name for the new one.
    :return Node: The new node, or None if the nodes can't be combined.
    """
    nodes = [node for node in nodes if node.bl_idname == Nodes.NODE_TYPE]
    # a dictionary keeps the order, but not the duplicates
    inputs = list(dict.fromkeys(socket.name for node in nodes for socket in node.inputs))
    outputs = list(dict.fromkeys(socket.name for node in nodes for socket in node.outputs))
    if len(nodes) < 2 or (inputs and outputs):
        return None

    name = active_node.name if active_node in nodes else nodes[0].name
    names = {node.name for node in nodes}
    links = [
        {**link, 'from_node': name if link['from_node'] in names else link['from_node'],
         'to_node': name if link['to_node'] in names else link['to_node']}
        for link in get_link_data([
            link for node in nodes for socket in [*node.inputs, *node.outputs] for link in socket.links
        ])
    ]
    location = [sum(node.location_absolute[axis] for node in nodes) / len(nodes) for axis in range(2)]

    node_tree = get_node_tree()
    for node in nodes:
        node_tree.nodes.remove(node)

    combined_node = create_node({'name': name, 'location': location, 'inputs': inputs, 'outputs': outputs})
    combined_node.select = True
    node_tree.nodes.active = combined_node
    create_links(links)
    align_sockets(links)
    update_constraints()
    return combined_node


classes = [
    BoneNodeSocket,
    BoneRemappingNode,
    BoneRemappingNodes
]


def register():
    """
    Registers the node types when the add-on is enabled.
    """
    for node_class in classes:
        bpy.utils.register_class(node_class)


def unregister():
    """
    Unregisters the node types when the add-on is disabled.
    """
    if bpy.app.timers.is_registered(update_constraints):
        bpy.app.timers.unregister(update_constraints)
    for node_class in reversed(classes):
        if node_class.is_registered:
            bpy.utils.unregister_class(node_class)
