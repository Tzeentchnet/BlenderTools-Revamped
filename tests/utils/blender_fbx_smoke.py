import os
import sys
import tempfile
from pathlib import Path

import bpy


REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_ADDONS = REPO_ROOT / 'src' / 'addons'
VENV_SITE_PACKAGES = REPO_ROOT / '.venv' / 'Lib' / 'site-packages'

for path in (SRC_ADDONS, VENV_SITE_PACKAGES):
    if str(path) not in sys.path:
        sys.path.append(str(path))

import send2ue
from send2ue.core.io import fbx_b4


OUTPUT_DIR = Path(tempfile.gettempdir()) / 'blender_tools_fbx_smoke'
STATIC_MESH_TYPE = 'StaticMesh'


def get_fbx_export_kwargs(object_types):
    return {
        'use_selection': True,
        'bake_anim': True,
        'bake_anim_use_all_bones': True,
        'bake_anim_force_startend_keying': True,
        'bake_anim_step': 1.0,
        'bake_anim_simplify_factor': 0.0,
        'bake_anim_use_nla_strips': True,
        'bake_anim_use_all_actions': False,
        'object_types': object_types,
        'axis_forward': '-Z',
        'axis_up': 'Y',
    }


def reset_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()


def ensure_send2ue_registered():
    if not hasattr(bpy.types.Scene, 'send2ue'):
        send2ue.register()

    scene_properties = bpy.context.scene.send2ue
    scene_properties.use_object_origin = False
    scene_properties.export_custom_root_name = ''
    scene_properties.export_object_name_as_root = False
    bpy.context.window_manager.send2ue.asset_id = ''
    bpy.context.window_manager.send2ue.asset_data.clear()


def assert_fbx_contains(file_path, expected_strings):
    fbx_data = file_path.read_bytes()
    missing_strings = [text for text in expected_strings if text.encode() not in fbx_data]
    if missing_strings:
        raise AssertionError(f'FBX file {file_path} is missing expected strings: {missing_strings}')


def export_selected(file_name, object_types=None, expected_strings=None):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    file_path = OUTPUT_DIR / file_name
    if file_path.exists():
        file_path.unlink()

    if object_types is None:
        object_types = {'MESH'}

    fbx_b4.export(
        filepath=str(file_path),
        **get_fbx_export_kwargs(object_types)
    )

    if not file_path.exists() or file_path.stat().st_size <= 0:
        raise AssertionError(f'FBX export failed or produced an empty file: {file_path}')

    if expected_strings:
        assert_fbx_contains(file_path, expected_strings)

    print(f'SEND2UE_FBX_SMOKE_EXPORT_OK {file_name} {file_path.stat().st_size}')
    return file_path


def create_cube(name):
    bpy.ops.mesh.primitive_cube_add(size=2, location=(0, 0, 0))
    cube = bpy.context.object
    cube.name = name
    cube.data.name = f'{name}Mesh'
    return cube


def select_objects(*objects):
    bpy.ops.object.select_all(action='DESELECT')
    for scene_object in objects:
        scene_object.select_set(True)
    bpy.context.view_layer.objects.active = objects[-1]


def create_single_bone_armature(armature_name, root_bone_name='root'):
    bpy.ops.object.armature_add(enter_editmode=True, location=(0, 0, 0))
    armature = bpy.context.object
    armature.name = armature_name
    armature.data.name = f'{armature_name}Data'
    root_bone = armature.data.edit_bones[0]
    root_bone.name = root_bone_name
    root_bone.head = (0, 0, 0)
    root_bone.tail = (0, 0, 2)
    bpy.ops.object.mode_set(mode='OBJECT')
    return armature


def create_skeletal_mesh(armature_name='SK_SmokeRig', mesh_name='SK_SmokeMesh', root_bone_name='root'):
    armature = create_single_bone_armature(armature_name, root_bone_name)
    mesh = create_cube(mesh_name)
    mesh.parent = armature

    vertex_group = mesh.vertex_groups.new(name=root_bone_name)
    vertex_group.add(range(len(mesh.data.vertices)), 1.0, 'ADD')

    armature_modifier = mesh.modifiers.new(name='Armature', type='ARMATURE')
    armature_modifier.object = armature
    return armature, mesh


def add_root_bone_animation(armature, root_bone_name='root'):
    bpy.context.view_layer.objects.active = armature
    armature.select_set(True)
    bpy.ops.object.mode_set(mode='POSE')
    pose_bone = armature.pose.bones[root_bone_name]

    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = 12
    bpy.context.scene.frame_set(1)
    pose_bone.location = (0, 0, 0)
    pose_bone.keyframe_insert(data_path='location', frame=1)
    bpy.context.scene.frame_set(12)
    pose_bone.location = (0, 0.5, 0)
    pose_bone.keyframe_insert(data_path='location', frame=12)
    bpy.ops.object.mode_set(mode='OBJECT')

    action = armature.animation_data.action
    action.name = 'SmokeRootMotion'
    nla_track = armature.animation_data.nla_tracks.new()
    nla_track.name = 'SmokeRootMotionTrack'
    nla_track.strips.new(action.name, int(action.frame_range[0]), action)
    armature.animation_data.action = None
    return action


def set_static_mesh_asset_context(mesh_object, file_name):
    file_path = OUTPUT_DIR / file_name
    asset_id = str(file_path)
    window_properties = bpy.context.window_manager.send2ue
    window_properties.asset_id = asset_id
    window_properties.asset_data[asset_id] = {
        '_asset_type': STATIC_MESH_TYPE,
        '_mesh_object_name': mesh_object.name,
        'file_path': str(file_path),
        'skip': False,
    }


def run_static_mesh_smoke():
    reset_scene()
    ensure_send2ue_registered()
    cube = create_cube('SM_StaticSmoke')
    select_objects(cube)
    export_selected('static_cube.fbx', expected_strings=['SM_StaticSmoke'])


def run_shape_key_smoke():
    reset_scene()
    ensure_send2ue_registered()
    cube = create_cube('SM_ShapeKeySmoke')
    cube.shape_key_add(name='Basis')
    key = cube.shape_key_add(name='Smile')
    for vertex in key.data:
        vertex.co.z += 0.25

    cube.data.shape_keys.key_blocks['Smile'].value = 0.0
    cube.data.shape_keys.key_blocks['Smile'].keyframe_insert('value', frame=1)
    cube.data.shape_keys.key_blocks['Smile'].value = 1.0
    cube.data.shape_keys.key_blocks['Smile'].keyframe_insert('value', frame=10)
    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = 10

    select_objects(cube)
    export_selected('shape_key_cube.fbx', expected_strings=['Smile'])


def run_skeletal_mesh_smoke():
    reset_scene()
    ensure_send2ue_registered()
    armature, mesh = create_skeletal_mesh()
    select_objects(armature, mesh)
    export_selected(
        'skeletal_mesh.fbx',
        object_types={'ARMATURE', 'MESH'},
        expected_strings=['Armature', 'root']
    )


def run_animation_smoke():
    reset_scene()
    ensure_send2ue_registered()
    armature, mesh = create_skeletal_mesh(armature_name='SK_AnimatedRig', mesh_name='SK_AnimatedMesh')
    add_root_bone_animation(armature)
    select_objects(armature, mesh)
    export_selected(
        'skeletal_animation.fbx',
        object_types={'ARMATURE', 'MESH'},
        expected_strings=['SmokeRootMotion']
    )


def run_object_origin_smoke():
    reset_scene()
    ensure_send2ue_registered()
    cube = create_cube('SM_OriginSmoke')
    cube.location = (2, -3, 1)
    bpy.context.scene.send2ue.use_object_origin = True
    set_static_mesh_asset_context(cube, 'object_origin_static_mesh.fbx')
    select_objects(cube)
    export_selected('object_origin_static_mesh.fbx', expected_strings=['SM_OriginSmoke'])


def run_root_name_smoke():
    reset_scene()
    ensure_send2ue_registered()
    bpy.context.scene.send2ue.export_object_name_as_root = True
    armature, mesh = create_skeletal_mesh(armature_name='SK_ObjectRootSmoke', mesh_name='SK_ObjectRootMesh')
    select_objects(armature, mesh)
    export_selected(
        'object_name_root.fbx',
        object_types={'ARMATURE', 'MESH'},
        expected_strings=['SK_ObjectRootSmoke']
    )

    reset_scene()
    ensure_send2ue_registered()
    bpy.context.scene.send2ue.export_custom_root_name = 'Root_CustomSmoke'
    armature, mesh = create_skeletal_mesh(armature_name='SK_CustomRootSmoke', mesh_name='SK_CustomRootMesh')
    select_objects(armature, mesh)
    export_selected(
        'custom_root_name.fbx',
        object_types={'ARMATURE', 'MESH'},
        expected_strings=['Root_CustomSmoke']
    )


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ensure_send2ue_registered()
    run_static_mesh_smoke()
    run_shape_key_smoke()
    run_skeletal_mesh_smoke()
    run_animation_smoke()
    run_object_origin_smoke()
    run_root_name_smoke()
    print('SEND2UE_FBX_SMOKE_OK')


if __name__ == '__main__':
    main()
