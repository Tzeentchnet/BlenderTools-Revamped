"""
Runs the integration tests with the Blender and Unreal that are installed on this computer:

    python tests/run_integration.py --blender path/to/blender --unreal path/to/UnrealEditor-Cmd [--jobs 2] [test names]

Everything runs in the background, with its own copy of the test files and settings. So this doesn't touch your
projects, or a Blender and Unreal that are already open. Without test names, all integration tests are run.
"""
import argparse
import ast
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

TESTS_FOLDER = Path(__file__).resolve().parent
REPO_FOLDER = TESTS_FOLDER.parent
START_TIMEOUT = 600

# The tests import the code of the add-on, which needs `bpy`. So they run in a Blender of their own, that uses the
# other Blender and Unreal over the network
CLIENT_CODE = '''
import sys, unittest
folders, names = {folders!r}, {names!r}
sys.path[:0] = folders
result = unittest.TextTestRunner(stream=sys.stdout, verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(names))
sys.stdout.flush()
if not result.wasSuccessful() or not result.testsRun:
    raise SystemExit(1)
'''


def get_test_names():
    """
    Gets the names of all integration tests, without the ones that a class inherits only to skip them.
    """
    classes, names = {}, []
    files = [TESTS_FOLDER / 'utils' / 'base_test_case.py', *sorted(TESTS_FOLDER.glob('test_send2ue_*.py'))]
    for file_path in files:
        for node in ast.parse(file_path.read_text(encoding='utf-8')).body:
            if isinstance(node, ast.ClassDef):
                classes[node.name] = (file_path.stem, node)

    def get_methods(class_name):
        if class_name not in classes:
            return {}
        methods = {}
        node = classes[class_name][1]
        for base in reversed(node.bases):
            methods.update(get_methods(ast.unparse(base)))
        for item in node.body:
            if isinstance(item, ast.FunctionDef) and item.name.startswith('test'):
                methods[item.name] = 'unittest.skip' in [ast.unparse(decorator) for decorator in item.decorator_list]
        return methods

    for class_name, (module_name, node) in classes.items():
        # the base classes have no working tests, and test cases without one don't need Blender and Unreal
        if class_name.endswith('Base') or not module_name.startswith('test_'):
            continue
        if any(ast.unparse(base) in classes for base in node.bases):
            names.extend(
                f'{module_name}.{class_name}.{name}' for name, is_skipped in get_methods(class_name).items()
                if not is_skipped
            )
    return names


def get_free_port():
    """
    Gets a port that nothing uses yet.
    """
    with socket.socket() as test_socket:
        test_socket.bind(('127.0.0.1', 0))
        return test_socket.getsockname()[1]


def wait_for_port(port, process, name):
    """
    Waits until the server is ready.
    """
    end_time = time.time() + START_TIMEOUT
    while time.time() < end_time:
        if process.poll() is not None:
            raise RuntimeError(f'{name} was closed with exit code {process.returncode}')
        with socket.socket() as test_socket:
            test_socket.settimeout(1)
            if test_socket.connect_ex(('127.0.0.1', port)) == 0:
                return
        time.sleep(1)
    raise RuntimeError(f'{name} did not start in {START_TIMEOUT} seconds')


def remove_folder(folder):
    """
    Removes a folder. On Windows this can fail for a moment after the programs that used the files are closed.
    """
    for _ in range(20):
        shutil.rmtree(folder, ignore_errors=True)
        if not folder.exists():
            return
        time.sleep(0.5)
    print(f'"{folder}" could not be removed')


class Job:
    """
    Runs a part of the tests with its own Blender and Unreal.
    """
    def __init__(self, folder, names, options):
        self.folder = folder
        self.names = names
        self.options = options
        self.environment = {}
        self.processes = []
        self.servers = []
        self.client = None

    def start_process(self, name, command, environment):
        """
        Starts a program, and writes its output to a log file.
        """
        log_file = open(self.folder / f'{name}.log', 'w', encoding='utf-8')
        process = subprocess.Popen(
            [str(part) for part in command],
            stdin=subprocess.DEVNULL,
            stdout=log_file,
            stderr=subprocess.STDOUT,
            env={**os.environ, **{key: str(value) for key, value in environment.items()}}
        )
        self.processes.append(process)
        return process

    def start_servers(self):
        """
        Starts Blender and Unreal, which takes about a minute.
        """
        test_files = self.folder / 'tests' / 'test_files'
        shutil.copytree(
            TESTS_FOLDER / 'test_files',
            test_files,
            ignore=shutil.ignore_patterns('Intermediate', 'Saved', 'DerivedDataCache')
        )
        project = next(test_files.rglob('*.uproject'))
        temp_folder = self.folder / 'temp'
        temp_folder.mkdir()
        blender_port, unreal_port = get_free_port(), get_free_port()
        self.environment = {
            'TEST_ENVIRONMENT': 1,
            'SEND2UE_DEV': 1,
            'PYTHONDONTWRITEBYTECODE': 1,
            'BLENDER_PORT': blender_port,
            'UNREAL_PORT': unreal_port,
            'TEST_FOLDER': (self.folder / 'tests').as_posix(),
            'RPC_TRACEBACK_FILE': self.folder / 'traceback.log',
            'RPC_TIME_OUT': 120,
            # the add-on exports to the temp folder, which must not be shared with another job or an open Blender
            **{name: temp_folder for name in ('TEMP', 'TMP', 'TMPDIR')}
        }
        scripts = REPO_FOLDER / 'scripts' / 'resources'

        cache = {'UE-LocalDataCachePath': self.options.cache} if self.options.cache else {}
        unreal = self.start_process('unreal', [
            self.options.unreal, project, '-unattended', '-nopause', '-nullrhi', '-nosplash', '-stdout',
            '-FullStdOutLogOutput', '-noloadstartuppackages', f'-userdir={self.folder / "unreal_user"}',
            # Without these, Unreal adds the test project to the recent projects of the user, where it replaces others
            '-enginesaveddirsuffix=BlenderToolsTests',
            f'-dpcvars=r.Editor.ProjectEditorRecordsFile={(self.folder / "unreal_records.json").as_posix()}',
            f'-ExecutePythonScript={scripts / "unreal" / "init_unreal.py"}'
        ], {**self.environment, **cache, 'RPC_PORT': unreal_port})
        blender = self.start_process('blender', [
            self.options.blender, '--background', '--factory-startup', '--python-exit-code', 1,
            '--python', scripts / 'blender' / 'startup.py'
        ], {**self.environment, 'RPC_PORT': blender_port, 'BLENDER_USER_RESOURCES': self.folder / 'blender_user'})

        self.servers = [('Blender', blender_port, blender), ('Unreal', unreal_port, unreal)]

    def start_tests(self):
        """
        Waits for Blender and Unreal, and starts the tests.
        """
        for name, port, process in self.servers:
            wait_for_port(port, process, name)

        client_path = self.folder / 'client.py'
        client_path.write_text(CLIENT_CODE.format(
            folders=[
                str(TESTS_FOLDER),
                str(REPO_FOLDER / 'src' / 'addons'),
                str(REPO_FOLDER / 'src' / 'addons' / 'send2ue' / 'dependencies')
            ],
            names=self.names
        ), encoding='utf-8')
        self.client = self.start_process('tests', [
            self.options.blender, '--background', '--factory-startup', '--python-exit-code', 1, '--python', client_path
        ], {**self.environment, 'BLENDER_USER_RESOURCES': self.folder / 'client_user'})

    def stop(self):
        """
        Closes the programs that this job has started.
        """
        for process in reversed(self.processes):
            if process.poll() is None:
                process.kill()
                process.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--blender', required=True, type=Path)
    parser.add_argument('--unreal', required=True, type=Path)
    parser.add_argument('--jobs', type=int, default=1, help='How many pairs of Blender and Unreal to run at once.')
    parser.add_argument('--cache', type=Path, help='A folder for the derived data of Unreal, to start faster.')
    parser.add_argument('--output', type=Path, help='A folder to keep the logs in.')
    parser.add_argument('names', nargs='*')
    options = parser.parse_args()

    names = options.names or get_test_names()
    folder = Path(tempfile.mkdtemp(prefix='blender_tools_integration_'))
    jobs = []
    try:
        for index in range(min(options.jobs, len(names))):
            job_folder = folder / f'job_{index + 1}'
            job_folder.mkdir()
            jobs.append(Job(job_folder, names[index::options.jobs], options))
        for job in jobs:
            job.start_servers()
        for job in jobs:
            job.start_tests()
        failed = 0
        for job in jobs:
            failed += job.client.wait() != 0
            print((job.folder / 'tests.log').read_text(encoding='utf-8', errors='replace'))
    finally:
        for job in jobs:
            job.stop()
        if options.output:
            for log_file in folder.rglob('*.log'):
                if log_file.parent.parent == folder:
                    target = options.output / log_file.parent.name / log_file.name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy(log_file, target)
        remove_folder(folder)
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
