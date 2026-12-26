"""Tests everything in `send2ue` that can be tested without Unreal, by only sending assets to disk."""
import os
import shutil
import sys
import types
import unittest
from unittest import mock

import addon_utils
import bpy

from helpers import PREFIX, TEST_FILES, BlenderTestCase, get_fcurves, get_property_problems, import_addon, \
    key_object

actions = import_addon('send2ue.core.actions')
extension = import_addon('send2ue.core.extension')
features = import_addon('send2ue.core.features')
settings = import_addon('send2ue.core.settings')
utilities = import_addon('send2ue.core.utilities')
validations = import_addon('send2ue.core.validations')
Template = import_addon('send2ue.constants').Template


# what each extension that comes with the add-on has: the default values, methods and operators
INCLUDED_EXTENSIONS = {
    'affixes': (
        {
            'auto_add_asset_name_affixes': False,
            'auto_remove_asset_name_affixes': False,
            'static_mesh_name_affix': 'SM_',
            'material_name_affix': 'M_',
            'texture_name_affix': 'T_',
            'skeletal_mesh_name_affix': 'SK_',
            'animation_sequence_name_affix': 'Anim_'
        },
        ['pre_operation', 'post_operation', 'pre_validations', 'draw_export'],
        ['addassetaffixes', 'removeassetaffixes']
    ),
    'applygroommodifiers': (
        {'apply_groom_mods': False}, ['pre_operation', 'post_operation', 'draw_export'], []
    ),
    'combine_assets': (
        {'combine': 'off'},
        ['pre_operation', 'filter_objects', 'pre_mesh_export', 'pre_groom_export', 'draw_export'],
        []
    ),
    'create_post_import_assets_for_groom': (
        {'binding_asset': True, 'blueprint_with_groom': False},
        ['pre_validations', 'post_import', 'draw_import'],
        []
    ),
    'instance_assets': (
        {'place_in_active_level': False, 'use_mesh_instances': False},
        ['pre_operation', 'post_operation', 'pre_mesh_export', 'post_import', 'draw_import'],
        []
    ),
    'ue2rigify': ({}, ['pre_operation'], []),
    'use_collections_as_folders': ({'use_collections_as_folders': False}, ['pre_import', 'draw_paths'], []),
    'use_immediate_parent_name': (
        {'use_immediate_parent_name': False},
        ['pre_validations', 'pre_mesh_export', 'pre_import', 'draw_paths'],
        []
    )
}


def open_new_file():
    bpy.ops.wm.read_homefile(app_template='')


class Send2UeTestCase(BlenderTestCase):
    def setUp(self):
        super().setUp()
        utilities.setup_project()
        self.properties = bpy.context.scene.send2ue
        # the test files have settings of their own
        self.properties.active_settings_template = Template.DEFAULT
        self.properties.path_mode = 'send_to_disk'
        self.properties.import_grooms = False
        for name in ['mesh', 'animation', 'groom']:
            setattr(self.properties, f'disk_{name}_folder_path', str(self.folder / name))

    @property
    def asset_data(self):
        return list(bpy.context.window_manager.send2ue.asset_data.values())

    def export(self, *names, collection='Export'):
        """
        Moves the objects to the export collection and sends them to disk.
        """
        for name in names:
            self.move(name, collection)
        self.assertEqual(bpy.ops.wm.send2ue(), {'FINISHED'})
        return sorted(
            path.relative_to(self.folder).as_posix() for path in self.folder.rglob('*')
            if path.is_file() and path.relative_to(self.folder).parts[0] in ['mesh', 'animation', 'groom']
        )

    @staticmethod
    def move(name, collection):
        scene_object = bpy.data.objects[name]
        for user_collection in scene_object.users_collection:
            user_collection.objects.unlink(scene_object)
        bpy.data.collections[collection].objects.link(scene_object)
        bpy.context.view_layer.update()

    @staticmethod
    def add_collection(name, parent='Export'):
        collection = bpy.data.collections.new(name)
        bpy.data.collections[parent].children.link(collection)
        return collection

    @staticmethod
    def add_mesh(name, parent=None):
        mesh = bpy.data.meshes.new(f'{name}_data')
        mesh.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
        scene_object = bpy.data.objects.new(name, mesh)
        scene_object.parent = parent
        bpy.data.collections['Export'].objects.link(scene_object)
        return scene_object


class TestExport(Send2UeTestCase):
    def test_static_meshes(self):
        self.assertEqual(self.export('Cube1', 'Cube2'), ['mesh/Cube1.fbx', 'mesh/Cube2.fbx'])

    def test_scene_is_restored(self):
        cube = bpy.data.objects['Cube1']
        self.move('Cube1', 'Export')
        key_object(cube, 'cube_action', [0, 1])
        slot = cube.animation_data.action_slot
        for scene_object in bpy.context.view_layer.objects:
            scene_object.select_set(scene_object.name == 'Cube2')
        bpy.context.view_layer.objects.active = cube
        bpy.context.scene.frame_set(7)

        self.export()

        self.assertEqual([item.name for item in bpy.context.selected_objects], ['Cube2'])
        self.assertEqual(bpy.context.view_layer.objects.active, cube)
        self.assertEqual(bpy.context.scene.frame_current, 7)
        self.assertEqual(cube.animation_data.action.name, 'cube_action')
        self.assertEqual(cube.animation_data.action_slot, slot)

    def test_scene_is_restored_after_an_error(self):
        self.move('Cube1', 'Export')
        bpy.context.scene.frame_set(7)
        with mock.patch.object(import_addon('send2ue.core.export').fbx, 'export', side_effect=RuntimeError('broken')):
            with self.assertRaisesRegex(RuntimeError, 'broken'):
                bpy.ops.wm.send2ue()
        self.assertEqual(bpy.context.scene.frame_current, 7)
        self.assertEqual(self.export(), ['mesh/Cube1.fbx'])

    def test_objects_in_excluded_collections(self):
        self.move('Cube1', 'Export')
        collection = self.add_collection('Hidden')
        self.move('Cube2', 'Hidden')
        bpy.context.view_layer.layer_collection.children['Export'].children['Hidden'].exclude = True
        self.assertEqual(self.export(), ['mesh/Cube1.fbx'])
        self.assertIn('Cube2', collection.objects)

    def test_lods(self):
        for index in [0, 1, 12]:
            self.add_mesh(f'Thing_LOD{index}')
        self.properties.import_lods = True
        self.assertEqual(self.export(), ['mesh/Thing.fbx', 'mesh/Thing_LOD1.fbx', 'mesh/Thing_LOD12.fbx'])
        self.assertEqual(sorted(self.asset_data[0]['lods']), ['1', '12'])

    def test_sockets(self):
        cube = self.add_mesh('Thing')
        socket = bpy.data.objects.new('SOCKET_grip', None)
        socket.parent = cube
        socket.rotation_mode = 'QUATERNION'
        socket.rotation_quaternion = (0.7071068, 0, 0, 0.7071068)
        socket.location = (1, 2, 3)
        bpy.data.collections['Export'].objects.link(socket)
        self.export()
        socket_data = self.asset_data[0]['sockets']['grip']
        self.assertEqual([round(value, 3) for value in socket_data['relative_location']], [100, -200, 300])
        self.assertEqual([round(value, 3) for value in socket_data['relative_rotation']], [0, -90, 0])

    def test_object_collection_override(self):
        self.move('Cube1', 'Export')
        override = bpy.context.window_manager.send2ue.object_collection_override
        override.append(bpy.data.objects['Cube2'])
        self.assertEqual(self.export(), ['mesh/Cube2.fbx'])
        self.assertEqual(override, [])

    def test_packed_textures(self):
        cube = self.add_mesh('Thing')
        # an image that was packed from a file that is gone
        image_path = self.folder / 'color.png'
        original = bpy.data.images.new('original', 4, 4)
        original.file_format = 'PNG'
        original.save(filepath=str(image_path))
        image = bpy.data.images.load(str(image_path))
        image.pack()
        image_path.unlink()
        image.filepath_raw = '//missing/color.png'
        material = bpy.data.materials.new('Paint')
        shader = next(node for node in material.node_tree.nodes if node.type == 'BSDF_PRINCIPLED')
        texture = material.node_tree.nodes.new('ShaderNodeTexImage')
        texture.image = image
        material.node_tree.links.new(texture.outputs['Color'], shader.inputs['Base Color'])
        cube.data.materials.append(material)

        paths = []
        original_export = import_addon('send2ue.core.export').fbx.export

        def export(*args, **kwargs):
            paths.append(image.filepath_raw)
            self.assertTrue(os.path.exists(image.filepath_raw))
            return original_export(*args, **kwargs)

        source_files = sorted((self.folder / 'source').rglob('*'))
        with mock.patch.object(import_addon('send2ue.core.export').fbx, 'export', export):
            self.export()
        self.assertEqual(os.path.basename(paths[0]), 'color.png')
        self.assertIn(b'color.png', (self.folder / 'mesh' / 'Thing.fbx').read_bytes())
        self.assertFalse(os.path.exists(paths[0]))
        self.assertEqual(image.filepath_raw, '//missing/color.png')
        self.assertTrue(image.packed_file)
        self.assertEqual(sorted((self.folder / 'source').rglob('*')), source_files)

    def test_failed_validation(self):
        self.add_mesh('Empty').data.clear_geometry()
        with self.assertRaisesRegex(RuntimeError, 'has no geometry'):
            bpy.ops.wm.send2ue()


class TestExportMannequins(Send2UeTestCase):
    blend_file = 'mannequins.blend'

    def setUp(self):
        super().setUp()
        self.move('male_root', 'Export')
        self.move('SK_Mannequin_LOD0', 'Export')
        self.rig = bpy.data.objects['male_root']

    def test_skeletal_mesh_and_animations(self):
        self.properties.unreal_skeleton_asset_path = ''
        files = [name for name in self.export() if name.endswith('.fbx')]
        names = {track.strips[0].action.name for track in self.rig.animation_data.nla_tracks}
        self.assertEqual(
            files,
            sorted(['mesh/SK_Mannequin_LOD0.fbx', *[f'animation/{name}.fbx' for name in names]])
        )
        self.assertTrue(names)
        for asset_data in self.asset_data:
            if asset_data['_asset_type'] == 'AnimSequence':
                self.assertTrue(asset_data['skeleton_asset_path'].endswith('/SK_Mannequin_LOD0_Skeleton'))

    def test_custom_property_curves(self):
        self.properties.import_meshes = False
        self.properties.unreal_skeleton_asset_path = '/Game/Skeleton'
        for track in list(self.rig.animation_data.nla_tracks):
            self.rig.animation_data.nla_tracks.remove(track)
        self.rig['smile'] = 0.0
        key_object(self.rig, 'talking', [0, 0.5, 1], data_path='["smile"]')
        files = self.export()
        self.assertEqual(files, ['animation/talking.fbx', 'animation/talking_custom_property_fcurves.json'])
        data = utilities.get_custom_property_fcurve_data('talking', self.rig)
        rate = utilities.get_frame_rate()
        self.assertEqual([round(key[0] * rate, 4) for key in data['smile']], [0, 1, 2])
        self.assertEqual([key[1] for key in data['smile']], [0, 0.5, 1])

    def test_import_from_unreal(self):
        # this file is made by Unreal
        path = str(TEST_FILES / 'fbx_files' / 'ThirdPersonRun.FBX')
        existing_actions = set(bpy.data.actions)
        self.assertEqual(bpy.ops.wm.import_asset(filepath=path), {'FINISHED'})
        new_actions = set(bpy.data.actions) - existing_actions
        self.assertTrue(new_actions)
        for action in new_actions:
            for fcurve in get_fcurves(action):
                self.assertNotEqual(fcurve.data_path, 'scale')
                for point in fcurve.keyframe_points:
                    self.assertEqual(point.co[0], round(point.co[0]))

    def test_import_from_unreal_keeps_the_origin(self):
        open_new_file()
        bpy.ops.wm.import_asset(filepath=str(TEST_FILES / 'fbx_files' / 'ThirdPersonRun.FBX'))
        for name in ['root', 'SK_Mannequin_LodGroup', *[f'SK_Mannequin_LOD{index}' for index in range(4)]]:
            with self.subTest(name=name):
                scene_object = bpy.data.objects[name]
                self.assertEqual([round(value, 3) for value in scene_object.location], [0, 0, 0])
                self.assertEqual([round(value, 3) for value in scene_object.rotation_euler], [0, 0, 0])
                self.assertEqual([round(value, 3) for value in scene_object.scale], [1, 1, 1])


class TestAnimationData(BlenderTestCase):
    def test_stash_keeps_other_strips(self):
        cube = bpy.data.objects['Cube1']
        walk = key_object(cube, 'walk', [0, 1, 2])
        run = key_object(cube, 'run', [0, 1, 2])
        track = cube.animation_data.nla_tracks.new()
        actions.new_strip(cube, track, walk, start=1)
        actions.new_strip(cube, track, run, start=10)

        utilities.stash_animation_data(cube)
        utilities.stash_animation_data(cube)
        self.assertEqual(sorted(utilities.get_action_names(cube)), ['run', 'walk'])
        for nla_track in cube.animation_data.nla_tracks:
            for strip in nla_track.strips:
                self.assertIsNotNone(strip.action_slot)

    def test_slots(self):
        first, second = bpy.data.objects['Cube1'], bpy.data.objects['Cube2']
        action = key_object(first, 'shared', [0, 1])
        slot = action.slots.new('OBJECT', second.name)
        channelbag = action.layers[0].strips[0].channelbag(slot, ensure=True)
        channelbag.fcurves.new('location', index=2).keyframe_points.insert(1, 5)
        channelbag.fcurves.new('scale', index=0).keyframe_points.insert(1, 5)

        actions.assign_action(second, action)
        self.assertEqual(second.animation_data.action_slot, slot)
        self.assertEqual(len(actions.get_fcurves(action)), 3)
        self.assertEqual(len(actions.get_fcurves(action, slot)), 2)
        self.assertEqual(actions.remove_fcurves(action, lambda fcurve: fcurve.data_path == 'scale', slot), 1)
        self.assertEqual(len(actions.get_fcurves(action)), 2)
        actions.assign_action(second, None)
        self.assertIsNone(second.animation_data.action)


class TestExtensions(Send2UeTestCase):
    def setUp(self):
        super().setUp()
        self.addCleanup(self.set_extension_folders, [])

    @staticmethod
    def set_extension_folders(folders):
        preferences = bpy.context.preferences.addons[f'{PREFIX}send2ue'].preferences
        preferences.extension_folder_list.clear()
        for folder in folders:
            preferences.extension_folder_list.add().folder_path = str(folder)
        return bpy.ops.send2ue.reload_extensions()

    def test_included_extensions(self):
        for _ in range(2):
            for name, (values, methods, operators) in INCLUDED_EXTENSIONS.items():
                with self.subTest(name=name):
                    properties = getattr(bpy.context.scene.send2ue.extensions, name)
                    for identifier, value in values.items():
                        self.assertEqual(properties.bl_rna.properties[identifier].default, value, identifier)
                    for method in methods:
                        self.assertTrue(callable(getattr(properties, method, None)), method)
                    for operator in operators:
                        self.assertIn(f'extensions_{name}_{operator}', dir(bpy.ops.send2ue))
            # they are still there in the next file
            open_new_file()

    def test_example_extension(self):
        extension_folder = self.folder / 'extensions'
        shutil.copytree(TEST_FILES / 'send2ue_extensions', extension_folder)
        (extension_folder / 'broken.py').write_text('import does_not_exist')
        self.assertEqual(self.set_extension_folders([extension_folder]), {'FINISHED'})
        properties = bpy.context.scene.send2ue
        self.assertEqual(properties.extensions.example.hello_property, 'Hello world')
        properties.extensions.example.use_example_extension = True
        shutil.rmtree(extension_folder)

        files = self.export('Cube1')
        self.assertEqual(files, ['mesh/Cube1_added_this.fbx'])
        self.assertEqual(properties.unreal_mesh_folder_path, '/Game/example_extension/test/')

        self.set_extension_folders([])
        self.assertFalse(hasattr(bpy.context.scene.send2ue.extensions, 'example'))
        self.assertTrue(hasattr(bpy.context.scene.send2ue.extensions, 'affixes'))

    def test_public_modules_follow_the_extension_rules(self):
        if not PREFIX:
            self.skipTest('Only relevant for an installed extension.')
        # Blender blocks extensions that add top level modules, or add their folder to the python path
        extension_folder = os.path.dirname(import_addon('send2ue').__file__)
        for name, module in list(sys.modules.items()):
            if '.' not in name:
                file_path = getattr(module, '__file__', None) or ''
                self.assertFalse(file_path.startswith(extension_folder), name)
        for path in sys.path:
            self.assertFalse(path.startswith(os.path.dirname(extension_folder)), path)

        import send2ue.core.utilities
        self.assertIs(send2ue.core.utilities.get_asset_name, utilities.get_asset_name)

    def test_affixes(self):
        affixes = self.properties.extensions.affixes
        affixes.auto_add_asset_name_affixes = True
        affixes.auto_remove_asset_name_affixes = True
        self.properties.validate_object_names = False

        cube = self.add_mesh('Thing.001')
        collision = self.add_mesh('UCX_Thing.001_01')
        image_path = self.folder / 'source' / 'color.png'
        image = bpy.data.images.new('color.png', 4, 4)
        image.filepath_raw = str(image_path)
        image.file_format = 'PNG'
        image.save()
        image.source = 'FILE'
        material = bpy.data.materials.new('Paint')
        material.node_tree.nodes.new('ShaderNodeTexImage').image = image
        cube.data.materials.append(material)
        cube.data.materials.append(None)
        self.assertEqual(utilities.get_from_collection('MESH'), [cube])

        exported_names = []
        original_export = import_addon('send2ue.core.export').fbx.export

        def export(*args, **kwargs):
            exported_names.extend(item.name for item in bpy.context.selected_objects)
            exported_names.append(os.path.basename(image.filepath))
            return original_export(*args, **kwargs)

        with mock.patch.object(import_addon('send2ue.core.export').fbx, 'export', export):
            files = self.export()
        self.assertIn('mesh/SM_Thing_001.fbx', files)
        self.assertEqual(sorted(exported_names), ['SM_Thing.001', 'T_color.png', 'UCX_SM_Thing.001_01'])
        # everything has its own name again
        self.assertEqual([cube.name, material.name, image.name], ['Thing.001', 'Paint', 'color.png'])
        self.assertEqual(collision.name, 'UCX_Thing.001_01')
        self.assertEqual(os.path.normpath(bpy.path.abspath(image.filepath)), str(image_path))

        bpy.ops.send2ue.extensions_affixes_addassetaffixes()
        bpy.ops.send2ue.extensions_affixes_addassetaffixes()
        self.assertEqual(cube.name, 'SM_Thing.001')

    def test_invalid_affix(self):
        self.properties.extensions.affixes.static_mesh_name_affix = 'SM'
        with self.assertRaisesRegex(RuntimeError, 'does not start or end with an underscore'):
            self.export('Cube1')

    def test_combine_child_meshes(self):
        empty = bpy.data.objects.new('My Chair', None)
        bpy.data.collections['Export'].objects.link(empty)
        for name in ['Seat', 'Leg']:
            self.add_mesh(name, parent=empty)
        self.add_mesh('UCX_Seat')
        outside = self.add_mesh('Outside', parent=empty)
        self.move('Outside', self.add_collection('Other').name)
        bpy.data.collections['Export'].children.unlink(bpy.data.collections['Other'])
        self.properties.extensions.combine_assets.combine = 'child_meshes'

        exported_names = []

        def export(*args, **kwargs):
            exported_names.extend(item.name for item in bpy.context.selected_objects)

        with mock.patch.object(import_addon('send2ue.core.export').fbx, 'export', export):
            self.export()
        self.assertEqual(sorted(exported_names), ['Leg', 'Seat', 'UCX_Seat'])
        self.assertEqual([data['asset_path'].split('/')[-1] for data in self.asset_data], ['My_Chair'])
        self.assertEqual(outside.parent, empty)

    def test_instances_in_collections(self):
        for collection in ['First', 'Second']:
            self.add_collection(collection)
        cube = bpy.data.objects['Cube1']
        cube.data.name = 'shared mesh'
        linked = cube.copy()
        linked.name = 'Other'
        bpy.data.collections['Second'].objects.link(linked)
        self.move('Cube1', 'First')
        extensions = self.properties.extensions
        extensions.use_collections_as_folders.use_collections_as_folders = True
        extensions.instance_assets.place_in_active_level = True
        extensions.instance_assets.use_mesh_instances = True

        self.assertEqual(self.export(), ['mesh/First/shared_mesh.fbx'])
        self.assertEqual([data['skip'] for data in self.asset_data], [False, True])

        # run what happens during the import
        calls = []
        module = sys.modules[type(extensions.instance_assets).post_import.__module__]
        remote = mock.Mock()
        remote.instance_asset = lambda *args: calls.append(args)
        linked.rotation_euler = (0, 0, 0)
        linked.parent = bpy.data.objects.new('Turned', None)
        linked.parent.rotation_euler = (0, 0, 1.5707964)
        linked.parent.parent = bpy.data.objects.new('Top', None)
        bpy.context.scene.collection.objects.link(linked.parent)
        linked.parent = bpy.data.objects.new('Not An Empty', bpy.data.meshes.new('mesh'))
        linked.parent.rotation_euler = (0, 0, 1.5707964)
        bpy.context.scene.collection.objects.link(linked.parent)
        bpy.context.view_layer.update()
        with mock.patch.object(module, 'make_remote', return_value=remote):
            for asset_id in bpy.context.window_manager.send2ue.asset_data:
                bpy.context.window_manager.send2ue.asset_id = asset_id
                extension.run_extension_tasks('pre_import')
                extension.run_extension_tasks('post_import')
        self.assertEqual(len({call[0] for call in calls}), 1)
        self.assertTrue(calls[0][0].endswith('/First/shared_mesh'))
        self.assertEqual([call[4] for call in calls], ['Cube1', 'Other'])
        self.assertEqual([round(value) for value in calls[1][2]], [0, -90, 0])

    def test_use_immediate_parent_name(self):
        self.properties.extensions.use_immediate_parent_name.use_immediate_parent_name = True
        self.add_collection('Furniture')
        self.move('Cube1', 'Furniture')
        self.move('Cube2', 'Export')
        self.assertEqual(self.export(), ['mesh/Cube2.fbx', 'mesh/Furniture.fbx'])


class TestGrooms(Send2UeTestCase):
    def test_hair(self):
        names = [item.name for item in bpy.data.objects if item.type == 'CURVES' and item.data.surface]
        self.assertTrue(names, 'The test file has no hair curves.')
        name = names[0]
        self.move(bpy.data.objects[name].data.surface.name, 'Export')
        self.properties.import_grooms = True
        self.properties.extensions.applygroommodifiers.apply_groom_mods = True
        hair = bpy.data.objects[name]
        hair.modifiers.new('Extra', 'NODES')
        modifiers = [modifier.name for modifier in hair.modifiers]
        surface_modifiers = [modifier.name for modifier in hair.data.surface.modifiers]

        files = self.export(name)
        self.assertIn(f'groom/{utilities.get_asset_name(name, self.properties)}.abc', files)
        for file_name in files:
            self.assertGreater((self.folder / file_name).stat().st_size, 1000, file_name)
        self.assertIs(bpy.data.objects[name], hair)
        self.assertEqual([modifier.name for modifier in hair.modifiers], modifiers)
        self.assertEqual([modifier.name for modifier in hair.data.surface.modifiers], surface_modifiers)
        self.assertFalse([item.name for item in bpy.data.objects if 'original' in item.name])


class TestTemplates(Send2UeTestCase):
    def test_templates(self):
        self.properties.unreal_mesh_folder_path = '/Game/from_template/'
        path = self.folder / 'my_template.json'
        bpy.ops.send2ue.save_template(filepath=str(path))
        bpy.ops.send2ue.load_template(filepath=str(path))
        (self.folder / 'broken.json').write_text('{')
        settings.load_template(str(self.folder / 'broken.json'))
        self.addCleanup(os.remove, settings.get_template_path('broken.json'))

        names = [item[0] for item in settings.populate_settings_template_dropdown()]
        self.assertEqual(names[0], Template.DEFAULT)
        self.assertIn('my_template.json', names)
        self.assertNotIn('broken.json', names)

        self.properties.active_settings_template = Template.DEFAULT
        self.properties.unreal_mesh_folder_path = '/Game/other/'
        self.properties.active_settings_template = 'my_template.json'
        self.assertEqual(self.properties.unreal_mesh_folder_path, '/Game/from_template/')
        self.assertTrue(bpy.context.window_manager.send2ue.path_validation)

        bpy.ops.send2ue.remove_template()
        self.assertEqual(self.properties.active_settings_template, Template.DEFAULT)
        self.assertFalse(os.path.exists(settings.get_template_path('my_template.json')))

    def test_values_of_a_shared_template(self):
        self.addCleanup(os.remove, settings.get_template_path('template_1.json'))
        bpy.ops.send2ue.load_template(filepath=str(TEST_FILES / 'send2ue_templates' / 'template_1.json'))
        for template, validate, lods, smoothing, normals in [
            ('template_1.json', True, True, 'OFF', 'unreal.FBXNormalGenerationMethod.BUILT_IN'),
            (Template.DEFAULT, False, False, 'FACE', 'unreal.FBXNormalGenerationMethod.MIKK_T_SPACE')
        ]:
            with self.subTest(template=template):
                self.properties.active_settings_template = template
                self.assertEqual(self.properties.validate_materials, validate)
                self.assertEqual(self.properties.validate_textures, validate)
                self.assertEqual(self.properties.import_lods, lods)
                self.assertEqual(self.properties.blender.export_method.fbx.geometry.mesh_smooth_type, smoothing)
                import_data = self.properties.unreal.import_method.fbx.skeletal_mesh_import_data
                self.assertEqual(import_data.normal_generation_method, normals)

    def test_folder_is_not_temporary(self):
        self.assertNotIn(os.path.join('blender', 'send2ue'), settings.get_template_folder())
        self.assertNotIn(os.path.dirname(import_addon('send2ue').__file__), settings.get_template_folder())


class TestFiles(Send2UeTestCase):
    def test_settings_are_saved_in_the_file(self):
        def get_values():
            properties = bpy.context.scene.send2ue
            return [
                properties.validate_textures,
                properties.export_custom_property_fcurves,
                properties.extensions.use_collections_as_folders.use_collections_as_folders,
                properties.extensions.combine_assets.combine
            ]

        open_new_file()
        self.assertEqual(get_values(), [False, True, False, 'off'])
        properties = bpy.context.scene.send2ue
        properties.validate_textures = True
        properties.export_custom_property_fcurves = False
        properties.extensions.use_collections_as_folders.use_collections_as_folders = True
        properties.extensions.combine_assets.combine = 'child_meshes'
        path = str(self.folder / 'saved.blend')
        bpy.ops.wm.save_as_mainfile(filepath=path)

        open_new_file()
        self.assertEqual(get_values(), [False, True, False, 'off'])
        bpy.ops.wm.open_mainfile(filepath=path)
        self.assertEqual(get_values(), [True, False, True, 'child_meshes'])

    def test_automatic_collections(self):
        preferences = bpy.context.preferences.addons[f'{PREFIX}send2ue'].preferences
        self.addCleanup(setattr, preferences, 'automatically_create_collections', True)
        for option in [True, False]:
            preferences.automatically_create_collections = option
            open_new_file()
            utilities.setup_project()
            self.assertEqual('Export' in bpy.data.collections, option)


class TestNames(Send2UeTestCase):
    def test_lods(self):
        self.properties.import_lods = True
        for name, index, first_name, asset_name in [
            ('Cube', 0, 'Cube', 'Cube'),
            ('Cube_LOD3', 3, 'Cube_LOD0', 'Cube'),
            ('Cube_LOD12', 12, 'Cube_LOD0', 'Cube'),
            ('Cube_lod2_mesh', 2, 'Cube_lod0_mesh', 'Cube'),
            (' Cube 1_lod2_mesh ', 2, ' Cube 1_lod0_mesh ', 'Cube_1')
        ]:
            with self.subTest(name=name):
                self.assertEqual(utilities.get_lod_index(name, self.properties), index)
                self.assertEqual(utilities.get_lod0_name(name, self.properties), first_name)
                self.assertEqual(utilities.get_asset_name(name, self.properties), asset_name)
        self.assertEqual(utilities.get_asset_name('Cube 1_LOD2', self.properties, lod=True), 'Cube_1_LOD2')
        self.properties.import_lods = False
        self.assertEqual(utilities.get_asset_name('Cube 1_LOD2', self.properties), 'Cube_1_LOD2')

    def test_collisions(self):
        self.properties.import_lods = True
        for name, expected in [
            ('UBX_Cube', True),
            ('UCX_Cube_01', True),
            ('UBX_Cube_lod2_1', True),
            ('UBX_Cube_LOD12_1', True),
            ('UBX_OtherCube_lod2_1', False)
        ]:
            with self.subTest(name=name):
                self.assertEqual(utilities.is_collision_of('Cube', name, self.properties), expected)


class TestValidations(Send2UeTestCase):
    def test_frame_rate(self):
        render = bpy.context.scene.render
        manager = validations.ValidationManager(self.properties)
        for option, fps, fps_base, valid in [
            ('29.97', 30, 1.001, True),
            ('30', 30, 1.001, False),
            ('23.98', 24, 1.001, True),
            ('24', 24, 1, True),
            ('off', 17, 1, True)
        ]:
            self.properties.validate_time_units = option
            render.fps, render.fps_base = fps, fps_base
            if valid:
                self.assertTrue(manager.validate_scene_frame_rate(), option)
            else:
                with self.assertRaises(RuntimeError):
                    manager.validate_scene_frame_rate()

    def test_missing_material_and_image(self):
        cube = self.add_mesh('Thing')
        material = bpy.data.materials.new('Paint')
        material.node_tree.nodes.new('ShaderNodeTexImage')
        cube.data.materials.append(material)
        cube.data.materials.append(None)
        self.properties.validate_textures = True
        self.assertTrue(validations.ValidationManager(self.properties).validate_texture_references())


class TestFeatures(BlenderTestCase):
    def test_versions(self):
        for feature in features.get_features():
            self.assertEqual(
                features.is_supported(feature.identifier),
                bpy.app.version[:2] >= feature.version,
                feature.identifier
            )

    def test_turning_off(self):
        preferences = bpy.context.preferences.addons[f'{PREFIX}send2ue'].preferences
        supported = bpy.app.version >= (5, 2, 0)
        self.assertEqual(features.is_enabled('ui_link'), supported)
        self.assertEqual(features.get_icon('ERROR'), 'STATUS_ERROR' if supported else 'ERROR')
        with mock.patch.dict(os.environ, {features.DISABLED_FEATURES_VARIABLE: 'other, ui_link'}):
            self.assertFalse(features.is_enabled('ui_link'))
            self.assertEqual(features.is_enabled('ui_status_icons'), supported)
        preferences.use_newer_blender_features = False
        try:
            self.assertFalse(features.is_enabled('ui_link'))
            self.assertEqual(features.get_icon('WARNING'), 'ERROR')
        finally:
            preferences.use_newer_blender_features = True


class TestInterface(BlenderTestCase):
    def test_property_texts(self):
        self.assertEqual(get_property_problems(bpy.context.scene.send2ue), [])

    def test_progress(self):
        operators = import_addon('send2ue.operators')
        operator = mock.Mock(state={'description': ''})
        context = mock.Mock()
        operators.Send2Ue.show_progress(operator, context)
        draw = context.workspace.status_text_set.call_args.args[0]
        # Blender can't draw with a method, and only shows this in the console
        self.assertIsInstance(draw, types.FunctionType)

        operator.state['description'] = 'Exporting "Cube"'
        context.window_manager.send2ue.progress = 50
        header = mock.Mock()
        draw(header, context)
        header.layout.row().progress.assert_called_once_with(factor=0.5, text='50%')
        header.layout.row().label.assert_any_call(text='Exporting "Cube"')


class TestRegistration(BlenderTestCase):
    def test_disable_and_enable(self):
        name = f'{PREFIX}send2ue'
        for _ in range(2):
            addon_utils.disable(name)
            self.assertFalse(hasattr(bpy.types.Scene, 'send2ue'))
            self.assertFalse(hasattr(bpy.types, 'VIEW3D_PT_send2ue'))
            self.assertFalse(
                [name for name in dir(bpy.types) if 'send2ue' in name.lower() and '_OT_' in name]
            )
            self.assertIsNotNone(addon_utils.enable(name))
            self.assertTrue(hasattr(bpy.context.scene, 'send2ue'))


if __name__ == '__main__':
    unittest.main()
