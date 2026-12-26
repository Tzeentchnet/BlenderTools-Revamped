# Blender 5 Rebuild

In December 2026 both add-ons were rebuilt for Blender 5.0 and newer, as Send to Unreal 3.0.0 and UE to Rigify 2.0.0. This page explains what was found, what was decided, and what was tested.

- [Support](#support)
- [What the audit found](#what-the-audit-found)
- [Feature flags](#feature-flags)
- [A standalone project](#a-standalone-project)
- [Review of the forks](#review-of-the-forks)
- [How it was tested](#how-it-was-tested)
- [Known limits](#known-limits)

## Support

| | Supported | Tested with |
| --- | --- | --- |
| Blender | 5.0 and newer | 5.0.1, 5.1.2, 5.2.2 LTS, 5.3.0, on Windows and Linux |
| Unreal Engine | 5.7 and newer | 5.8.4, on Windows |

Blender 3.6 and 4.x are no longer supported. The code for them was removed, so there is one path to test. Users of those versions can keep Send to Unreal 2.6.8 and UE to Rigify 1.7.6.

## What the audit found

| Area | Problem | Now |
| --- | --- | --- |
| Packaging | `blender --command extension validate` rejected both packages. The add-ons changed `sys.path` and added top level modules, which Blender reports as a policy violation. | One extension zip per add-on that passes validation. The legacy zip is gone. |
| Actions | The code read `action.fcurves`, which Blender 5 removed, and didn't know about action slots. | `core/actions.py` is the only place that deals with layers, strips and slots. |
| FBX export | Two copies of functions from old Blender exporters, about 1,200 lines. | `core/fbx.py` changes only the parts of the bundled exporter that Unreal needs. |
| Unreal connection | Failed with Python 3.13, and on replies that arrived in more than one part. | Rewritten and tested without Blender or Unreal. |
| Unreal 5.5 and newer | Interchange imports skeletal meshes from Blender 100 times too small. | The legacy importer is switched on during an import, and back afterward. |
| Unreal 5.8 | `remove_lo_ds` was removed from the skeletal mesh. | Uses the skeletal mesh subsystem. |
| Templates | Kept in the temporary folder of the system, where they can be deleted. | Kept in the user folder of the extension. |
| UE to Rigify | Hundreds of node classes registered while running, edits to shipped templates, leftovers after an error, and lost keys. | Static node classes, separate templates of the user, and a saved state that is always restored. |
| Tests | Nearly everything needed Docker images that only Poly Hammer has access to by default. | Most tests only need Blender. The rest runs with a local Unreal. |

## Feature flags

Each add-on has the same `core/features.py`. A feature is used when all of these are true:

1. Blender has at least the version of the feature.
2. A check finds the API in the Blender that is running.
3. `Use features of newer Blender versions` is on in the preferences.
4. The name is not in the environment variable `BLENDER_TOOLS_DISABLED_FEATURES`, for example `ui_link,ui_multiline_label`.

| Name | Blender | Used for | Otherwise |
| --- | --- | --- | --- |
| `ui_link` | 5.2 | Links to the documentation | A button that opens the page |
| `ui_status_icons` | 5.2 | Colored icons for errors and warnings | The older icons |
| `ui_multiline_label` | 5.3 | Text that wraps by itself | Text that is split into lines |
| `named_constraints` | 5.3 | Naming a constraint while it is created, in UE to Rigify | Naming it afterward |

Only use a flag for something that has a good alternative in Blender 5.0. If a feature can't work without the new API, raise `blender_version_min` instead. To add a flag, call `register_feature` and test both sides.

## A standalone project

Nothing outside this repository is needed to work on the add-ons, apart from Blender, Python, and Unreal for the integration tests.

| Before | Now |
| --- | --- |
| Tests in Docker images that belong to Poly Hammer, with a login | [Tests](testing.md) with the Blender and Unreal on your own computer |
| A test runner with its own package for reports, and one for containers | `unittest`, which is part of Python |
| Releases with a secret token and the `PyGithub` package | The token of the workflow itself, and the `gh` command of GitHub |
| A website built with MkDocs, on the domain of Poly Hammer | Markdown that GitHub shows. The add-ons link to it. |

## Review of the forks

The forks of [poly-hammer/BlenderTools](https://github.com/poly-hammer/BlenderTools) that had commits of their own were compared in December 2026. Nothing was merged as a whole. The ideas were written again to fit the new code.

| Fork or pull request | What it has | Decision |
| --- | --- | --- |
| Upstream [#194](https://github.com/poly-hammer/BlenderTools/pull/194) | Transforms of combined meshes, and selecting children | Included |
| The-Undead-Dev, [#199](https://github.com/poly-hammer/BlenderTools/pull/199) | Unreal 5.8 and Blender 5.2 | Included: helpers for slots, context overrides, and the connection. The most complete of the forks. |
| wraithblack30-dev, [#198](https://github.com/poly-hammer/BlenderTools/pull/198) | Action slots, with tests | Included |
| tnajdek | Connection with Python 3.13 | Included |
| taimleek-afk, Arisego, Nicopara | Docstrings, time-outs and imports in the connection | Included |
| seenbuklee, [#203](https://github.com/poly-hammer/BlenderTools/pull/203) | Alembic export | Included |
| kurethedead | Level sequences and cameras, with fixes for Unreal 5.5 | Not included. A new feature, and a good candidate for an extension. |
| kurethedead | Export of hidden objects | Not included. Hidden objects are skipped on purpose. |
| ShadrGlitch | Settings in the sidebar | Included in a simpler form |
| vaeryn-uk | A name for the root bone | Already there |
| eXifreXi | Collections as folders for animations | Included |
| nsdoanfosan | Grooms and materials of one project | Not included, too specific |
| AbanAlfaify | Export of Auto-Rig Pro | Not included |
| jack-yao91 | Documentation only | Not included |
| perrauo | | Not reviewed |

## How it was tested

- The tests in `tests/blender` ran in all four Blender versions, from the source code and as installed extensions.
- The FBX files of the old and the new exporter were compared for 17 scenes in each version. All were the same, except for one intended difference.
- All 56 integration tests ran with Unreal 5.8 through `tests/run_integration.py`, in Blender 5.0, 5.2 and 5.3. Two were skipped by mistake, and all others passed. Later, 14 of the tests were moved to `tests/blender` or merged with tests there, because they don't need Unreal. The 42 that are left all run, and passed in Blender 5.3.
- The interface was checked in a window in each version: panels, dialogs, preferences, the pie menu, undo while editing links, and a push with progress.
- On GitHub, the Python and Blender tests also pass on Linux.

Not tested: Unreal 5.7, the integration tests in Blender 5.1 and on Linux, and macOS. See [Testing](testing.md) to run the tests yourself.

## Known limits

- Meshes and animations still go through FBX. Interchange can't be used until it imports skeletal meshes from Blender at the right size.
- The first Unreal Editor that answers is used, when more than one is open.
