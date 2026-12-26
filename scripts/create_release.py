"""
Packages the add-ons, and publishes a GitHub release for each version that isn't released yet. This needs the GitHub
command line tool (https://cli.github.com), which is already there in GitHub Actions:

    python scripts/create_release.py

To only create the zip files in the release folder:

    python scripts/create_release.py --package-only
"""
import argparse
import json
import logging
import os
import subprocess
import sys
from pathlib import Path

REPO_FOLDER = Path(__file__).resolve().parent.parent
ADDONS_FOLDER = REPO_FOLDER / 'src' / 'addons'
RELEASE_FOLDER = REPO_FOLDER / 'release'
BLENDER_ADDONS = [
    name.strip() for name in os.environ.get('BLENDER_ADDONS', 'send2ue,ue2rigify').split(',') if name.strip()
]

sys.path.append(str(REPO_FOLDER / 'tests'))
from utils.addon_packager import AddonPackager  # noqa: E402

logger = logging.getLogger(__name__)


def package_addons(output_folder=RELEASE_FOLDER, addons=None):
    """
    Creates the zip files of the add-ons.

    :param str output_folder: The folder for the zip files.
    :param list addons: The names of the add-ons.
    :return list: The packagers of the add-ons.
    """
    packagers = []
    for name in addons or BLENDER_ADDONS:
        packager = AddonPackager(name, ADDONS_FOLDER / name, output_folder)
        logger.info(f'Created "{packager.zip_extension()}"')
        packagers.append(packager)
    return packagers


def run_command(*arguments):
    """
    Runs a command in the repository.

    :param arguments: The program and its arguments.
    :return str: The output of the command.
    """
    return subprocess.run(
        list(map(str, arguments)), cwd=REPO_FOLDER, check=True, stdout=subprocess.PIPE, encoding='utf-8'
    ).stdout.strip()


def run_release_command(command, *arguments):
    """
    Runs a release command of the GitHub command line tool, with the account that is logged in or `GH_TOKEN`.

    :param str command: The name of the release command.
    :param arguments: The arguments of the command.
    :return str: The output of the command.
    """
    # in a fork, the tool would use the repository that it was forked from
    repo = os.environ.get('GITHUB_REPOSITORY') or run_command('git', 'remote', 'get-url', 'origin')
    return run_command('gh', 'release', command, *arguments, '--repo', repo)


def create_release(packager):
    """
    Creates the release of an add-on if there is none yet, and uploads the zip file if the release doesn't have it.

    :param AddonPackager packager: The packager of the add-on.
    """
    title = f'{packager.manifest["name"]} {packager.manifest["version"]}'
    tag = f'{packager.manifest["id"]}-{packager.manifest["version"]}'
    zip_path = packager.get_zip_path()

    releases = json.loads(run_release_command('list', '--limit', 1000, '--json', 'tagName'))
    if tag not in [release['tagName'] for release in releases]:
        logger.info(f'Creating the release "{title}"')
        run_release_command(
            'create', tag, zip_path, '--title', title, '--target', run_command('git', 'rev-parse', 'HEAD'),
            '--notes-file', packager.addon_folder_path / 'release_notes.md'
        )
        return

    assets = json.loads(run_release_command('view', tag, '--json', 'assets'))['assets']
    if zip_path.name in [asset['name'] for asset in assets]:
        logger.info(f'Skipping "{zip_path.name}", because the release "{title}" already has it')
        return
    run_release_command('upload', tag, zip_path)
    logger.info(f'Uploaded "{zip_path.name}" to the release "{title}"')


def main():
    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--package-only', action='store_true', help="Create the zip files, but don't publish them.")
    options = parser.parse_args()

    packagers = package_addons()
    if not options.package_only:
        for packager in packagers:
            create_release(packager)


if __name__ == '__main__':
    main()
