"""
Reloads the add-ons in an open Blender after a change to the code. Run this in the Script Editor of Blender.
"""
import os
import sys
from pathlib import Path

import addon_utils
import bpy

REPO_FOLDER = Path(__file__).resolve().parent.parent


def disable_addon(name, default_set=False):
    """
    Disables an add-on and forgets its code, so that the changed files are used the next time.

    :param str name: The module name of the add-on.
    :param bool default_set: Whether to also disable it in the preferences.
    """
    addon_utils.disable(name, default_set=default_set)
    for module_name in list(sys.modules):
        if module_name == name or module_name.startswith(f'{name}.'):
            del sys.modules[module_name]


def reload_addon_source_code(addons):
    """
    Reloads add-ons that are used straight from the source code in this repository. This is the best way to
    work on them, because the paths in the errors are those of the source files.

    :param list addons: The names of the add-ons.
    """
    for name in addons:
        # this shows errors in the console with their traceback, instead of in a dialog
        os.environ[f'{name.upper()}_DEV'] = '1'
        disable_addon(name)
        if not addon_utils.enable(name, default_set=True):
            raise RuntimeError(f'"{name}" could not be enabled. See the console for the error.')


def install_addon_zips(addons, repository='user_default'):
    """
    Packages the add-ons and installs them as extensions. This tests them the way users get them.

    :param list addons: The names of the add-ons.
    :param str repository: The extension repository to install them in.
    """
    sys.path.append(str(REPO_FOLDER / 'scripts'))
    from create_release import package_addons

    for packager in package_addons(addons=addons):
        # the add-on can't be enabled from the source code at the same time
        disable_addon(packager.addon_name, default_set=True)
        bpy.ops.extensions.package_install_files(
            filepath=str(packager.get_zip_path()),
            repo=repository,
            enable_on_install=True
        )
