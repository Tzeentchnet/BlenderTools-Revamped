import ast
import re
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
ADDONS_ROOT = REPO_ROOT / 'src' / 'addons'
sys.path.append(str(REPO_ROOT / 'scripts'))

from addon_packager import AddonPackager  # noqa: E402

ADDONS = {
    'send2ue': {
        'name': 'Send to Unreal',
        'tags': {'Import-Export'},
        'permissions': {'files', 'network'},
    },
    'ue2rigify': {
        'name': 'UE to Rigify',
        'tags': {'Animation', 'Rigging'},
        'permissions': {'files'},
    },
}
# extensions can't import from each other, so both add-ons have a copy
SHARED_FILES = ['core/actions.py', 'core/features.py']


class TestAddonManifests(unittest.TestCase):
    def setUp(self):
        output_folder = tempfile.TemporaryDirectory()
        self.addCleanup(output_folder.cleanup)
        self.packagers = {
            name: AddonPackager(name, ADDONS_ROOT / name, output_folder.name) for name in ADDONS
        }

    def test_metadata(self):
        for name, expected in ADDONS.items():
            with self.subTest(addon=name):
                manifest = self.packagers[name].manifest
                self.assertEqual(manifest['schema_version'], '1.0.0')
                self.assertEqual(manifest['id'], name)
                self.assertEqual(manifest['type'], 'add-on')
                self.assertEqual(manifest['name'], expected['name'])
                self.assertEqual(manifest['blender_version_min'], '5.0.0')
                self.assertEqual(manifest['website'], f'https://github.com/Tzeentchnet/BlenderTools-Revamped/tree/main/docs/{name}')
                self.assertEqual(manifest['maintainer'], 'TzeentchNet')
                self.assertEqual(manifest['license'], ['SPDX:MIT'])
                # the license asks to keep the first one
                self.assertEqual(manifest['copyright'], ['2020-2024 Epic Games, Inc.', '2026 TzeentchNet'])
                self.assertEqual(set(manifest['tags']) & expected['tags'], expected['tags'])
                self.assertEqual(set(manifest['permissions']), expected['permissions'])

    def test_texts_follow_the_rules_of_blender(self):
        for name, packager in self.packagers.items():
            for text in [packager.manifest['tagline'], *packager.manifest['permissions'].values()]:
                with self.subTest(addon=name, text=text):
                    self.assertLessEqual(len(text), 64)
                    self.assertRegex(text, r'[\w)]$')

    def test_release_notes_are_for_this_version(self):
        for name, packager in self.packagers.items():
            with self.subTest(addon=name):
                notes = (ADDONS_ROOT / name / 'release_notes.md').read_text(encoding='utf-8')
                self.assertIn(packager.manifest['version'], notes)

    def test_there_is_only_one_source_for_the_metadata(self):
        for name in ADDONS:
            tree = ast.parse((ADDONS_ROOT / name / '__init__.py').read_text(encoding='utf-8'))
            names = [
                target.id for node in tree.body if isinstance(node, ast.Assign)
                for target in node.targets if isinstance(target, ast.Name)
            ]
            self.assertNotIn('bl_info', names)

    def test_package(self):
        for name, packager in self.packagers.items():
            with self.subTest(addon=name):
                zip_path = packager.zip_extension()
                self.assertEqual(zip_path.name, f'{name}-{packager.manifest["version"]}.zip')
                with zipfile.ZipFile(zip_path) as zip_file:
                    names = set(zip_file.namelist())
                self.assertLessEqual({'__init__.py', 'blender_manifest.toml'}, names)
                self.assertFalse([name for name in names if re.search(r'__pycache__|\.pyc$|(^|/)\.', name)])
                files = {
                    path.relative_to(ADDONS_ROOT / name).as_posix() for path in (ADDONS_ROOT / name).rglob('*')
                    if path.is_file() and path.suffix != '.pyc'
                }
                self.assertEqual(names, files)

    def test_shared_files_are_identical(self):
        for file_name in SHARED_FILES:
            with self.subTest(file=file_name):
                texts = {(ADDONS_ROOT / name / file_name).read_text(encoding='utf-8') for name in ADDONS}
                self.assertEqual(len(texts), 1)


if __name__ == '__main__':
    unittest.main()
