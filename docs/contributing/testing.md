# Testing

There are three groups of tests. Start with the first one, since it is the fastest.

| Group | Needs | Takes about |
| --- | --- | --- |
| [Python](#python) | Python 3.11 or newer | 10 seconds |
| [Blender](#blender) | Blender 5.0 or newer | 1 minute for each add-on |
| [Blender and Unreal](#blender-and-unreal) | Blender, and Unreal 5.7 or newer | 5 to 10 minutes |

The first two run on GitHub for every pull request, with Blender 5.0, 5.1, 5.2 and 5.3.

## Python

These test the packages, the settings, and the connection between Blender and Unreal, without either of them.

```shell
python -m unittest discover --start-directory tests --pattern "test_addon_manifests.py"
python -m unittest discover --start-directory tests --pattern "test_send2ue_utilities.py"
python -m unittest discover --start-directory tests --pattern "test_unreal_api_audit.py"
python -m unittest discover --start-directory tests/unit
```

## Blender

These test everything in UE to Rigify, and the part of Send to Unreal that writes files.

```shell
blender --background --factory-startup --python-exit-code 1 --python tests/blender/run.py -- --addon ue2rigify
blender --background --factory-startup --python-exit-code 1 --python tests/blender/run.py -- --addon send2ue
```

Add names to only run some of the tests, for example `test_ue2rigify.TestBaking`. With `--installed`, the tests use the extensions that are installed in Blender instead of the source code.

## Blender and Unreal

This starts Blender and Unreal in the background, runs the integration tests of Send to Unreal, and closes them again:

```shell
python tests/run_local.py --blender path/to/blender --unreal path/to/UnrealEditor-Cmd
```

It uses its own copy of the test files, settings, temporary folder and ports. So a Blender or Unreal that is already open isn't touched.

| Option | Use |
| --- | --- |
| `test_send2ue_cubes.TestSend2UeCubes` | Names of tests to run. The default is all of them. |
| `--jobs 2` | Runs several pairs of Blender and Unreal at once. Each pair needs about 4 GB of memory. |
| `--cache folder` | Keeps the derived data of Unreal, so that it starts faster the next time. |
| `--output folder` | Keeps the logs of Blender, Unreal, and the tests. |

The integration tests can also run in open applications or in containers.

### Testing Against Open App Instances
1. Open the Blender version targeted by the branch.
1. Open your Unreal Project in the Unreal Engine version targeted by the branch and make sure `remote execution` is enabled.
1. Install the addons.
1. Start the RPC server `Pipeline > Utilities > Start RPC Servers`.
1. Install the requirements with `pip install -r requirements.txt`.

```shell
cd ./tests
python run_tests.py
```
Testing should begin.

### Testing Against Docker Containers
The containers are Linux. The images of Poly Hammer need a login, so the workflow for them only runs when it is started by hand with the `integration` option. By default, the test runner uses the `ghcr.io/poly-hammer` image repository and builds image tags from `BLENDER_VERSION` and `UNREAL_VERSION`.

!!! tip "Windows users"

   Install [Windows Subsystem for Linux](https://learn.microsoft.com/en-us/windows/wsl/install). The Microsoft guide installs Ubuntu by default; choose another distribution only if your Docker setup requires it.

1. Install [Docker](https://docs.docker.com/get-docker/).
1. Install the optional Python Docker SDK dependency.
```shell
pip install -r requirements-container.txt
```
1. Make sure docker is working by running `docker images`.
1. Set the environment variable `DOCKER_ENVIRONMENT=yes`.
1. Set `GITHUB_USERNAME` and `GITHUB_TOKEN` if your local Docker client needs authenticated access to pull the default `ghcr.io/poly-hammer` images.
```shell
set GITHUB_USERNAME=your-github-user
set GITHUB_TOKEN=your-personal-access-token
set DOCKER_ENVIRONMENT=yes
set BLENDER_VERSION=5.2
set UNREAL_VERSION=5.8
cd ./tests
python run_tests.py
```

Testing should begin.
!!! tip "Image pull time"

   If you don't have the Docker images already pulled this can take a while to pull the images.


### View Test Results
The tests will run for a while and when they finish you should receive output like this indicating there were no failures.
```text
----------------------------------------------------------------------
Ran 74 tests in 917.496s

OK (skipped=30)

Generating XML reports...
```

#### XUnit Files
The test runner will also output the results as xunit files to the `./tests/results` folder.

A handy cli tool for viewing xml unittest results is [xunit-viewer](https://www.npmjs.com/package/xunit-viewer).
If you wish you can install it and run:
```shell
xunit-viewer -r ./results
```
A `index.html` should now be available to view in the `tests` folder.


### Environment Variables
The `run_tests.py` script can be customized with environment variables. You probably won't ever need to modify these
from their defaults, however, since there are so many unit tests, targeting specific files with the `EXCLUSIVE_TEST_FILES` or
specific cases with `EXCLUSIVE_TESTS` can be beneficial.


| Variables | Description                                                                                                                                                                                                                                                                                                                    | Default                                                                   |
| -------------- |--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------|
| `DOCKER_ENVIRONMENT` | Whether to run the in the container test environment                                                                                                                                                                                                                                                                           | If no value is set, testing will run on the host                          |
| `EXCLUSIVE_TEST_FILES` | Whether to run tests exclusively on this list of test files. Comma seperated list.                                                                                                                                                                                                                                             | Runs all tests files by default                                           |
| `EXCLUSIVE_TESTS` | Whether to run tests exclusively on this list of test names. Comma seperated list.                                                                                                                                                                                                                                             | Runs all tests cases by default                                           |
| `REMOVE_CONTAINERS` | Whether to shutdown and remove the containers after testing. Testing will be faster if the containers don't have to restart                                                                                                                                                                                                    | `True` by default. Leave blank if you want the containers to keep running |
| `BLENDER_ADDONS` | A comma seperated list of the addons to test                                                                                                                                                                                                                                                                                   | `send2ue,ue2rigify`                                                       |
| `BLENDER_VERSION` | The Blender version under test. Container tags default to this version unless `BLENDER_IMAGE_TAG` is set.                                                                                                                                                                                                                       | `5.2`                                                                     |
| `UNREAL_VERSION` | The Unreal Engine version under test. Container tags default to this version unless `UNREAL_IMAGE_TAG` is set.                                                                                                                                                                                                                  | `5.8`                                                                     |
| `BLENDER_IMAGE_REPOSITORY` | The Blender container image repository.                                                                                                                                                                                                                                                                                  | `ghcr.io/poly-hammer`                                                     |
| `BLENDER_IMAGE_TAG` | The Blender container image tag.                                                                                                                                                                                                                                                                                               | `blender-linux:<BLENDER_VERSION>`                                         |
| `UNREAL_IMAGE_REPOSITORY` | The Unreal container image repository.                                                                                                                                                                                                                                                                                    | `ghcr.io/poly-hammer`                                                     |
| `UNREAL_IMAGE_TAG` | The Unreal container image tag.                                                                                                                                                                                                                                                                                                | `unreal-linux:<UNREAL_VERSION>`                                           |
| `GITHUB_USERNAME` | Optional registry username for authenticated image pulls.                                                                                                                                                                                                                                                                       | `None`                                                                    |
| `GITHUB_TOKEN` | Optional registry token for authenticated image pulls.                                                                                                                                                                                                                                                                          | `None`                                                                    |
| `BLENDER_PORT`     | The port blender communicates on                                                                                                                                                                                                                                                                                               | `9997` on host `8997` for container                                       |
| `UNREAL_PORT`     | The port unreal communicates on                                                                                                                                                                                                                                                                                                | `9998` on host `8998` for container                                       |
| `HOST_REPO_FOLDER`     | The path on disk to the repo                                                                                                                                                                                                                                                                                                   | The repo folder relative to the current working directory                 |
| `CONTAINER_REPO_FOLDER`     | The path in the container where the repo is mounted                                                                                                                                                                                                                                                                            | `/tmp/blender_tools/`                                                     |
| `HOST_TEST_FOLDER`     | The path on disk to the repo tests folder                                                                                                                                                                                                                                                                                      | The current working directory                                             |
| `CONTAINER_TEST_FOLDER`     | The path in the container where the repo tests folder is mounted                                                                                                                                                                                                                                                               | `/tmp/blender_tools/tests`                                                |
| `RPC_TIME_OUT` | When running a Non-Blocking server, the is a timeout value for command execution. If a command has been sent from the client, the server will try to give the client the response up until 20 seconds has passed. Once the response or timeout has been reached, the server will let the event loop of the DCC continue again. | `20`                                                                      |
| `RPC_EXECUTION_HISTORY_FILE` | Lets you specify a file path to write out the python execution history by the rpc module. This is useful for debugging.                                                                                                                                                                                                        | `None`                                                                    |
