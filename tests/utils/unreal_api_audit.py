import argparse
import json
import sys
from datetime import datetime, timezone


SCHEMA_VERSION = 1


API_CHECKS = [
    {
        'group': 'Blueprint subobjects',
        'symbol': 'SubobjectDataSubsystem',
        'resolver': 'engine_subsystem',
        'workflow': 'Blueprint component creation and hierarchy edits.',
        'wrappers': [
            'Unreal.get_component_handles',
            'Unreal.create_blueprint_component',
            'Unreal.add_groom_component_to_blueprint',
        ],
        'methods': [
            'k2_gather_subobject_data_for_blueprint',
            'add_new_subobject',
            'attach_subobject',
            'rename_subobject',
        ],
    },
    {
        'group': 'Blueprint subobjects',
        'symbol': 'SubobjectDataBlueprintFunctionLibrary',
        'workflow': 'Blueprint component handle inspection.',
        'wrappers': [
            'Unreal.get_groom_handle',
            'Unreal.get_root_component_handle',
            'Unreal.create_blueprint_component',
        ],
        'methods': [
            'get_data',
            'get_object',
            'is_attached_to',
        ],
    },
    {
        'group': 'Groom',
        'symbol': 'GroomComponent',
        'workflow': 'Blueprint groom component creation and lookup.',
        'wrappers': [
            'Unreal.get_groom_handle',
            'Unreal.add_groom_component_to_blueprint',
        ],
    },
    {
        'group': 'Groom',
        'symbol': 'GroomBindingAsset',
        'workflow': 'Groom binding asset creation.',
        'wrappers': [
            'Unreal.create_binding_asset',
        ],
    },
    {
        'group': 'Groom',
        'symbol': 'GroomBindingFactory',
        'resolver': 'constructor',
        'workflow': 'Groom binding asset factory setup.',
        'wrappers': [
            'Unreal.create_binding_asset',
        ],
    },
    {
        'group': 'Groom',
        'symbol': 'GroomImportOptions',
        'resolver': 'constructor',
        'workflow': 'Alembic groom import options.',
        'wrappers': [
            'UnrealImportAsset.set_groom_import_options',
        ],
    },
    {
        'group': 'Groom',
        'symbol': 'GroomConversionSettings',
        'resolver': 'constructor',
        'workflow': 'Alembic groom conversion settings.',
        'wrappers': [
            'UnrealImportAsset.set_groom_import_options',
        ],
    },
    {
        'group': 'Animation',
        'symbol': 'AnimPoseExtensions',
        'workflow': 'Animation pose sampling for hierarchy and transform assertions.',
        'wrappers': [
            'Unreal.get_bone_pose_for_frame',
        ],
        'methods': [
            'get_anim_pose_at_frame',
            'get_bone_pose',
        ],
    },
    {
        'group': 'Animation',
        'symbol': 'AnimationLibrary',
        'workflow': 'Animation bone path, fcurve, and morph target helpers.',
        'wrappers': [
            'UnrealRemoteCalls.get_bone_path_to_root',
            'UnrealRemoteCalls.create_asset_fcurves',
            'UnrealRemoteCalls.has_asset_fcurve',
        ],
        'methods': [
            'find_bone_path_to_root',
            'add_curve',
            'add_float_curve_key',
            'does_curve_exist',
        ],
    },
    {
        'group': 'Assets',
        'symbol': 'EditorAssetLibrary',
        'workflow': 'Asset lifecycle, references, saves, and cleanup.',
        'wrappers': [
            'Unreal.create_binding_asset',
            'Unreal.add_groom_component_to_blueprint',
            'UnrealRemoteCalls.asset_exists',
            'UnrealRemoteCalls.delete_asset',
        ],
        'methods': [
            'rename_asset',
            'consolidate_assets',
            'delete_asset',
            'does_asset_exist',
            'find_asset_data',
            'save_loaded_asset',
            'does_directory_exist',
            'delete_directory',
        ],
    },
    {
        'group': 'Actors',
        'symbol': 'EditorActorSubsystem',
        'resolver': 'editor_subsystem',
        'workflow': 'Actor lookup, level placement, and cleanup.',
        'wrappers': [
            'Unreal.get_asset_actors_in_level',
            'Unreal.instance_asset',
            'UnrealRemoteCalls.delete_all_asset_actors',
        ],
        'methods': [
            'get_all_level_actors',
            'spawn_actor_from_object',
            'destroy_actor',
        ],
    },
    {
        'group': 'Actors',
        'symbol': 'EditorLevelLibrary',
        'workflow': 'Editor world lookup for sequence import.',
        'wrappers': [
            'UnrealImportSequence.run_import',
        ],
        'methods': [
            'get_editor_world',
        ],
    },
    {
        'group': 'Assets',
        'symbol': 'AssetToolsHelpers',
        'workflow': 'Asset creation and import tasks.',
        'wrappers': [
            'Unreal.create_asset',
            'UnrealImportAsset.run_import',
        ],
        'methods': [
            'get_asset_tools',
        ],
    },
    {
        'group': 'Static mesh',
        'symbol': 'StaticMeshEditorSubsystem',
        'resolver': 'editor_subsystem',
        'workflow': 'Static mesh LOD, collision, and build setting operations.',
        'wrappers': [
            'UnrealRemoteCalls.get_lod_count',
            'UnrealRemoteCalls.import_lod_file',
            'UnrealRemoteCalls.reset_static_mesh_lods',
            'UnrealRemoteCalls.get_static_mesh_collision_info',
        ],
        'methods': [
            'get_lod_count',
            'get_simple_collision_count',
            'get_convex_collision_count',
            'import_lod',
            'set_lod_build_settings',
            'get_lod_build_settings',
            'remove_lods',
        ],
    },
    {
        'group': 'Skeletal mesh',
        'symbol': 'SkeletalMeshEditorSubsystem',
        'resolver': 'editor_subsystem',
        'workflow': 'Skeletal mesh LOD and build setting operations.',
        'wrappers': [
            'UnrealRemoteCalls.get_lod_count',
            'UnrealRemoteCalls.import_lod_file',
            'UnrealRemoteCalls.reset_skeletal_mesh_lods',
        ],
        'methods': [
            'get_lod_count',
            'import_lod',
            'set_lod_build_settings',
            'get_lod_build_settings',
            'regenerate_lod',
            'remove_lo_ds',
        ],
    },
    {
        'group': 'Sequencer',
        'symbol': 'SequencerTools',
        'resolver': 'constructor',
        'workflow': 'Control Rig FBX sequence import.',
        'wrappers': [
            'UnrealImportSequence.run_import',
        ],
        'methods': [
            'import_fbx_to_control_rig',
        ],
    },
    {
        'group': 'Sequencer',
        'symbol': 'MovieSceneUserImportFBXControlRigSettings',
        'resolver': 'constructor',
        'workflow': 'Control Rig FBX sequence import settings.',
        'wrappers': [
            'UnrealImportSequence.__init__',
        ],
        'properties': [
            'start_time_range',
            'end_time_range',
            'control_channel_mappings',
            'insert_animation',
            'import_onto_selected_controls',
        ],
    },
]


REMOTE_EXECUTION_EXPECTATIONS = {
    'protocol_version': 1,
    'protocol_magic': 'ue_py',
    'message_types': [
        'ping',
        'pong',
        'open_connection',
        'close_connection',
        'command',
        'command_result',
    ],
    'execution_modes': [
        'ExecuteFile',
        'ExecuteStatement',
        'EvaluateStatement',
    ],
    'receive_buffer_size': 8192,
    'python_script_plugin_settings': [
        'bRemoteExecution',
        'RemoteExecutionMulticastGroupEndpoint',
        'RemoteExecutionCommandEndpoint',
        'RemoteExecutionMulticastBindAddress',
        'RemoteExecutionMulticastTTL',
    ],
}


def import_unreal_module():
    try:
        import unreal
    except ModuleNotFoundError as error:
        raise RuntimeError('This audit must be run in Unreal Engine Python.') from error
    return unreal


def safe_call(callable_object, *args):
    try:
        return callable_object(*args), None
    except Exception as error:
        return None, str(error)


def get_engine_version(unreal_module):
    system_library = getattr(unreal_module, 'SystemLibrary', None)
    get_engine_version_function = getattr(system_library, 'get_engine_version', None)
    if not get_engine_version_function:
        return None

    version, error = safe_call(get_engine_version_function)
    return {'value': version, 'error': error}


def get_interchange_fbx_state(unreal_module):
    system_library = getattr(unreal_module, 'SystemLibrary', None)
    get_console_variable = getattr(system_library, 'get_console_variable_bool_value', None)
    if not get_console_variable:
        return {
            'name': 'Interchange.FeatureFlags.Import.FBX',
            'value': None,
            'error': 'SystemLibrary.get_console_variable_bool_value is unavailable',
        }

    value, error = safe_call(get_console_variable, 'Interchange.FeatureFlags.Import.FBX')
    return {
        'name': 'Interchange.FeatureFlags.Import.FBX',
        'value': value,
        'error': error,
    }


def resolve_target(unreal_module, symbol, resolver):
    if symbol is None:
        return None, 'symbol is missing'

    if resolver == 'engine_subsystem':
        get_subsystem = getattr(unreal_module, 'get_engine_subsystem', None)
        if not get_subsystem:
            return symbol, 'unreal.get_engine_subsystem is unavailable'
        return safe_call(get_subsystem, symbol)

    if resolver == 'editor_subsystem':
        get_subsystem = getattr(unreal_module, 'get_editor_subsystem', None)
        if not get_subsystem:
            return symbol, 'unreal.get_editor_subsystem is unavailable'
        return safe_call(get_subsystem, symbol)

    if resolver == 'constructor':
        return safe_call(symbol)

    return symbol, None


def has_member(target, symbol, member_name):
    if target is not None and hasattr(target, member_name):
        return True
    return symbol is not None and hasattr(symbol, member_name)


def read_property(target, symbol, property_name):
    if target is not None and hasattr(target, property_name):
        return True, None
    if symbol is not None and hasattr(symbol, property_name):
        return True, None

    get_editor_property = getattr(target, 'get_editor_property', None)
    if get_editor_property:
        value, error = safe_call(get_editor_property, property_name)
        return error is None, error

    return False, None


def audit_api_check(unreal_module, check):
    symbol_name = check['symbol']
    symbol = getattr(unreal_module, symbol_name, None)
    symbol_exists = symbol is not None
    resolver = check.get('resolver', 'symbol')
    target, resolve_error = resolve_target(unreal_module, symbol, resolver)

    method_results = {}
    for method_name in check.get('methods', []):
        method_results[method_name] = {
            'exists': has_member(target, symbol, method_name),
        }

    property_results = {}
    for property_name in check.get('properties', []):
        exists, error = read_property(target, symbol, property_name)
        property_results[property_name] = {
            'exists': exists,
            'error': error,
        }

    missing_methods = [name for name, result in method_results.items() if not result['exists']]
    missing_properties = [name for name, result in property_results.items() if not result['exists']]

    status = 'present'
    if not symbol_exists:
        status = 'missing_symbol'
    elif resolve_error and resolver in {'engine_subsystem', 'editor_subsystem', 'constructor'}:
        status = 'resolve_error'
    elif missing_methods or missing_properties:
        status = 'incomplete'

    return {
        'group': check['group'],
        'symbol': symbol_name,
        'status': status,
        'symbol_exists': symbol_exists,
        'resolver': resolver,
        'resolve_error': resolve_error,
        'resolved_type': type(target).__name__ if target is not None else None,
        'workflow': check['workflow'],
        'wrappers': check['wrappers'],
        'methods': method_results,
        'properties': property_results,
    }


def summarize_checks(check_results):
    failing_results = [result for result in check_results if result['status'] != 'present']
    return {
        'total': len(check_results),
        'present': len(check_results) - len(failing_results),
        'not_present': len(failing_results),
        'failing_symbols': [result['symbol'] for result in failing_results],
    }


def audit_unreal_module(unreal_module):
    check_results = [audit_api_check(unreal_module, check) for check in API_CHECKS]
    return {
        'schema_version': SCHEMA_VERSION,
        'generated_at_utc': datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z'),
        'engine_version': get_engine_version(unreal_module),
        'interchange_fbx_import': get_interchange_fbx_state(unreal_module),
        'remote_execution_expectations': REMOTE_EXECUTION_EXPECTATIONS,
        'summary': summarize_checks(check_results),
        'checks': check_results,
    }


def write_report(report, output_path=None, compact=False):
    indent = None if compact else 2
    report_json = json.dumps(report, indent=indent, sort_keys=True)
    if output_path:
        with open(output_path, 'w', encoding='utf-8') as output_file:
            output_file.write(report_json)
            output_file.write('\n')
    else:
        print(report_json)


def parse_args(argv):
    parser = argparse.ArgumentParser(description='Audit Send to Unreal high-risk UE Python APIs.')
    parser.add_argument('--output', help='Optional JSON report path.')
    parser.add_argument('--compact', action='store_true', help='Write compact JSON output.')
    parser.add_argument(
        '--fail-on-missing',
        action='store_true',
        help='Return exit code 1 when any audited symbol, method, or property is missing.',
    )
    return parser.parse_args(argv)


def main(argv=None, unreal_module=None):
    args = parse_args(argv)
    if unreal_module is None:
        unreal_module = import_unreal_module()

    report = audit_unreal_module(unreal_module)
    write_report(report, output_path=args.output, compact=args.compact)

    if args.fail_on_missing and report['summary']['not_present']:
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())