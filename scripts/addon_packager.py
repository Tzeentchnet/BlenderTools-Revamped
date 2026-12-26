#  Copyright Epic Games, Inc. All Rights Reserved.

import fnmatch
import tomllib
import zipfile
from pathlib import Path

MANIFEST_FILE_NAME = 'blender_manifest.toml'


class AddonPackager:
    """
    Makes the zip file that Blender can install as an extension. This gives the same result as
    `blender --command extension build`, but doesn't need Blender.
    """
    def __init__(self, addon_name, addon_folder_path, output_folder):
        self.addon_name = addon_name
        self.addon_folder_path = Path(addon_folder_path)
        self.output_folder = Path(output_folder)
        self.manifest = self.get_manifest()

    def get_manifest(self):
        """
        Reads the manifest.

        :return dict: The content of the manifest.
        """
        manifest_path = self.addon_folder_path / MANIFEST_FILE_NAME
        if not manifest_path.exists():
            raise FileNotFoundError(f'Missing extension manifest: {manifest_path}')
        return tomllib.loads(manifest_path.read_text(encoding='utf-8'))

    def get_zip_path(self):
        """
        Gets the path of the zip file.

        :return Path: The path.
        """
        return self.output_folder / f'{self.addon_name}-{self.manifest["version"]}.zip'

    def is_excluded(self, relative_path):
        """
        Checks if a file is excluded by the manifest.

        :param Path relative_path: The path of the file in the add-on.
        :return bool: Whether the file doesn't belong in the zip file.
        """
        patterns = self.manifest.get('build', {}).get('paths_exclude_pattern', [])
        *folders, _ = relative_path.parts
        for pattern in patterns:
            if pattern.endswith('/'):
                if any(fnmatch.fnmatch(folder, pattern[:-1]) for folder in folders):
                    return True
            elif any(fnmatch.fnmatch(part, pattern) for part in relative_path.parts):
                return True
        return False

    def zip_extension(self):
        """
        Creates the zip file.

        :return Path: The path of the zip file.
        """
        self.output_folder.mkdir(parents=True, exist_ok=True)
        zip_path = self.get_zip_path()
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            for file_path in sorted(self.addon_folder_path.rglob('*')):
                relative_path = file_path.relative_to(self.addon_folder_path)
                if file_path.is_file() and not self.is_excluded(relative_path):
                    zip_file.write(file_path, relative_path.as_posix())
        return zip_path
