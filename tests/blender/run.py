"""
Runs the tests that need Blender, but not Unreal:

    blender --background --factory-startup --python-exit-code 1 --python tests/blender/run.py -- [options] [test names]

By default the add-ons are used straight from the source folder. Use `--installed` to test the add-ons that are
installed as extensions instead.
"""
import argparse
import os
import sys
import unittest
from pathlib import Path

import addon_utils
import bpy

FOLDER = Path(__file__).parent
REPO_FOLDER = FOLDER.parents[1]


def enable_addon(name):
    def handle_error(error):
        raise RuntimeError(f'"{name}" could not be enabled') from error

    addon_utils.enable(name, default_set=True, handle_error=handle_error)


def main():
    arguments = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument('--installed', action='store_true')
    parser.add_argument('--addon', choices=['send2ue', 'ue2rigify'], help='Only test one of the add-ons.')
    parser.add_argument('names', nargs='*')
    options = parser.parse_args(arguments)

    # raises errors instead of showing them in a popup, which isn't possible in the background
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(FOLDER))
    prefix = 'bl_ext.user_default.' if options.installed else ''
    if not options.installed:
        sys.path.insert(0, str(REPO_FOLDER / 'src' / 'addons'))
    os.environ['BLENDER_TOOLS_TEST_PREFIX'] = prefix

    enable_addon('rigify')
    addons = [options.addon] if options.addon else ['send2ue', 'ue2rigify']
    for name in addons:
        enable_addon(prefix + name)
    print(f'Testing with Blender {bpy.app.version_string}, Python {sys.version.split()[0]}')

    loader = unittest.TestLoader()
    if options.names:
        suite = loader.loadTestsFromNames(options.names)
    else:
        suite = loader.discover(str(FOLDER), pattern=f'test_{options.addon or ""}*.py')
    result = unittest.TextTestRunner(stream=sys.stdout, verbosity=2).run(suite)

    for name in reversed(addons):
        addon_utils.disable(prefix + name)
    if not result.wasSuccessful() or not result.testsRun:
        raise SystemExit(1)


main()
