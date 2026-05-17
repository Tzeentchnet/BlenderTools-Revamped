import importlib.util
import io
import json
import tempfile
import types
import unittest
from contextlib import redirect_stdout
from pathlib import Path


def load_unreal_api_audit():
    module_path = Path(__file__).resolve().parent / 'utils' / 'unreal_api_audit.py'
    spec = importlib.util.spec_from_file_location('unreal_api_audit', module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class FakeSubobjectDataSubsystem:
    def k2_gather_subobject_data_for_blueprint(self):
        pass

    def add_new_subobject(self):
        pass

    def attach_subobject(self):
        pass

    def rename_subobject(self):
        pass


class FakeStaticMeshEditorSubsystem:
    def get_lod_count(self):
        pass

    def get_simple_collision_count(self):
        pass

    def get_convex_collision_count(self):
        pass

    def import_lod(self):
        pass

    def set_lod_build_settings(self):
        pass

    def get_lod_build_settings(self):
        pass

    def remove_lods(self):
        pass


class FakeSystemLibrary:
    @staticmethod
    def get_engine_version():
        return '5.7.0-test'

    @staticmethod
    def get_console_variable_bool_value(name):
        return name == 'Interchange.FeatureFlags.Import.FBX'


def build_fake_unreal_module():
    fake_unreal = types.SimpleNamespace()
    fake_unreal.SubobjectDataSubsystem = FakeSubobjectDataSubsystem
    fake_unreal.StaticMeshEditorSubsystem = FakeStaticMeshEditorSubsystem
    fake_unreal.SystemLibrary = FakeSystemLibrary

    def get_engine_subsystem(subsystem_class):
        return subsystem_class()

    def get_editor_subsystem(subsystem_class):
        return subsystem_class()

    fake_unreal.get_engine_subsystem = get_engine_subsystem
    fake_unreal.get_editor_subsystem = get_editor_subsystem
    return fake_unreal


class TestUnrealApiAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.audit = load_unreal_api_audit()

    def test_audit_reports_present_subsystem_methods(self):
        report = self.audit.audit_unreal_module(build_fake_unreal_module())
        checks = {check['symbol']: check for check in report['checks']}

        subobject_check = checks['SubobjectDataSubsystem']
        self.assertEqual(subobject_check['status'], 'present')
        self.assertTrue(subobject_check['methods']['add_new_subobject']['exists'])
        self.assertEqual(report['engine_version']['value'], '5.7.0-test')
        self.assertTrue(report['interchange_fbx_import']['value'])

    def test_audit_reports_missing_symbols(self):
        report = self.audit.audit_unreal_module(build_fake_unreal_module())

        self.assertIn('GroomImportOptions', report['summary']['failing_symbols'])
        self.assertGreater(report['summary']['not_present'], 0)

    def test_main_writes_json_report(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / 'unreal_api_audit.json'
            exit_code = self.audit.main(
                ['--output', str(output_path)],
                unreal_module=build_fake_unreal_module(),
            )

            self.assertEqual(exit_code, 0)
            report = json.loads(output_path.read_text(encoding='utf-8'))
            self.assertEqual(report['schema_version'], 1)
            self.assertIn('remote_execution_expectations', report)

    def test_fail_on_missing_returns_nonzero(self):
        with redirect_stdout(io.StringIO()):
            exit_code = self.audit.main(
                ['--compact', '--fail-on-missing'],
                unreal_module=build_fake_unreal_module(),
            )

        self.assertEqual(exit_code, 1)


if __name__ == '__main__':
    unittest.main()