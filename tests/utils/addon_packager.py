#  Copyright Epic Games, Inc. All Rights Reserved.

import os
import shutil
import logging
import ast
import sys

try:
    import bpy
    import addon_utils
except ImportError:
    pass


IGNORE_PATTERNS = [
    "__pycache__",
    "*.pyc"
]
MANIFEST_FILE_NAME = "blender_manifest.toml"


class AddonPackager:

    def __init__(self, addon_name, addon_folder_path, output_folder):
        """
        Initializes the class and sets the addon module name.
        """
        self.addon_name = addon_name
        self.addon_folder_path = addon_folder_path
        self.output_folder = output_folder

    @staticmethod
    def get_dict_from_python_file(python_file, dict_name):
        """
        Gets the first dictionary from the given file that matches the given variable name.

        :param object python_file: A file object to read from.
        :param str dict_name: The variable name of a dictionary.
        :return dict: The value of the dictionary.
        """
        tree = ast.parse(python_file.read())

        for item in tree.body:
            if not isinstance(item, ast.Assign):
                continue
            for target in item.targets:
                if isinstance(target, ast.Name) and target.id == dict_name:
                    return ast.literal_eval(item.value)
        return {}

    def get_addon_version_number(self, addon_folder_path):
        """
        Gets the version number from the addons bl_info

        :param str addon_folder_path: The path to the addon folder.
        :return str: The version of the addon.
        """
        with open(os.path.join(addon_folder_path, '__init__.py'), encoding='utf-8') as addon_init:
            bl_info = self.get_dict_from_python_file(addon_init, 'bl_info')
        version_numbers = [str(number) for number in bl_info['version']]
        version_number = '.'.join(version_numbers)
        return version_number

    def get_addon_zip_path(self):
        """
        Gets the path to the addons zip file.

        :return str: The full path to the released zip file.
        """
        # get the versioned addon paths
        version_number = self.get_addon_version_number(self.addon_folder_path)
        addon_zip_file = f'{self.addon_name}_{version_number}.zip'
        output_folder_path = os.path.join(self.output_folder, addon_zip_file)
        if not os.path.exists(os.path.dirname(output_folder_path)):
            os.makedirs(os.path.dirname(output_folder_path))

        return output_folder_path

    def get_extension_zip_path(self):
        """
        Gets the path to the Blender extension zip file.

        :return str: The full path to the extension zip file.
        """
        version_number = self.get_addon_version_number(self.addon_folder_path)
        addon_zip_file = f'{self.addon_name}_extension_{version_number}.zip'
        output_folder_path = os.path.join(self.output_folder, addon_zip_file)
        if not os.path.exists(os.path.dirname(output_folder_path)):
            os.makedirs(os.path.dirname(output_folder_path))

        return output_folder_path

    @staticmethod
    def set_folder_contents_permissions(folder_path, permission_level):
        """
        Goes through all files and folders contained in the folder and modifies their permissions to
        the given permissions.

        :param str folder_path: The full path to the folder you would like to modify permissions on.
        :param octal permission_level: The octal permissions value.
        """
        for root, directories, files in os.walk(folder_path):
            for directory in directories:
                os.chmod(os.path.join(root, directory), permission_level)
            for file in files:
                os.chmod(os.path.join(root, file), permission_level)

    def copy_addon(self):
        """
        Copy the addon.
        """
        destination = os.path.join(self.output_folder, self.addon_name)

        logging.info(f'Copying addon "{self.addon_folder_path}" to "{destination}"')

        # change the permissions to allow the folders contents to be modified.
        if sys.platform == 'win32':
            self.set_folder_contents_permissions(os.path.join(self.addon_folder_path, os.pardir), 0o777)

        shutil.rmtree(destination, ignore_errors=True)
        shutil.copytree(self.addon_folder_path, destination, ignore=shutil.ignore_patterns('*pyc'))

        # change the permissions to allow the folders contents to be modified.
        if sys.platform == 'win32':
            self.set_folder_contents_permissions(os.path.join(self.output_folder, os.pardir), 0o777)

    def zip_addon(self):
        """
        Zips up the addon.
        """
        logging.info(f'zipping addon "{self.addon_name}" to "{self.output_folder}"')
        # get the folder paths
        versioned_zip_file_path = self.get_addon_zip_path()
        versioned_folder_path = versioned_zip_file_path.replace('.zip', '')

        # change the permissions to allow the folders contents to be modified.
        if sys.platform == 'win32':
            self.set_folder_contents_permissions(os.path.join(self.addon_folder_path, os.pardir), 0o777)

        # remove the existing zip archive
        if os.path.exists(versioned_zip_file_path):
            try:
                os.remove(versioned_zip_file_path)
            except PermissionError:
                logging.warning(f'Could not delete {versioned_folder_path}!')

        # copy the addon module in to the versioned directory with its addon module name as a sub directory
        shutil.copytree(
            self.addon_folder_path,
            os.path.join(versioned_folder_path, self.addon_name),
            ignore=shutil.ignore_patterns(*IGNORE_PATTERNS)
        )

        # make a zip archive of the copied folder
        shutil.make_archive(versioned_folder_path, 'zip', versioned_folder_path)

        # remove the copied directory
        shutil.rmtree(versioned_folder_path)

        # return the full path to the zip file
        return versioned_zip_file_path

    def zip_extension(self):
        """
        Zips up the addon as a Blender extension package.
        """
        manifest_path = os.path.join(self.addon_folder_path, MANIFEST_FILE_NAME)
        if not os.path.exists(manifest_path):
            raise FileNotFoundError(f'Missing extension manifest: {manifest_path}')

        logging.info(f'zipping extension "{self.addon_name}" to "{self.output_folder}"')

        versioned_zip_file_path = self.get_extension_zip_path()
        versioned_folder_path = versioned_zip_file_path.replace('.zip', '')

        if sys.platform == 'win32':
            self.set_folder_contents_permissions(os.path.join(self.addon_folder_path, os.pardir), 0o777)

        if os.path.exists(versioned_zip_file_path):
            try:
                os.remove(versioned_zip_file_path)
            except PermissionError:
                logging.warning(f'Could not delete {versioned_folder_path}!')

        shutil.rmtree(versioned_folder_path, ignore_errors=True)
        shutil.copytree(
            self.addon_folder_path,
            versioned_folder_path,
            ignore=shutil.ignore_patterns(*IGNORE_PATTERNS)
        )

        shutil.make_archive(versioned_folder_path, 'zip', versioned_folder_path)
        shutil.rmtree(versioned_folder_path)

        return versioned_zip_file_path

    def install_addon(self):
        """
        Installs the given addons from the release folder.
        """
        zip_file_path = self.get_addon_zip_path()

        # install addon if it isn't installed
        if not self.is_addon_installed(self.addon_name):
            bpy.ops.preferences.addon_install(filepath=zip_file_path)

        # enable addon if it is disabled
        if self.addon_name not in bpy.context.preferences.addons.keys():
            bpy.ops.preferences.addon_enable(module=self.addon_name)

    @staticmethod
    def is_addon_installed(module_name):
        """
        Checks if the given addon module is currently installed.

        :param str module_name: The addon module name.
        :return bool: True or False depending on whether the addon exists.
        """
        return module_name in [module.bl_info.get('name') for module in addon_utils.modules()]

