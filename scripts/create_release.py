"""
Packages the add-ons, and publishes a GitHub release for each version that isn't released yet:

    python scripts/create_release.py

To only create the zip files in the release folder:

    python scripts/create_release.py --package-only
"""
import argparse
import logging
import os
import sys
from datetime import datetime, timezone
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


def create_release(repo, packager):
    """
    Creates the release of an add-on if there is none yet, and uploads the zip file if the release doesn't have it.

    :param object repo: The GitHub repository.
    :param AddonPackager packager: The packager of the add-on.
    """
    title = f'{packager.manifest["name"]} {packager.manifest["version"]}'
    zip_path = packager.get_zip_path()

    release = next((release for release in repo.get_releases() if release.title == title), None)
    if release:
        logger.info(f'Using the existing release "{title}"')
    else:
        logger.info(f'Creating the release "{title}"')
        release = repo.create_git_release(
            name=title,
            message=(packager.addon_folder_path / 'release_notes.md').read_text(encoding='utf-8'),
            tag=datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')
        )

    if zip_path.name in [asset.name for asset in release.get_assets()]:
        logger.info(f'Skipping "{zip_path.name}", because the release already has it')
        return

    release.upload_asset(path=str(zip_path), name=zip_path.name, content_type='application/zip')
    logger.info(f'Uploaded "{zip_path.name}"')


def main():
    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--package-only', action='store_true', help="Create the zip files, but don't publish them.")
    options = parser.parse_args()

    packagers = package_addons()
    if options.package_only:
        return

    from github import Auth, Github
    repo = Github(auth=Auth.Token(os.environ['GITHUB_TOKEN'])).get_repo(os.environ['REPO'])
    for packager in packagers:
        create_release(repo, packager)


if __name__ == '__main__':
    main()
