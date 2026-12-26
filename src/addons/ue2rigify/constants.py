# Copyright Epic Games, Inc. All Rights Reserved.

import os
from enum import Enum


class ToolInfo(Enum):
    NAME = 'ue2rigify'
    LABEL = 'UE to Rigify'
    DOCUMENTATION = 'https://github.com/Tzeentchnet/BlenderTools-Revamped/tree/main/docs/ue2rigify'


class Modes(Enum):
    SOURCE = 'Source'
    METARIG = 'Edit Metarig'
    FK_TO_SOURCE = 'FK to Source'
    SOURCE_TO_DEFORM = 'Source to Deform'
    CONTROL = 'Control'


# the modes in which the links between the bones are edited in the node editor
NODE_MODES = [Modes.FK_TO_SOURCE.name, Modes.SOURCE_TO_DEFORM.name]

# the actions of the source rig get this prefix, because the actions of the control rig have the original names
SOURCE_ACTION_PREFIX = f'{Modes.SOURCE.name}_'


class Collections:
    EXTRAS_COLLECTION_NAME = 'Extras'
    CONSTRAINTS_COLLECTION_NAME = 'Constraints'


class Nodes:
    TREE_NAME = 'Bone Remapping Nodes'
    TREE_TYPE = 'BoneRemappingNodes'
    SOCKET_TYPE = 'BoneNodeSocket'
    NODE_TYPE = 'BoneRemappingNode'
    # the name of the socket that stands for the source rig object, instead of for one of its bones
    OBJECT_SOCKET = 'object'


class Template:
    BUNDLED_FOLDER = os.path.join(os.path.dirname(__file__), 'resources', 'rig_templates')
    DEFAULT_MALE_TEMPLATE = 'male_mannequin_UE4'
    DEFAULT_FEMALE_TEMPLATE = 'female_mannequin_UE4'
    CREATE_NEW = 'create_new'
    METARIG_FILE = 'metarig.py'
    METADATA_FILE = 'control_metadata.json'


class Viewport:
    DISPLAY_SPHERE = 'display_sphere'


class Rigify:
    WIDGETS_COLLECTION_NAME = 'WGTS_rig'
    META_RIG_NAME = 'metarig'
    CONTROL_RIG_NAME = 'rig'
    LEFT_TOKEN = '.L'
    RIGHT_TOKEN = '.R'
