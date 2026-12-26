# Copyright (c) 2026 TzeentchNet. Licensed under the MIT License.
"""
Lets extension files use `from send2ue.core.extension import ExtensionBase`.

Blender installs the add-on under a name like `bl_ext.user_default.send2ue`, so there is no `send2ue` module to import
from. Adding the folder to `sys.path` would import a second copy of all code, and Blender reports it as a violation of
the rules for extensions. Instead `send2ue` and everything below it is resolved to the modules that are really loaded.
"""

import importlib
import sys
from importlib.abc import Loader, MetaPathFinder
from importlib.machinery import ModuleSpec
from types import ModuleType

from .. import __package__ as base_package

PUBLIC_NAME = 'send2ue'


class PublicModuleFinder(MetaPathFinder, Loader):
    """
    Finds modules by their public name.
    """
    def find_spec(self, fullname, path=None, target=None):
        if fullname == PUBLIC_NAME or fullname.startswith(f'{PUBLIC_NAME}.'):
            return ModuleSpec(fullname, self, is_package=True)
        return None

    def create_module(self, spec):
        actual_module = importlib.import_module(base_package + spec.name.removeprefix(PUBLIC_NAME))
        module = ModuleType(spec.name, actual_module.__doc__)

        def get_attribute(name):
            # Blender checks the `__file__` of modules to find the ones that break the rules
            if name.startswith('__'):
                raise AttributeError(f'module {spec.name!r} has no attribute {name!r}')
            # always read from the loaded module, so that values never get out of date
            return getattr(actual_module, name)

        module.__getattr__ = get_attribute
        module.__dir__ = lambda: dir(actual_module)
        module.__all__ = [name for name in dir(actual_module) if not name.startswith('_')]
        return module

    def exec_module(self, module):
        pass


_finder = PublicModuleFinder()


def register():
    """
    Makes the public names available.
    """
    # there is nothing to do when the source code is used directly, since the add-on then already has the public name
    if base_package != PUBLIC_NAME and _finder not in sys.meta_path:
        # there can still be one from before the add-on was reloaded
        unregister()
        sys.meta_path.insert(0, _finder)


def unregister():
    """
    Removes the public names.
    """
    for finder in list(sys.meta_path):
        if type(finder).__name__ == PublicModuleFinder.__name__:
            sys.meta_path.remove(finder)
            unload_modules()


def unload_modules():
    """
    Removes the modules that were imported by their public name.
    """
    for name in list(sys.modules):
        if name == PUBLIC_NAME or name.startswith(f'{PUBLIC_NAME}.'):
            del sys.modules[name]
