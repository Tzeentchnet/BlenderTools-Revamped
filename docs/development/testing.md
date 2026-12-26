# Testing

There are three groups of tests. Start with the first one, since it is the fastest.

| Group | Needs | Takes about |
| --- | --- | --- |
| [Python](#python) | Python 3.11 or newer | 10 seconds |
| [Blender](#blender) | Blender 5.0 or newer | 1 minute for each add-on |
| [Blender and Unreal](#blender-and-unreal) | Blender, and Unreal 5.7 or newer | 10 to 15 minutes |

The first two run on GitHub for pull requests and changes on `main` that touch the add-ons, scripts or tests. One job tests Blender 5.0, 5.1, 5.2 and 5.3 after each other. It downloads Blender from [download.blender.org](https://download.blender.org/release/). The last one only runs on your own computer, because it needs an installed Unreal Engine.

## Python

These test the packages, the settings, the documentation, and the connection between Blender and Unreal, without either of them.

```shell
python -m unittest discover --start-directory tests --pattern "test_addon_manifests.py"
python -m unittest discover --start-directory tests --pattern "test_documentation.py"
python -m unittest discover --start-directory tests/unit
```

## Blender

These test everything in UE to Rigify, and the part of Send to Unreal that doesn't need Unreal: settings, extensions, validations, and the files that are written. Put a new test here if it doesn't need Unreal, because these also run on GitHub.

```shell
blender --background --factory-startup --python-exit-code 1 --python tests/blender/run.py -- --addon ue2rigify
blender --background --factory-startup --python-exit-code 1 --python tests/blender/run.py -- --addon send2ue
```

Add names to only run some of the tests, for example `test_ue2rigify.TestBaking`. With `--installed`, the tests use the extensions that are installed in Blender instead of the source code.

## Blender and Unreal

This starts Blender and Unreal in the background, runs the integration tests of Send to Unreal, and closes them again:

```shell
python tests/run_integration.py --blender path/to/blender --unreal path/to/UnrealEditor-Cmd
```

It uses its own copy of the test files, settings, temporary folder and ports. So your projects, and a Blender or Unreal that is already open, aren't touched.

| Option | Use |
| --- | --- |
| `test_send2ue_cubes.TestSend2UeCubes` | Names of tests to run. The default is all of them. |
| `--jobs 2` | Runs several pairs of Blender and Unreal at once. Each pair needs about 4 GB of memory. |
| `--cache folder` | Keeps the derived data of Unreal, so that it starts faster the next time. |
| `--output folder` | Keeps the logs of Blender, Unreal, and the tests. |
