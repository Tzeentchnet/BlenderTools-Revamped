import importlib
import sys
import types
import unittest
from pathlib import Path
from types import SimpleNamespace


def load_send2ue_utilities():
    package_name = '_send2ue_utility_tests'
    addon_root = Path(__file__).resolve().parents[1] / 'src' / 'addons' / 'send2ue'

    for module_name in list(sys.modules):
        if module_name == package_name or module_name.startswith(f'{package_name}.'):
            del sys.modules[module_name]

    package = types.ModuleType(package_name)
    package.__path__ = [str(addon_root)]
    package.__package__ = package_name
    sys.modules[package_name] = package

    for subpackage_name, relative_path in {
        'core': 'core',
        'ui': 'ui',
        'dependencies': 'dependencies',
    }.items():
        module_name = f'{package_name}.{subpackage_name}'
        module = types.ModuleType(module_name)
        module.__path__ = [str(addon_root / relative_path)]
        module.__package__ = module_name
        sys.modules[module_name] = module

    for module_name in (
        f'{package_name}.core.actions',
        f'{package_name}.core.features',
        f'{package_name}.core.settings',
        f'{package_name}.core.formatting',
        f'{package_name}.ui.header_menu',
        f'{package_name}.dependencies.unreal',
    ):
        sys.modules[module_name] = types.ModuleType(module_name)

    created_bpy_stub = 'bpy' not in sys.modules
    created_mathutils_stub = 'mathutils' not in sys.modules

    if created_bpy_stub:
        sys.modules['bpy'] = types.ModuleType('bpy')

    if created_mathutils_stub:
        mathutils = types.ModuleType('mathutils')
        mathutils.Vector = object
        mathutils.Quaternion = object
        sys.modules['mathutils'] = mathutils

    try:
        return importlib.import_module(f'{package_name}.core.utilities')
    finally:
        if created_bpy_stub:
            del sys.modules['bpy']
        if created_mathutils_stub:
            del sys.modules['mathutils']


class TestSend2UeUtilities(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.utilities = load_send2ue_utilities()

    @staticmethod
    def get_properties(import_lods=True, lod_regex=r'(?i:(_LOD\d).*)'):
        return SimpleNamespace(
            import_lods=import_lods,
            lod_regex=lod_regex
        )

    def test_get_lod0_name_uses_case_insensitive_scoped_regex(self):
        properties = self.get_properties()

        self.assertEqual(
            self.utilities.get_lod0_name('Cube_LOD3', properties),
            'Cube_LOD0'
        )
        self.assertEqual(
            self.utilities.get_lod0_name('Cube_lod2_mesh', properties),
            'Cube_lod0_mesh'
        )

    def test_get_lod_index_uses_case_insensitive_scoped_regex(self):
        properties = self.get_properties()

        self.assertEqual(
            self.utilities.get_lod_index('Cube_LOD3', properties),
            3
        )
        self.assertEqual(
            self.utilities.get_lod_index('Cube_lod2_mesh', properties),
            2
        )
        self.assertEqual(
            self.utilities.get_lod_index('Cube', properties),
            0
        )

    def test_get_asset_name_strips_lod_when_lod_imports_are_enabled(self):
        properties = self.get_properties()

        self.assertEqual(
            self.utilities.get_asset_name(' Cube 1_lod2_mesh ', properties),
            'Cube_1'
        )
        self.assertEqual(
            self.utilities.get_asset_name(' Cube 1_lod2_mesh ', properties, lod=True),
            'Cube_1_lod2_mesh'
        )

    def test_get_asset_name_keeps_lod_when_lod_imports_are_disabled(self):
        properties = self.get_properties(import_lods=False)

        self.assertEqual(
            self.utilities.get_asset_name(' Cube 1_lod2_mesh ', properties),
            'Cube_1_lod2_mesh'
        )

    def test_is_collision_of_matches_base_and_lod_collision_names(self):
        properties = self.get_properties()

        self.assertTrue(
            self.utilities.is_collision_of('Cube', 'UBX_Cube', properties)
        )
        self.assertTrue(
            self.utilities.is_collision_of('Cube', 'UCX_Cube_01', properties)
        )
        self.assertTrue(
            self.utilities.is_collision_of('Cube', 'UBX_Cube_lod2_1', properties)
        )
        self.assertFalse(
            self.utilities.is_collision_of('Cube', 'UBX_OtherCube_lod2_1', properties)
        )


if __name__ == '__main__':
    unittest.main()
