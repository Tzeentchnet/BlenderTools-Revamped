# Unreal Engine 5.7 and Blender 5 Upgrade Plan

This plan is written for a fresh upgrade branch in this fork. The branch should first sync from the current `EpicGamesExt/BlenderTools` `main` branch, then apply Blender 5 and Unreal Engine 5.7 compatibility work in small, verified changes. Treat old pull requests as references only; do not merge them wholesale.

## Goals

- Bring both addons, Send to Unreal and UE to Rigify, up to a tested Blender 5 and Unreal Engine 5.7 compatibility line.
- Keep the fork easy to compare against upstream `main` by isolating fork-specific compatibility work after the upstream sync.
- Document which old pull requests are useful as references and which should be ignored, superseded, or deferred.
- Remove old compatibility branches where they make Blender 5 and UE 5.7 support harder to maintain.
- Refresh tests, dependencies, docs, and release notes enough to prove the upgrade.

## Fork Baseline Strategy

1. Create a fresh upgrade branch in the fork from upstream `main`.
1. Bring upstream `main` across before applying compatibility work.
1. Keep fork-only changes isolated in separate commits after the upstream sync.
1. Do not start by merging old open pull requests into the fork. Review them as references only.
1. Park broad docs, CI, branding, or repository-layout changes until the Blender 5 and UE 5.7 runtime upgrade is passing.

Recommended branch shape:

1. `sync-upstream-main` commit or merge from `EpicGamesExt/BlenderTools:main`.
1. `upgrade/test-matrix` changes for Blender 5 and UE 5.7 test configuration.
1. `upgrade/send2ue-blender5` changes.
1. `upgrade/send2ue-ue57` changes.
1. `upgrade/ue2rigify-blender5` changes.
1. `upgrade/docs-release` changes.

## Support Policy

Recommended target:

- Blender: 5.x as the primary supported version.
- Unreal Engine: 5.7 as the primary supported version.
- Python: the Python version bundled with Blender 5 for addon runtime, plus the current supported Python for test and release tooling.

Recommended deprecations:

- Deprecate Blender 3.3 and older 3.x compatibility unless maintainers explicitly need a bridge release.
- Remove Blender 2.x and early Blender 3.x branches after Blender 5 tests pass.
- Treat Unreal 5.3-only behavior as historical unless it is still valid in UE 5.7.

Optional bridge target:

- Keep Blender 4.2 LTS as a temporary test lane only if the fork needs a migration release. Avoid expanding the codebase with multiple compatibility layers unless tests prove the need.

## Phase 1: Track This Plan in MkDocs

This fork uses MkDocs. Keep this document in the architecture notes and expose it from the root docs navigation.

Relevant files:

- `docs/architecture/ue57-blender5-upgrade-plan.md`
- `mkdocs.yml`

Planned work:

- [x] Keep this document under `docs/architecture/`.
- [x] Add it to the `Architecture` section in `mkdocs.yml`.
- [x] Build docs with `mkdocs build` before release.
- [x] Keep documentation framework changes separate from runtime compatibility work.

Expected output:

- [x] The upgrade plan is discoverable in local and published MkDocs documentation.

## Phase 2: Modernize the Test Baseline

Update the test harness before porting runtime code. The first objective is to make failures visible against Blender 5 and UE 5.7.

Relevant files:

- `tests/run_tests.py`
- `tests/utils/container_test_manager.py`
- `tests/test_files/unreal_projects/test01/test01.uproject`
- `requirements.txt`
- `requirements-container.txt`

Current branch notes:

- `tests/run_tests.py` already supports `BLENDER_VERSION` and `UNREAL_VERSION` environment variables.
- Container images currently use the `ghcr.io/poly-hammer` repository and `blender-linux:<version>` / `unreal-linux:<version>` tag convention by default.
- The Unreal test project is aligned with the UE 5.7 target.

Planned work:

- [x] Keep `BLENDER_VERSION` and `UNREAL_VERSION` as the runtime version variables, defaulting to Blender 5 and UE 5.7 for this upgrade branch.
- [x] Support explicit image overrides with `BLENDER_IMAGE_REPOSITORY`, `BLENDER_IMAGE_TAG`, `UNREAL_IMAGE_REPOSITORY`, and `UNREAL_IMAGE_TAG`.
- [x] Scope the Docker Python SDK to optional container-test requirements instead of the base requirements file.
- [x] Update the Unreal test project from EngineAssociation `5.3` to `5.7`.
- [x] Verify required UE plugins are enabled:
   - `PythonScriptPlugin`
   - `AlembicHairImporter`
   - `HairStrands`
- [x] Fix the Unreal command list bug in `tests/run_tests.py` so `-noloadstartuppackages` and `-log` are separate arguments.
- [x] Refresh Python tooling dependencies in `requirements.txt`, especially Blender stubs. Do this as a fresh dependency update, not by merging old dependabot PRs.
- [x] Record which tests fail before changing runtime logic.

Expected output:

- [ ] A working Blender 5 and UE 5.7 test launch path, even if tests fail.
- [x] A baseline failure register grouped by addon and workflow.

Baseline failure register, 2026-05-17:

| Group | Check | Result | Notes |
| --- | --- | --- | --- |
| Dependencies | `python -m pip check` | Pass | No broken requirements found after refreshing and installing `requirements.txt` pins. |
| Python syntax | `python -m py_compile tests/test_send2ue_utilities.py tests/run_tests.py src/addons/send2ue/properties.py src/addons/send2ue/core/utilities.py` | Pass | Changed Python files compile in the workspace venv. |
| Send to Unreal utilities | `python -m unittest tests/test_send2ue_utilities.py` | Pass | Ran 5 focused LOD utility tests. |
| Documentation | `python -m mkdocs build --strict` | Pass | Strict MkDocs build completed successfully. |
| Host integration | `cd tests && python run_tests.py` | Not run | Blender RPC port `9997` and Unreal RPC port `9998` were closed; requires open Blender 5 and UE 5.7 editor instances with RPC servers running. |
| Container integration | `DOCKER_ENVIRONMENT=yes python run_tests.py` | Not run | Requires available Blender 5 and UE 5.7 container images. |

## Phase 3: Send to Unreal Blender 5 Work

The highest-risk Blender 5 area is the custom FBX export path.

Relevant files:

- `src/addons/send2ue/core/io/fbx_b3.py`
- `src/addons/send2ue/core/io/fbx_b4.py`
- `src/addons/send2ue/core/export.py`
- `src/addons/send2ue/properties.py`
- `src/addons/send2ue/resources/setting_templates/default.json`
- `src/addons/send2ue/core/utilities.py`
- `src/addons/send2ue/core/validations.py`
- `src/addons/send2ue/__init__.py`

Planned work:

- [x] Compare Blender 5's bundled FBX exporter with the current `fbx_b4.py` path.
- [x] Decide whether Blender 5 can continue using `fbx_b4.py` or needs a new `fbx_b5.py` module.
- [x] Re-port only the Send to Unreal deltas needed for Unreal behavior:
   - [x] Unreal scale handling.
   - [x] Armature root naming behavior.
   - [x] Object-origin offsets.
   - [x] Bind pose changes.
   - [x] Animation baking behavior.
- [ ] Treat PR #706 as a reference for Blender 4+ FBX exporter changes, not as a direct merge.
- [ ] Add regression tests for:
   - [x] Static mesh export smoke.
   - [x] Skeletal mesh export.
   - [x] Animation export.
   - [x] Shape keys where supported export smoke.
   - [x] Object-origin export.
   - [x] Root bone naming.
- [x] Fix LOD regex behavior deliberately.
   - Upgrade-branch default in `src/addons/send2ue/properties.py`: `r"(?i:(_LOD\d).*)"`.
   - Matching default in `src/addons/send2ue/resources/setting_templates/default.json`: `(?i:(_LOD\\d).*)`.
   - Preserve case-insensitive LOD matching with scoped flags so the expression can be embedded safely in larger regexes.
- [x] Add isolated tests for:
   - `get_lod0_name`
   - `get_lod_index`
   - `get_asset_name`
   - `is_collision_of`
- [ ] Update `src/addons/send2ue/__init__.py` `bl_info["blender"]` only after tests pass on Blender 5.

FBX comparison register, 2026-05-17:

| Group | Result | Notes |
| --- | --- | --- |
| Comparison target | Blender 5.1.1 bundled `io_scene_fbx/export_fbx_bin.py` | Blender 5.0 is not installed on this machine; Blender 5.1.1 is the available Blender 5.x runtime. |
| Patched function signatures | Compatible | `fbx_animations_do`, `fbx_data_armature_elements`, `fbx_data_object_elements`, and `fbx_data_bindpose_element` still exist with signatures compatible with the local monkey patches. |
| Required FBX symbols | Compatible | Required imports such as `AnimationCurveNodeWrapper`, `fbx_data_element_custom_properties`, `BLENDER_OBJECT_TYPES_MESHLIKE`, and FBX constants still exist. |
| Shape-key tuple data | Patched | Blender 5.1 shape-key data includes normal data. `fbx_b4.py` now accepts both old and new tuple shapes when unpacking shape key channels. |
| FBX add-on loading | Patched | `fbx_b3.py` and `fbx_b4.py` now prefer Blender's normal `io_scene_fbx` import path, keeping the legacy `SourceFileLoader` path only as fallback. |
| Animation bake helper | Patched | `fbx_b4.py` imports Blender's `ObjectWrapper`, which the Blender 5 animation bake path uses when refreshing animated dupli instances. |
| Module import | Pass | `send2ue.core.io.fbx_b4` imports successfully in Blender 5.1.1 background mode. |
| Static mesh smoke | Pass | Blender 5.1.1 exported `static_cube.fbx` through `tests/utils/blender_fbx_smoke.py`. |
| Shape-key smoke | Pass | Blender 5.1.1 exported `shape_key_cube.fbx` through `tests/utils/blender_fbx_smoke.py`, exercising the Blender 5 shape-key tuple path. |
| Skeletal mesh smoke | Pass | Blender 5.1.1 exported a generated single-bone skeletal mesh through `tests/utils/blender_fbx_smoke.py`, exercising armature, bind-pose, skin deformer, and Unreal scale patches. |
| Animation smoke | Pass | Blender 5.1.1 exported a generated baked NLA root-motion action through `tests/utils/blender_fbx_smoke.py`. |
| Object-origin smoke | Pass | Blender 5.1.1 exported an offset static mesh with `use_object_origin` enabled and Send to Unreal asset context populated. |
| Root naming smoke | Pass | Blender 5.1.1 exported skeletal meshes with `export_object_name_as_root` and `export_custom_root_name` enabled, confirming the armature root-name code paths still run. |
| Decision | Reuse `fbx_b4.py` for Blender 5.x for now | Do not add `fbx_b5.py` unless runtime FBX export tests reveal Blender 5-specific behavior that cannot be handled cleanly in the shared Blender 4+ path. |

## Phase 4: Send to Unreal UE 5.7 Work

Relevant files:

- `src/addons/send2ue/dependencies/unreal.py`
- `src/addons/send2ue/dependencies/remote_execution.py`
- `src/addons/send2ue/core/ingest.py`
- `src/addons/send2ue/resources/settings.json`
- `tests/test_send2ue_core.py`
- `tests/test_send2ue_cubes.py`
- `tests/test_send2ue_mannequins.py`
- `tests/test_send2ue_extension_create_post_import_assets_for_groom.py`
- `tests/utils/unreal_api_audit.py`
- `tests/test_unreal_api_audit.py`

Current branch notes:

- `tests/utils/unreal_api_audit.py` inventories high-risk Unreal Python symbols, methods, constructor paths, editor properties, and remote execution protocol expectations.
- `tests/test_unreal_api_audit.py` verifies the audit utility's JSON/report behavior locally with a fake Unreal module; it does not prove UE 5.7 compatibility by itself.
- No local UE 5.7 engine install or PythonScriptPlugin source was found on this machine, so dynamic UE 5.7 API validation is still pending.

Planned work:

- [x] Add a repeatable UE API audit utility for high-risk Send to Unreal integrations.
- [x] Add local tests for the audit utility's report and failure behavior.
- [ ] Run the UE API audit utility inside Unreal Engine 5.7 and record the result.
- [ ] Audit `src/addons/send2ue/dependencies/unreal.py` against Unreal Engine 5.7 Python APIs.
- [ ] Verify or replace high-risk APIs:
   - `SubobjectDataSubsystem`
   - `SubobjectDataBlueprintFunctionLibrary`
   - `GroomComponent`
   - `GroomBindingFactory`
   - `GroomBindingAsset`
   - `GroomImportOptions`
   - `GroomConversionSettings`
   - `AnimPoseExtensions`
   - `AnimationLibrary`
   - `EditorAssetLibrary`
   - `EditorActorSubsystem`
   - `EditorLevelLibrary`
   - `AssetToolsHelpers`
   - `StaticMeshEditorSubsystem`
   - `SkeletalMeshEditorSubsystem`
   - `SequencerTools`
   - `MovieSceneUserImportFBXControlRigSettings`
- [ ] Compare `src/addons/send2ue/dependencies/remote_execution.py` with the UE 5.7 remote execution helper shipped with the PythonScriptPlugin.
- [ ] Prefer small compatibility wrappers around unstable Unreal APIs instead of scattering version checks through workflow code.
- [ ] Verify workflows in UE 5.7:
   - Static mesh import.
   - Skeletal mesh import.
   - Animation sequence import.
   - LOD import and reset.
   - Groom import.
   - Groom binding asset creation.
   - Blueprint groom component creation.
   - Socket creation.
   - Collision import.
   - Morph target and fcurve handling.

UE 5.7 API audit register, 2026-05-17:

| Group | Local owner | Dynamic UE 5.7 status | Notes |
| --- | --- | --- | --- |
| Audit utility | `tests/utils/unreal_api_audit.py` | Ready to run | Emits JSON with engine version, Interchange FBX feature flag state, high-risk API checks, and remote execution expectations. |
| Audit utility tests | `tests/test_unreal_api_audit.py` | Pass locally | Uses a fake Unreal module to verify report structure, missing-symbol summaries, output writing, and `--fail-on-missing`. |
| Blueprint subobjects | `Unreal.get_component_handles`, `Unreal.create_blueprint_component`, `Unreal.add_groom_component_to_blueprint` | Pending | Audit checks `SubobjectDataSubsystem` and `SubobjectDataBlueprintFunctionLibrary`. |
| Groom pipeline | `Unreal.create_binding_asset`, `UnrealImportAsset.set_groom_import_options`, `Unreal.add_groom_component_to_blueprint` | Pending | Audit checks groom component, binding, factory, import options, and conversion settings classes. |
| Animation and curves | `Unreal.get_bone_pose_for_frame`, `UnrealRemoteCalls.get_bone_path_to_root`, `UnrealRemoteCalls.create_asset_fcurves`, `UnrealRemoteCalls.has_asset_fcurve` | Pending | Audit checks `AnimPoseExtensions` and `AnimationLibrary`. |
| Asset lifecycle and actors | `Unreal.create_asset`, `UnrealImportAsset.run_import`, `Unreal.instance_asset`, `UnrealRemoteCalls.delete_all_asset_actors` | Pending | Audit checks `EditorAssetLibrary`, `AssetToolsHelpers`, `EditorActorSubsystem`, and `EditorLevelLibrary`. |
| Mesh editor subsystems | `UnrealRemoteCalls.get_lod_count`, `UnrealRemoteCalls.import_lod_file`, `UnrealRemoteCalls.reset_skeletal_mesh_lods`, `UnrealRemoteCalls.reset_static_mesh_lods` | Pending | Audit checks static and skeletal mesh LOD, collision, and build setting methods. |
| Sequencer import | `UnrealImportSequence.__init__`, `UnrealImportSequence.run_import` | Pending | Audit checks `SequencerTools` and `MovieSceneUserImportFBXControlRigSettings`. |
| Remote execution protocol | `src/addons/send2ue/dependencies/remote_execution.py` | Pending | Audit output records expected protocol version, magic, message types, execution modes, buffer size, and PythonScriptPlugin setting keys. |

## Phase 5: UE to Rigify Blender 5 Work

Relevant files:

- `src/addons/ue2rigify/__init__.py`
- `src/addons/ue2rigify/core/scene.py`
- `src/addons/ue2rigify/core/utilities.py`
- `src/addons/ue2rigify/core/nodes.py`
- `src/addons/ue2rigify/core/templates.py`
- `src/addons/ue2rigify/resources/rig_templates/`
- `tests/test_ue2rigify_core.py`
- `tests/test_ue2rigify_mannequins.py`

Planned work:

- [ ] Remove or guard obsolete Blender 2.x and early 3.x branches once Blender 5 support is confirmed.
- [ ] Audit armature layer and bone collection handling.
   - Blender 3 templates use `arm.rigify_layers`.
   - Blender 4 templates use bone collections and are the first candidate for Blender 5.
- [ ] Decide whether Blender 5 can reuse the existing `b4_0` templates or needs new `b5_0` regenerated templates from Blender 5's bundled Rigify.
- [ ] Verify custom bone shape scale code and prefer the modern `custom_shape_scale_xyz` API for Blender 5.
- [ ] Verify action, NLA, fcurve, constraint, and node-tree behavior.
- [ ] Verify template save, reload, export, and import behavior.
- [ ] Update `src/addons/ue2rigify/__init__.py` `bl_info["blender"]` only after Blender 5 tests pass.

## Phase 6: Pull Request Review

Use old PRs as source material, not as merge candidates. Many are stale, fork-specific, or solve narrow workflow problems unrelated to Blender 5 and UE 5.7.

Recommended handling:

- [x] PR #732, LOD regex compatibility: include the concept. It is small and directly relevant, but add tests and preserve intended case-insensitive matching.
- [ ] PR #706, Blender 4 FBX animation export: reference only. It is highly relevant to the versioned FBX exporter path, but it rewrites the animation bake path and must be revalidated against Blender 5.
- [ ] PR #655, basic instance collection support: defer. Useful feature reference, not core compatibility work.
- [ ] PR #525, combine mesh sockets: defer. It depends on older extension assumptions and should only be revisited if combine-assets tests fail.
- [ ] PR #575, embedded glTF texture import: defer unless texture unpack/import tests fail.
- [ ] PR #765, #744, #742, #740, #734, #709, docs dependency/security bumps: supersede with a fresh docs dependency update.
- [ ] PR #746, CI workflows: reference only. It contains useful CI structure but uses fork-specific runners, images, and repository references.
- [ ] PR #753 and PR #766: reference only with caution. File lists show broad fork changes including workflows, VS Code files, docs migration, MkDocs, branding, and unrelated maintenance. Do not merge wholesale for this upgrade.

## Phase 7: Documentation and Release Updates

Relevant files:

- `README.md`
- `docs/index.md`
- `docs/getting-started.md`
- `docs/contributing/distribution.md`
- `mkdocs.yml`
- `.github/ISSUE_TEMPLATE/`
- `docs/contributing/development.md`
- `docs/contributing/testing.md`
- `docs/send2ue/introduction/quickstart.md`
- `docs/ue2rigify/introduction/quickstart.md`
- `src/addons/send2ue/blender_manifest.toml`
- `src/addons/ue2rigify/blender_manifest.toml`
- `tests/test_addon_manifests.py`
- `src/addons/send2ue/release_notes.md`
- `src/addons/ue2rigify/release_notes.md`
- `scripts/create_release.py`

Planned work:

- [ ] Update supported Blender and Unreal versions in docs.
- [ ] Document deprecated support clearly.
- [x] Add standard README installation instructions and a richer MkDocs Getting Started page.
- [x] Document add-on versioning, packaging, and the manual GitHub Actions release flow.
- [x] Add Blender Extension manifests for both add-ons while keeping legacy `bl_info` metadata.
- [x] Add manifest consistency and package-layout tests.
- [x] Add separate extension package output while preserving legacy zip packages.
- [x] Rationalize public fork docs, maintainer notes, and GitHub issue intake for this fork.
- [x] Update test instructions for Blender 5 and UE 5.7 host and container testing.
- [ ] Update release notes for both addons after test results are known.
- [ ] Verify release tooling still works after dependency updates.
- [x] Avoid docs framework migration during this upgrade.

## Verification Checklist

Automated:

- [x] Build docs: `mkdocs build`.
- [x] Run targeted Send to Unreal utility tests: `python -m unittest tests/test_send2ue_utilities.py`.
- [x] Run local Unreal API audit utility tests: `python -m unittest tests.test_unreal_api_audit`.
- [x] Run expanded Blender 5.1 FBX smoke: `C:\Program Files\Blender Foundation\Blender 5.1\blender.exe --background --factory-startup --python tests/utils/blender_fbx_smoke.py`.
- [ ] Run UE 5.7 API audit utility in Unreal: `UnrealEditor.exe <project>.uproject -ExecutePythonScript=tests/utils/unreal_api_audit.py`.
- [ ] Run host tests with open Blender 5 and UE 5.7 instances: `cd tests && python run_tests.py`.
- [ ] Run targeted Send to Unreal integration test files before the full suite.
- [ ] Run targeted UE to Rigify test files before the full suite.
- [ ] Run container tests after Blender 5 and UE 5.7 image configuration is available.

Manual:

- [ ] Enable both addons in Blender 5 from a clean user profile.
- [ ] Export and import a static mesh into UE 5.7.
- [ ] Export and import a skeletal mesh into UE 5.7.
- [ ] Export and import animation sequences.
- [ ] Verify LODs, collisions, sockets, materials, morph targets, and fcurves.
- [ ] Verify groom import, groom binding assets, and groom blueprint components.
- [ ] Convert, bake, sync, and revert UE to Rigify rigs in Blender 5.
- [ ] Save, reload, export, and import UE to Rigify templates.
- [ ] Package both addons and install the packaged zips into a clean Blender 5 environment.

## Completion Criteria

The upgrade is complete when:

- [ ] The fork is synced to upstream `main` and compatibility changes are isolated after that sync.
- [ ] Both addons register cleanly in Blender 5.
- [ ] Send to Unreal workflows pass against UE 5.7.
- [ ] UE to Rigify workflows pass in Blender 5 with the current bundled Rigify.
- [ ] Deprecated compatibility paths are removed or explicitly documented.
- [ ] Docs and release notes state the new support matrix.
- [ ] Tests and manual QA results are recorded for the release.