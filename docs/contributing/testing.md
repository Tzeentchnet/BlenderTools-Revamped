# Testing
Testing can be done locally with your open Blender and Unreal Editor instances or with [Docker](https://docs.docker.com/get-docker/) containers. First install the base requirements.

```shell
pip install -r requirements.txt
```

For the current Blender 5 and Unreal Engine 5.7 validation state, check the
[baseline failure register](../architecture/ue57-blender5-upgrade-plan.md#baseline-failure-register-2026-05-17) and
[verification checklist](../architecture/ue57-blender5-upgrade-plan.md#verification-checklist) before treating a failed integration run as a new regression.

## Testing Against Open App Instances
1. Open the Blender version targeted by the branch.
1. Open your Unreal Project in the Unreal Engine version targeted by the branch and make sure `remote execution` is enabled.
1. Install the addons.
1. Start the RPC server `Pipeline > Utilities > Start RPC Servers`.

```shell
cd ./tests
python run_tests.py
```
Testing should begin.

## Testing Against Docker Containers
The CI/CD system tests against the docker images. The containers are Linux. By default, the test runner uses the `ghcr.io/poly-hammer` image repository and builds image tags from `BLENDER_VERSION` and `UNREAL_VERSION`.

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
set BLENDER_VERSION=5.0
set UNREAL_VERSION=5.7
cd ./tests
python run_tests.py
```

Testing should begin.
!!! tip "Image pull time"

   If you don't have the Docker images already pulled this can take a while to pull the images.


## View Test Results
The tests will run for a while and when they finish you should receive output like this indicating there were no failures.
```text
----------------------------------------------------------------------
Ran 74 tests in 917.496s

OK (skipped=30)

Generating XML reports...
```

### XUnit Files
The test runner will also output the results as xunit files to the `./tests/results` folder.

A handy cli tool for viewing xml unittest results is [xunit-viewer](https://www.npmjs.com/package/xunit-viewer).
If you wish you can install it and run:
```shell
xunit-viewer -r ./results
```
A `index.html` should now be available to view in the `tests` folder.


## Environment Variables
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
| `BLENDER_VERSION` | The Blender version under test. Container tags default to this version unless `BLENDER_IMAGE_TAG` is set.                                                                                                                                                                                                                       | `5.0`                                                                     |
| `UNREAL_VERSION` | The Unreal Engine version under test. Container tags default to this version unless `UNREAL_IMAGE_TAG` is set.                                                                                                                                                                                                                  | `5.7`                                                                     |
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
