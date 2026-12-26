import importlib
import os
import shutil
import tempfile
import unittest
from pathlib import Path

import bpy

TEST_FILES = Path(__file__).parents[1] / 'test_files'
PREFIX = os.environ.get('BLENDER_TOOLS_TEST_PREFIX', '')


def import_addon(name):
    """
    Imports a module of an add-on, no matter how it is installed.

    :param str name: The name without the prefix that extensions get, i.e. `send2ue.core.utilities`.
    """
    return importlib.import_module(PREFIX + name)


def get_fcurves(action):
    return [
        fcurve
        for layer in action.layers for strip in layer.strips
        for channelbag in strip.channelbags for fcurve in channelbag.fcurves
    ]


def key_object(scene_object, name, values, data_path='location', index=0):
    """
    Creates an action with a key on each frame, starting at frame 1.
    """
    action = bpy.data.actions.new(name)
    animation_data = scene_object.animation_data or scene_object.animation_data_create()
    animation_data.action = action
    slot = action.slots.new('OBJECT', scene_object.name)
    animation_data.action_slot = slot
    channelbag = action.layers.new('Layer').strips.new(type='KEYFRAME').channelbag(slot, ensure=True)
    fcurve = channelbag.fcurves.new(data_path, index=index)
    for frame, value in enumerate(values, 1):
        fcurve.keyframe_points.insert(frame, value)
    return action


def get_property_problems(properties):
    """
    Finds properties that would confuse the user, because they have no name or description or share it with another.
    """
    problems = []
    for attribute in ('name', 'description'):
        used = {}
        for identifier, rna_property in dict(properties.bl_rna.properties.items()).items():
            if rna_property.type == 'POINTER':
                continue
            value = getattr(rna_property, attribute)
            if not value or value in used:
                problems.append((identifier, attribute, value, used.get(value)))
            used[value] = identifier
    return problems


class BlenderTestCase(unittest.TestCase):
    """
    Opens a new copy of a test file for each test.
    """
    blend_file = 'cubes.blend'

    def setUp(self):
        self.folder = Path(tempfile.mkdtemp(prefix='blender_tools_test_'))
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)
        # use a copy, so that the tests can't change anything in the repository
        file_path = self.folder / 'source' / self.blend_file
        file_path.parent.mkdir()
        shutil.copy(TEST_FILES / 'blender_files' / self.blend_file, file_path)
        bpy.ops.wm.open_mainfile(filepath=str(file_path))
