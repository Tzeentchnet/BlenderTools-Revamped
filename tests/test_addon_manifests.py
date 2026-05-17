import ast
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:
    tomllib = None


REPO_ROOT = Path(__file__).resolve().parents[1]
ADDONS_ROOT = REPO_ROOT / 'src' / 'addons'
sys.path.append(str(REPO_ROOT / 'tests'))

from utils.addon_packager import AddonPackager


ADDONS = {
    'send2ue': {
        'name': 'Send to Unreal',
        'website': 'https://poly-hammer.github.io/BlenderTools/send2ue',
        'tags': {'Import-Export'},
        'permissions': {'files', 'network'},
    },
    'ue2rigify': {
        'name': 'UE to Rigify',
        'website': 'https://poly-hammer.github.io/BlenderTools/ue2rigify',
        'tags': {'Animation', 'Rigging'},
        'permissions': {'files'},
    },
}


def load_bl_info(addon_name):
    init_path = ADDONS_ROOT / addon_name / '__init__.py'
    tree = ast.parse(init_path.read_text(encoding='utf-8'))

    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id == 'bl_info':
                return ast.literal_eval(node.value)

    raise AssertionError(f'Could not find bl_info in {init_path}')


def load_manifest(addon_name):
    if tomllib is None:
        raise unittest.SkipTest('tomllib is required to parse Blender extension manifests')

    manifest_path = ADDONS_ROOT / addon_name / 'blender_manifest.toml'
    return tomllib.loads(manifest_path.read_text(encoding='utf-8'))


def version_tuple(version_text):
    return tuple(int(part) for part in version_text.split('.'))


def version_text(version_value):
    return '.'.join(str(part) for part in version_value)


class TestAddonManifests(unittest.TestCase):
    def test_manifest_metadata_matches_bl_info(self):
        for addon_name, expected in ADDONS.items():
            with self.subTest(addon=addon_name):
                manifest_path = ADDONS_ROOT / addon_name / 'blender_manifest.toml'
                self.assertTrue(manifest_path.exists())

                manifest = load_manifest(addon_name)
                bl_info = load_bl_info(addon_name)

                self.assertEqual(manifest['schema_version'], '1.0.0')
                self.assertEqual(manifest['id'], addon_name)
                self.assertEqual(manifest['type'], 'add-on')
                self.assertEqual(manifest['name'], bl_info['name'])
                self.assertEqual(manifest['name'], expected['name'])
                self.assertEqual(manifest['version'], version_text(bl_info['version']))
                self.assertEqual(manifest['website'], bl_info['wiki_url'])
                self.assertEqual(manifest['website'], expected['website'])
                self.assertLessEqual(len(manifest['tagline']), 64)
                self.assertIn('SPDX:MIT', manifest['license'])
                self.assertTrue(expected['tags'].issubset(set(manifest['tags'])))
                self.assertTrue(expected['permissions'].issubset(set(manifest['permissions'].keys())))

    def test_manifest_targets_blender_extension_manager(self):
        for addon_name in ADDONS:
            with self.subTest(addon=addon_name):
                manifest = load_manifest(addon_name)
                bl_info = load_bl_info(addon_name)

                manifest_minimum = version_tuple(manifest['blender_version_min'])
                self.assertGreaterEqual(manifest_minimum, (4, 2, 0))
                self.assertLessEqual(tuple(bl_info['blender']), manifest_minimum)

    def test_package_layouts(self):
        for addon_name in ADDONS:
            with self.subTest(addon=addon_name):
                with tempfile.TemporaryDirectory() as output_folder:
                    packager = AddonPackager(
                        addon_name,
                        str(ADDONS_ROOT / addon_name),
                        output_folder
                    )

                    legacy_zip_path = Path(packager.zip_addon())
                    extension_zip_path = Path(packager.zip_extension())

                    with zipfile.ZipFile(legacy_zip_path) as legacy_zip:
                        legacy_names = set(legacy_zip.namelist())
                    with zipfile.ZipFile(extension_zip_path) as extension_zip:
                        extension_names = set(extension_zip.namelist())

                    self.assertIn(f'{addon_name}/__init__.py', legacy_names)
                    self.assertIn(f'{addon_name}/blender_manifest.toml', legacy_names)
                    self.assertIn('__init__.py', extension_names)
                    self.assertIn('blender_manifest.toml', extension_names)
                    self.assertNotIn(f'{addon_name}/blender_manifest.toml', extension_names)
                    self.assertFalse(any('__pycache__' in name for name in extension_names))
                    self.assertFalse(any(name.endswith('.pyc') for name in extension_names))


if __name__ == '__main__':
    unittest.main()