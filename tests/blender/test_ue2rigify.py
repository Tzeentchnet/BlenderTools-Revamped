import json
import unittest
import zipfile
from pathlib import Path

import bpy
from helpers import BlenderTestCase, get_fcurves, get_property_problems, import_addon

RUN = 'third_person_run_01'
WALK = 'third_person_walk_01'
TEMPLATES = [
    'male_mannequin_UE4', 'female_mannequin_UE4', 'male_mannequin_UE5', 'female_mannequin_UE5', 'metahuman',
    'uefn_mannequin'
]
# in meters. The bones of the control rig are not at exactly the same place as the ones of the character
TOLERANCE = 0.001


class Ue2RigifyTestCase(BlenderTestCase):
    blend_file = 'mannequins.blend'
    source_rig_name = 'male_root'

    def setUp(self):
        super().setUp()
        self.templates = import_addon('ue2rigify.core.templates')
        self.utilities = import_addon('ue2rigify.core.utilities')
        self.nodes = import_addon('ue2rigify.core.nodes')

        # keep the templates of the tests apart
        package = import_addon('ue2rigify').__package__
        self.preferences = bpy.context.preferences.addons[package].preferences
        self.preferences.custom_rig_template_path = str(self.folder / 'templates')
        self.addCleanup(setattr, self.preferences, 'custom_rig_template_path', '')

        self.properties = bpy.context.scene.ue2rigify
        # the test file was saved with other settings
        self.properties.mirror_constraints = True
        self.properties.left_x_mirror_token = '_l'
        self.properties.right_x_mirror_token = '_r'
        self.properties.source_rig = bpy.data.objects[self.source_rig_name]

    @property
    def source_rig(self):
        return bpy.data.objects[self.source_rig_name]

    @property
    def control_rig(self):
        return bpy.data.objects.get('rig')

    def set_mode(self, mode, template=None):
        if template:
            self.properties.selected_rig_template = template
        self.properties.selected_mode = mode
        self.assertEqual(self.properties.previous_mode, mode)
        self.assertEqual(self.properties.selected_mode, mode)

    def set_action(self, rig, name):
        """
        Plays a single action.
        """
        actions = import_addon('ue2rigify.core.actions')
        rig.animation_data.use_nla = False
        actions.assign_action(rig, bpy.data.actions[name])
        self.assertTrue(rig.animation_data.action_slot)

    def get_locations(self, action_name, bone_names, frames=(2, 7, 12)):
        """
        Gets the world space matrices of the bones of the source rig, no matter which rig drives it.
        """
        source_rig = self.source_rig
        source_rig.hide_set(False)
        if self.control_rig:
            self.set_action(self.control_rig, action_name)
        else:
            self.set_action(source_rig, action_name)

        locations = {}
        for frame in frames:
            bpy.context.scene.frame_set(frame)
            for bone_name in bone_names:
                bone = source_rig.pose.bones[bone_name]
                locations[frame, bone_name] = (source_rig.matrix_world @ bone.matrix).copy()
        return locations

    def assert_locations(self, first, second, tolerance=TOLERANCE):
        for key, matrix in first.items():
            distance = (matrix.translation - second[key].translation).length
            self.assertLess(distance * bpy.context.scene.unit_settings.scale_length, tolerance, key)


class TestModes(Ue2RigifyTestCase):
    def test_all_modes(self):
        for rig_name, template, modes in [
            ('male_root', 'male_mannequin_UE4', ['SOURCE', 'FK_TO_SOURCE', 'SOURCE_TO_DEFORM', 'CONTROL', 'METARIG']),
            ('female_root', 'female_mannequin_UE4', ['FK_TO_SOURCE', 'SOURCE_TO_DEFORM', 'SOURCE', 'METARIG', 'CONTROL'])
        ]:
            self.properties.source_rig = bpy.data.objects[rig_name]
            self.assertEqual(self.properties.previous_mode, 'SOURCE')
            self.properties.selected_rig_template = template
            for mode in modes:
                with self.subTest(rig=rig_name, mode=mode):
                    self.set_mode(mode)
                    self.assertEqual(bool(self.control_rig), mode not in ['SOURCE', 'METARIG'])
                    self.assertEqual('metarig' in bpy.data.objects, mode == 'METARIG')
                    self.assertEqual(bool(self.nodes.get_node_tree()), mode in ['FK_TO_SOURCE', 'SOURCE_TO_DEFORM'])

    def test_nothing_is_left_behind(self):
        rig = self.source_rig
        rig.location = (10, 20, 30)
        rig.rotation_euler = (0, 0, 1)
        rig.show_in_front = True
        rig.pose.bones['hand_l'].custom_shape = bpy.data.objects['SK_Mannequin_LOD0']
        bpy.context.scene.tool_settings.snap_elements = {'EDGE', 'FACE'}
        bpy.context.scene.frame_set(5)
        hidden = {child.name: child.hide_get() for child in rig.children}
        matrix = rig.matrix_world.copy()
        names = set(bpy.data.objects.keys())
        collections = set(bpy.data.collections.keys())

        for mode in ['METARIG', 'FK_TO_SOURCE', 'SOURCE_TO_DEFORM', 'CONTROL']:
            with self.subTest(mode=mode):
                self.set_mode(mode)
                self.set_mode('SOURCE')
                bpy.context.view_layer.update()
                self.assertEqual(set(bpy.data.objects.keys()), names)
                self.assertEqual(set(bpy.data.collections.keys()), collections)
                self.assertNotIn('metarig.py', bpy.data.texts)
                self.assertEqual(rig.matrix_world, matrix)
                self.assertEqual(rig.pose.bones['hand_l'].custom_shape.name, 'SK_Mannequin_LOD0')
                self.assertIsNone(rig.pose.bones['hand_r'].custom_shape)
                self.assertEqual(rig.pose.bones['hand_r'].color.palette, 'DEFAULT')
                self.assertTrue(rig.show_in_front)
                self.assertFalse([bone.name for bone in rig.pose.bones if bone.constraints])
                self.assertFalse(rig.constraints)
                self.assertEqual({child.name: child.hide_get() for child in rig.children}, hidden)
                self.assertEqual(bpy.context.scene.tool_settings.snap_elements, {'EDGE', 'FACE'})
                self.assertEqual(bpy.context.scene.frame_current, 5)
                self.assertEqual(bpy.context.mode, 'OBJECT')
        # only looking at the modes doesn't make copies of the template, except for the metarig that is encoded again
        self.assertEqual(
            [path.name for path in (self.folder / 'templates').rglob('*_metadata.json')],
            []
        )

    def test_validation(self):
        for setup, cleanup in [
            (lambda: setattr(self.source_rig, 'scale', (2, 2, 2)), lambda: setattr(self.source_rig, 'scale', (1, 1, 1))),
            (lambda: setattr(self.source_rig, 'hide_viewport', True),
             lambda: setattr(self.source_rig, 'hide_viewport', False)),
            (lambda: setattr(self.source_rig, 'name', 'rig'),
             lambda: setattr(bpy.data.objects['rig'], 'name', self.source_rig_name)),
            (lambda: setattr(self.properties, 'source_rig', None),
             lambda: setattr(self.properties, 'source_rig', self.source_rig))
        ]:
            setup()
            self.properties.selected_mode = 'CONTROL'
            self.assertEqual(self.properties.selected_mode, 'SOURCE')
            self.assertEqual(self.properties.previous_mode, 'SOURCE')
            cleanup()
        self.set_mode('CONTROL')

    def test_objects_of_the_user_are_kept(self):
        for name in ['rig', 'metarig']:
            scene_object = bpy.data.objects.new(name, bpy.data.armatures.new(name))
            bpy.context.scene.collection.objects.link(scene_object)
            for mode in ['METARIG', 'CONTROL', 'SOURCE']:
                self.properties.selected_mode = mode
                self.assertEqual(self.properties.previous_mode, 'SOURCE')
            self.assertIn(name, bpy.data.objects)
            bpy.data.objects.remove(bpy.data.objects[name])

    def test_rigify_error(self):
        self.set_mode('METARIG')
        metarig = bpy.data.objects['metarig']
        # an arm needs more than one bone
        bone = next(bone for bone in metarig.pose.bones if not bone.children and not bone.rigify_type)
        bone_name = bone.name
        bone.rigify_type = 'limbs.arm'
        self.set_mode('SOURCE')
        modes = import_addon('ue2rigify.core.modes')
        with self.assertRaises(self.utilities.RigError) as context:
            with modes.ignore_property_changes():
                self.properties.selected_mode = 'CONTROL'
            modes.switch_modes(self.properties)
        self.assertTrue(context.exception.message)
        self.assertNotIn('Traceback', context.exception.message)
        self.assertEqual(context.exception.bone_name, bone_name)
        self.assertEqual(self.properties.selected_mode, 'SOURCE')
        self.assertNotIn('metarig', bpy.data.objects)
        self.assertIsNone(self.control_rig)

    def test_changing_the_source_rig_leaves_the_mode(self):
        self.set_mode('CONTROL')
        self.properties.source_rig = bpy.data.objects['female_root']
        self.assertEqual(self.properties.previous_mode, 'SOURCE')
        self.assertIsNone(self.control_rig)
        self.assertFalse([bone.name for bone in self.source_rig.pose.bones if bone.constraints])

    def test_reloading_the_file(self):
        before = self.get_locations(RUN, ['pelvis', 'calf_r', 'hand_l'])
        self.set_mode('CONTROL')
        file_path = str(self.folder / 'control.blend')
        bpy.ops.wm.save_as_mainfile(filepath=file_path)
        bpy.ops.wm.open_mainfile(filepath=file_path)
        self.properties = bpy.context.scene.ue2rigify
        self.assertEqual(self.properties.selected_mode, 'CONTROL')
        self.assert_locations(before, self.get_locations(RUN, ['pelvis', 'calf_r', 'hand_l']))
        bpy.ops.ue2rigify.bake_from_rig_to_rig()
        self.assertEqual(self.properties.previous_mode, 'SOURCE')
        self.assert_locations(before, self.get_locations(RUN, ['pelvis', 'calf_r', 'hand_l']))


class TestBaking(Ue2RigifyTestCase):
    bones = ['pelvis', 'spine_02', 'calf_r', 'calf_l', 'foot_l', 'hand_l', 'lowerarm_r', 'head']

    def run_baking_test(self, template, actions=(RUN, WALK), tolerance=TOLERANCE):
        self.properties.selected_rig_template = template
        self.properties.overwrite_control_animations = True
        before = {name: self.get_locations(name, self.bones) for name in actions}
        self.source_rig.animation_data.use_nla = True
        for _ in range(2):
            self.set_mode('CONTROL')
            for name in actions:
                with self.subTest(rig=self.source_rig_name, action=name, step='control'):
                    self.assert_locations(before[name], self.get_locations(name, self.bones), tolerance)
            bpy.ops.ue2rigify.bake_from_rig_to_rig()
            self.assertEqual(self.properties.previous_mode, 'SOURCE')
            self.assertFalse([action.name for action in bpy.data.actions if action.name.startswith('SOURCE_')])
            for name in actions:
                with self.subTest(rig=self.source_rig_name, action=name, step='bake'):
                    self.assert_locations(before[name], self.get_locations(name, self.bones), tolerance)

    def test_baking(self):
        self.run_baking_test('male_mannequin_UE4')

    def test_ik(self):
        self.set_mode('CONTROL')
        control_rig = self.control_rig
        for bone_name in ['upper_arm_parent.L', 'thigh_parent.L']:
            control_rig.pose.bones[bone_name]['IK_FK'] = 0.0
        control_rig.pose.bones['hand_ik.L'].location.x += 0.05
        control = self.get_locations(RUN, self.bones)
        bpy.ops.ue2rigify.bake_from_rig_to_rig()
        # IK stretches the limbs, which can't be stored exactly in the scale of the bones
        self.assert_locations(control, self.get_locations(RUN, self.bones), tolerance=0.01)

    def test_moved_rig(self):
        # the action moves the object, and doesn't start at the origin
        rig = self.source_rig
        actions = import_addon('ue2rigify.core.actions')
        action = bpy.data.actions[RUN]
        channelbag = actions.get_channelbags(action)[0]
        fcurve = channelbag.fcurves.find('location', index=0)
        if not fcurve:
            fcurve = channelbag.fcurves.new('location', index=0)
        fcurve.keyframe_points.clear()
        for frame in range(0, 20):
            fcurve.keyframe_points.insert(frame, 100 + frame)
        fcurve.update()
        rig.location.y = 50
        self.run_baking_test('male_mannequin_UE4')

    def test_existing_animation_is_kept(self):
        self.set_mode('CONTROL')
        action = bpy.data.actions[RUN]
        fcurve = next(
            fcurve for fcurve in get_fcurves(action)
            if fcurve.data_path == 'pose.bones["upper_arm_fk.L"].rotation_quaternion' and fcurve.array_index == 1
        )
        fcurve.keyframe_points[0].co[1] = 0.123
        self.set_mode('SOURCE')
        self.assertTrue(action.use_fake_user)
        self.assertIn(f'SOURCE_{RUN}', bpy.data.actions)

        # the action of the control rig isn't baked again, but it still gets its strip
        self.set_mode('CONTROL')
        self.assertAlmostEqual(fcurve.keyframe_points[0].co[1], 0.123, places=5)
        strips = {strip.action.name for _, strip in self.utilities.get_strips(self.control_rig)}
        self.assertEqual(strips, {RUN, WALK})
        self.set_mode('SOURCE')

        self.properties.overwrite_control_animations = True
        self.set_mode('CONTROL')
        action = bpy.data.actions[RUN]
        value = next(
            fcurve.keyframe_points[0].co[1] for fcurve in get_fcurves(action)
            if fcurve.data_path == 'pose.bones["upper_arm_fk.L"].rotation_quaternion' and fcurve.array_index == 1
        )
        self.assertNotAlmostEqual(value, 0.123, places=3)

    def test_custom_property_curves_are_kept(self):
        def get_custom_curves():
            return sorted(
                fcurve.data_path for fcurve in get_fcurves(bpy.data.actions[WALK]) if fcurve.data_path.startswith('["')
            )

        curves = get_custom_curves()
        self.assertTrue(curves)
        self.set_mode('CONTROL')
        bpy.ops.ue2rigify.bake_from_rig_to_rig()
        self.assertEqual(get_custom_curves(), curves)

    def test_strips(self):
        before = self.utilities.get_strip_attributes(self.source_rig)
        self.set_mode('CONTROL')
        control = self.utilities.get_strip_attributes(self.control_rig)
        self.assertEqual(set(control), {RUN, WALK})
        for name in control:
            self.assertEqual(control[name]['frame_start'], before[name]['frame_start'])
            self.assertAlmostEqual(control[name]['frame_end'], before[name]['frame_end'], places=3)
            self.assertEqual(control[name]['mute'], before[name]['mute'])

        # an action that was made on the control rig
        actions = import_addon('ue2rigify.core.actions')
        action = bpy.data.actions.new('wave')
        actions.assign_action(self.control_rig, action, action.slots.new('OBJECT', 'rig'))
        self.control_rig.pose.bones['upper_arm_fk.L'].keyframe_insert('location', frame=1)
        self.control_rig.pose.bones['upper_arm_fk.L'].keyframe_insert('location', frame=10)
        bpy.ops.ue2rigify.sync_rig_actions()
        strips = self.utilities.get_strip_attributes(self.source_rig)
        self.assertEqual(set(strips), {f'SOURCE_{RUN}', f'SOURCE_{WALK}', 'SOURCE_wave'})
        self.assertTrue(all(strip.action_slot for _, strip in self.utilities.get_strips(self.source_rig)))

        bpy.ops.ue2rigify.bake_from_rig_to_rig()
        self.assertEqual(set(self.utilities.get_strip_attributes(self.source_rig)), {RUN, WALK, 'wave'})
        self.assertTrue(get_fcurves(bpy.data.actions['wave']))


class TestBakingFemale(TestBaking):
    source_rig_name = 'female_root'

    # these don't depend on the character
    test_ik = test_moved_rig = test_existing_animation_is_kept = None
    test_custom_property_curves_are_kept = test_strips = None

    def test_baking(self):
        self.run_baking_test('female_mannequin_UE4')


class TestTemplates(Ue2RigifyTestCase):
    def test_all_templates_generate(self):
        self.assertEqual(
            sorted(item[0] for item in self.templates.get_rig_template_items()),
            sorted(TEMPLATES)
        )
        for template in TEMPLATES[2:]:
            for mode in ['METARIG', 'SOURCE_TO_DEFORM', 'CONTROL']:
                with self.subTest(template=template, mode=mode):
                    self.set_mode(mode, template)

    def test_nodes_round_trip(self):
        for template in ['male_mannequin_UE4', 'uefn_mannequin']:
            for mode in ['FK_TO_SOURCE', 'SOURCE_TO_DEFORM']:
                with self.subTest(template=template, mode=mode):
                    self.set_mode(mode, template)
                    links = self.templates.get_links(template, mode)
                    names = {
                        name for link in links for name in (link['from_node'], link['to_node'])
                    }
                    node_data = self.nodes.get_node_data()
                    original = self.templates.get_nodes(template, mode)
                    self.assertEqual([node['name'] for node in node_data], [node['name'] for node in original])
                    for new, old in zip(node_data, original):
                        self.assertEqual(new['inputs'], old['inputs'])
                        self.assertEqual(new['outputs'], old['outputs'])
                        self.assertAlmostEqual(new['location'][0], old['location'][0], places=2)
                    self.assertLessEqual(names, {node['name'] for node in node_data})
                    if template == 'male_mannequin_UE4':
                        key = json.dumps
                        self.assertEqual(sorted(self.nodes.get_link_data(), key=key), sorted(links, key=key))
                        constrained = self.control_rig if mode == 'FK_TO_SOURCE' else self.source_rig
                        self.assertEqual(
                            len([bone for bone in constrained.pose.bones if 'Constraints' in bone.constraints])
                            + len(self.source_rig.constraints),
                            len(links)
                        )

    def create_template(self, name, starter):
        self.properties.selected_mode = 'SOURCE'
        self.properties.selected_rig_template = 'create_new'
        self.assertEqual(self.properties.previous_mode, 'METARIG')
        self.properties.selected_starter_metarig_template = starter
        self.assertIn('metarig', bpy.data.objects)
        self.properties.new_template_name = name
        self.assertEqual(bpy.ops.ue2rigify.save_metarig(), {'FINISHED'})

    def select_bones(self, *names):
        for rig, bone_name in zip([self.source_rig, self.control_rig], names):
            for bone in rig.pose.bones:
                bone.select = bone.name == bone_name

    def test_new_template(self):
        for name, starter in [
            ('Test Basic-Human', 'armature_basic_human_metarig_add'),
            ('test_mannequin', 'female_mannequin_UE4')
        ]:
            with self.subTest(starter=starter):
                self.create_template(name, starter)
                template = self.templates.parse_template_name(name)
                self.assertEqual(self.properties.selected_rig_template, template)
                self.assertEqual(self.properties.selected_mode, 'SOURCE')

                for mode, control_bone in [('FK_TO_SOURCE', 'upper_arm_fk'), ('SOURCE_TO_DEFORM', 'DEF-upper_arm')]:
                    self.set_mode(mode)
                    self.select_bones('upperarm_l', f'{control_bone}.L')
                    self.assertEqual(bpy.ops.ue2rigify.create_link_from_selected_bones(), {'FINISHED'})
                    self.select_bones('pelvis', 'torso')
                    self.properties.mirror_constraints = False
                    if mode == 'FK_TO_SOURCE':
                        bpy.ops.ue2rigify.create_link_from_selected_bones()
                    self.properties.mirror_constraints = True
                    pairs = {
                        tuple(sorted((link['from_socket'], link['to_socket'])))
                        for link in self.templates.get_links(template, mode)
                    }
                    expected = {
                        tuple(sorted(('upperarm_l', f'{control_bone}.L'))),
                        tuple(sorted(('upperarm_r', f'{control_bone}.R')))
                    }
                    if mode == 'FK_TO_SOURCE':
                        expected.add(('pelvis', 'torso'))
                    self.assertEqual(pairs, expected)
                    rig = self.control_rig if mode == 'FK_TO_SOURCE' else self.source_rig
                    self.assertEqual(
                        len([bone for bone in rig.pose.bones if 'Constraints' in bone.constraints]),
                        len(expected)
                    )

                folder = self.folder / 'templates' / template
                self.assertEqual(sorted(path.name for path in folder.iterdir()), [
                    'fk_to_source_links.json', 'fk_to_source_nodes.json', 'metarig.py',
                    'source_to_deform_links.json', 'source_to_deform_nodes.json'
                ])
                self.set_mode('CONTROL')
                bpy.ops.ue2rigify.remove_rig_template(template=template)
                self.assertFalse(folder.exists())
                self.assertEqual(self.properties.selected_rig_template, 'male_mannequin_UE4')
                self.assertEqual(self.properties.previous_mode, 'SOURCE')

    def test_new_template_names(self):
        self.properties.selected_rig_template = 'create_new'
        for name in ['', ' ', '../..', 'Metahuman', 'male_mannequin_ue4', 'create new']:
            self.properties.new_template_name = name
            with self.assertRaises(RuntimeError):
                bpy.ops.ue2rigify.save_metarig()
        # going on without saving
        self.properties.selected_rig_template = 'metahuman'
        self.assertEqual(self.properties.previous_mode, 'SOURCE')
        self.assertFalse([path for path in (self.folder / 'templates').rglob('metarig.py')])

    def test_editing_a_bundled_template(self):
        constants = import_addon('ue2rigify.constants')
        bundled = Path(constants.Template.BUNDLED_FOLDER) / 'male_mannequin_UE4'
        before = {path.name: path.read_bytes() for path in bundled.iterdir()}

        self.set_mode('FK_TO_SOURCE', 'male_mannequin_UE4')
        tree = self.nodes.get_node_tree()
        count = len(tree.links)
        tree.links.remove(tree.links[0])
        self.nodes.update_constraints()
        self.set_mode('SOURCE')
        self.assertEqual({path.name: path.read_bytes() for path in bundled.iterdir() if path.is_file()}, before)
        self.assertEqual(len(self.templates.get_links('male_mannequin_UE4', 'FK_TO_SOURCE')), count - 1)
        self.assertTrue(self.templates.is_edited('male_mannequin_UE4'))
        self.assertTrue((self.folder / 'templates' / 'male_mannequin_UE4' / 'metarig.py').exists())

        bpy.ops.ue2rigify.remove_rig_template()
        self.assertEqual(len(self.templates.get_links('male_mannequin_UE4', 'FK_TO_SOURCE')), count)
        # there is nothing to remove now, and this must never touch the folder of all templates
        for name in ['male_mannequin_UE4', '..', '.', '']:
            with self.assertRaises(RuntimeError):
                bpy.ops.ue2rigify.remove_rig_template(template=name)
        self.assertTrue(bundled.is_dir())

    def test_sharing(self):
        zip_path = self.folder / 'male_mannequin_UE4.zip'
        bpy.ops.ue2rigify.export_rig_template(filepath=str(zip_path), template='male_mannequin_UE4')
        for name in ['male_mannequin_ue4_2', 'male_mannequin_ue4_3']:
            bpy.ops.ue2rigify.import_rig_template(filepath=str(zip_path))
            self.assertEqual(self.properties.selected_rig_template, name)
        self.assertEqual(
            self.templates.get_links('male_mannequin_ue4_2', 'FK_TO_SOURCE'),
            self.templates.get_links('male_mannequin_UE4', 'FK_TO_SOURCE')
        )
        self.set_mode('CONTROL')

    def test_unsafe_zip_files(self):
        for name, files in [
            ('empty', {}),
            ('no_metarig', {'fk_to_source_links.json': '[]'}),
            ('good', {'good/metarig.py': '', '../../evil.py': 'x', 'evil/evil.py': 'x', 'a/b/fk_to_source_links.json': 'x'})
        ]:
            zip_path = self.folder / f'{name}.zip'
            with zipfile.ZipFile(zip_path, 'w') as zip_file:
                for file_name, text in files.items():
                    zip_file.writestr(file_name, text)
            if name == 'good':
                bpy.ops.ue2rigify.import_rig_template(filepath=str(zip_path))
            else:
                with self.assertRaises(RuntimeError):
                    bpy.ops.ue2rigify.import_rig_template(filepath=str(zip_path))
        (self.folder / 'text.zip').write_text('no zip')
        with self.assertRaises(RuntimeError):
            bpy.ops.ue2rigify.import_rig_template(filepath=str(self.folder / 'text.zip'))
        self.assertEqual([path.name for path in (self.folder / 'templates' / 'good').iterdir()], ['metarig.py'])
        self.assertFalse(list(self.folder.rglob('evil*')))

    def test_migration(self):
        folder = self.folder / 'old_templates'
        for name in ['my_template', 'male_mannequin_UE4']:
            (folder / 'b4_0' / name).mkdir(parents=True)
            (folder / 'b4_0' / name / 'metarig.py').write_text('# old')
        self.preferences.custom_rig_template_path = str(folder)
        self.assertEqual((folder / 'my_template' / 'metarig.py').read_text(), '# old')
        self.assertFalse((folder / 'male_mannequin_UE4').exists())
        self.assertIn('my_template', [item[0] for item in self.templates.get_rig_template_items()])
        self.assertNotIn('b4_0', [item[0] for item in self.templates.get_rig_template_items()])


class TestNodes(Ue2RigifyTestCase):
    def test_node_editor_shows_the_tree(self):
        tree_type = self.nodes.BoneRemappingNodes
        self.assertEqual(tree_type.get_from_context(bpy.context), (None, None, None))
        self.set_mode('FK_TO_SOURCE', 'male_mannequin_UE4')
        tree = self.nodes.get_node_tree()
        self.assertIsNotNone(tree)
        self.assertEqual(tree_type.get_from_context(bpy.context), (tree, None, None))

    def test_combining_and_aligning(self):
        self.set_mode('FK_TO_SOURCE', 'male_mannequin_UE4')
        tree = self.nodes.get_node_tree()
        links = sorted((link.from_socket.name, link.to_socket.name) for link in tree.links)
        nodes = [node for node in tree.nodes if node.outputs][:3]
        name = nodes[1].name
        expected = [socket.name for node in nodes for socket in node.outputs]
        node = self.nodes.combine_nodes(nodes, nodes[1])
        self.assertEqual(node.name, name)
        self.assertEqual(sorted(socket.name for socket in node.outputs), sorted(expected))
        self.assertEqual(sorted((link.from_socket.name, link.to_socket.name) for link in tree.links), links)

        # an input node and an output node can't be combined
        nodes = [next(node for node in tree.nodes if node.outputs), next(node for node in tree.nodes if node.inputs)]
        self.assertIsNone(self.nodes.combine_nodes(nodes, nodes[0]))

        node = next(node for node in tree.nodes if len(node.outputs) > 2 and all(s.is_linked for s in node.outputs))
        node.outputs.move(0, 2)
        self.nodes.align_active_node_sockets(node)
        partner = node.outputs[0].links[0].to_node
        if all(socket.links[0].to_node == partner for socket in node.outputs):
            self.assertEqual(
                [socket.links[0].to_socket.name for socket in node.outputs],
                [socket.name for socket in partner.inputs][:len(node.outputs)]
            )

    def test_invalid_links_are_removed(self):
        self.set_mode('SOURCE_TO_DEFORM', 'male_mannequin_UE4')
        tree = self.nodes.get_node_tree()
        count = len(tree.links)
        # `nothing` is no bone, and the other link already exists
        link = self.nodes.get_link_data()[5]
        self.nodes.create_node({'name': 'a', 'outputs': ['nothing', link['from_socket']]})
        self.nodes.create_node({'name': 'b', 'inputs': ['DEF-hand.L', link['to_socket']]})
        self.nodes.create_links([
            {'from_node': 'a', 'from_socket': 'nothing', 'to_node': 'b', 'to_socket': 'DEF-hand.L'},
            {'from_node': 'a', 'from_socket': link['from_socket'], 'to_node': 'b', 'to_socket': link['to_socket']}
        ])
        self.assertEqual(len(tree.links), count + 2)
        self.nodes.update_constraints()
        self.assertEqual(len(tree.links), count)
        self.assertIn('b', [link.to_node.name for link in tree.links])

    def test_frames(self):
        self.set_mode('FK_TO_SOURCE', 'male_mannequin_UE4')
        tree = self.nodes.get_node_tree()
        node = tree.nodes[0]
        frame = tree.nodes.new('NodeFrame')
        frame.name = 'Frame'
        frame.location = (100, 50)
        frame.shrink = False
        node.parent = frame
        location = list(node.location_absolute)
        name = node.name
        self.set_mode('SOURCE')
        self.set_mode('FK_TO_SOURCE')
        tree = self.nodes.get_node_tree()
        self.assertEqual(tree.nodes[name].parent, tree.nodes['Frame'])
        self.assertFalse(tree.nodes['Frame'].shrink)
        for axis in range(2):
            self.assertAlmostEqual(tree.nodes[name].location_absolute[axis], location[axis], places=2)


class TestInterface(Ue2RigifyTestCase):
    def test_property_texts(self):
        self.assertEqual(get_property_problems(self.properties), [])


class TestFeatures(unittest.TestCase):
    def test_named_constraints(self):
        features = import_addon('ue2rigify.core.features')
        self.assertEqual(features.is_supported('named_constraints'), bpy.app.version >= (5, 3))
