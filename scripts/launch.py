"""
Launches Blender or Unreal for development, with the add-ons straight from the source code:

    python scripts/launch.py blender 5.3 [--debug]
    python scripts/launch.py unreal 5.8 [--debug]

Set `BLENDER_EXE_PATH` or `UNREAL_EXE_PATH`, for example in a `.env` file in the root of the repository, if they are
not installed in the default location.
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

REPO_FOLDER = Path(__file__).resolve().parent.parent
RESOURCES_FOLDER = REPO_FOLDER / 'scripts' / 'resources'
UNREAL_PROJECT = REPO_FOLDER / 'tests' / 'test_files' / 'unreal_projects' / 'test01' / 'test01.uproject'


def load_environment_file(file_path):
    """
    Adds the variables from a `.env` file, without replacing the ones that are already set.
    """
    if not file_path.exists():
        return
    for line in file_path.read_text(encoding='utf-8').splitlines():
        name, separator, value = line.partition('=')
        if separator and not name.strip().startswith('#'):
            os.environ.setdefault(name.strip(), value.strip().strip('"\''))


def get_python_version(app, version):
    """
    Gets the version of Python that is inside the application. Only packages for the same version work in it.
    """
    if app == 'blender' and tuple(map(int, version.split('.'))) >= (5, 1):
        return '3.13'
    return '3.11'


def get_site_packages(app, version):
    """
    Gets the folder with the Python packages that are needed for debugging.
    """
    python_version = get_python_version(app, version)
    folder = REPO_FOLDER / f'.py{python_version}-venv'
    for site_packages in (
        folder / 'Lib' / 'site-packages',
        folder / 'lib' / f'python{python_version}' / 'site-packages'
    ):
        if site_packages.exists():
            return site_packages
    sys.exit(
        f'Debugging {app} {version} needs "debugpy" for Python {python_version}. Install it like this:\n'
        f'    <path to python {python_version}> -m venv "{folder}"\n'
        f'    "{folder / ("Scripts" if os.name == "nt" else "bin") / "python"}" -m pip install debugpy'
    )


def get_executable(app, version):
    """
    Gets the path of the application.
    """
    variable = f'{app.upper()}_EXE_PATH'
    if os.environ.get(variable):
        path = Path(os.environ[variable])
    elif sys.platform == 'win32' and app == 'blender':
        path = Path(rf'C:\Program Files\Blender Foundation\Blender {version}\blender.exe')
    elif sys.platform == 'win32':
        path = Path(rf'C:\Program Files\Epic Games\UE_{version}\Engine\Binaries\Win64\UnrealEditor.exe')
    else:
        sys.exit(f'Set the environment variable {variable} to the path of {app}.')

    if not path.exists():
        sys.exit(f'There is no {app} at "{path}". Set the environment variable {variable} to its path.')
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('app', choices=['blender', 'unreal'])
    parser.add_argument('version', help='For example 5.3')
    parser.add_argument('--debug', nargs='?', const='yes', default='no', choices=['yes', 'no'])
    options = parser.parse_args()

    load_environment_file(REPO_FOLDER / '.env')

    python_paths = []
    if options.debug == 'yes':
        python_paths.append(str(get_site_packages(options.app, options.version)))

    environment = {**os.environ, 'PYTHONUNBUFFERED': '1'}
    executable = get_executable(options.app, options.version)
    if options.app == 'blender':
        python_paths.append(str(REPO_FOLDER / 'scripts'))
        environment['BLENDER_DEBUGGING_ON'] = options.debug
        environment['PYTHONPATH'] = os.pathsep.join(python_paths)
        command = [executable, '--python-use-system-env', '--python', RESOURCES_FOLDER / 'blender' / 'startup.py']
    else:
        # Unreal runs the init_unreal.py in each of these folders when it starts
        python_paths.append(str(RESOURCES_FOLDER / 'unreal'))
        environment['UNREAL_DEBUGGING_ON'] = options.debug
        environment['UE_PYTHONPATH'] = os.pathsep.join(python_paths)
        project = os.environ.get('UNREAL_PROJECT_PATH') or UNREAL_PROJECT
        command = [executable, project, '-stdout', '-nopause', '-forcelogflush', '-verbose']

    sys.exit(subprocess.run([str(part) for part in command], env=environment).returncode)


if __name__ == '__main__':
    main()
