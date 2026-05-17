# Distribution

Blender Tools releases are distributed as zip files attached to GitHub Releases. Releases are created from this repository by a manually triggered GitHub Actions workflow.

!!! warning "Release readiness"

    This fork is still validating Blender 5.x and Unreal Engine 5.7 compatibility. Only publish release packages after the relevant upgrade-plan tests and manual install checks are recorded.

## Versioning

Each add-on is versioned independently in its `bl_info` dictionary. The Blender Extension manifest in each add-on folder must use the same version.

| Add-on | Version source | Manifest source | Release notes source | Package names |
| --- | --- | --- | --- | --- |
| Send to Unreal | `src/addons/send2ue/__init__.py` | `src/addons/send2ue/blender_manifest.toml` | `src/addons/send2ue/release_notes.md` | `send2ue_<version>.zip`, `send2ue_extension_<version>.zip` |
| UE to Rigify | `src/addons/ue2rigify/__init__.py` | `src/addons/ue2rigify/blender_manifest.toml` | `src/addons/ue2rigify/release_notes.md` | `ue2rigify_<version>.zip`, `ue2rigify_extension_<version>.zip` |

The version is stored as a three-part tuple, for example `(2, 6, 8)`, and is formatted as `2.6.8` in package names and release titles.

Use the version parts consistently:

| Part | Use for |
| --- | --- |
| Major | Compatibility-breaking changes, broad rewrites, or support-matrix changes that require users to plan an upgrade. |
| Minor | New workflows, significant compatibility additions, or meaningful behavior changes that remain upgradeable. |
| Patch | Bug fixes, documentation corrections, small compatibility fixes, and packaging-only corrections. |

Before a release, update the add-on version, manifest version, and release notes for each add-on being published. Do not bump an add-on that is not included in the release.

## Release Assets

The release tooling can produce two package layouts for each selected add-on.

| Format | Package name | Layout | Use |
| --- | --- | --- | --- |
| Legacy add-on | `<addon>_<version>.zip` | The zip contains one top-level module folder, such as `send2ue/`. | Compatibility with the existing add-on install flow. |
| Blender Extension | `<addon>_extension_<version>.zip` | The zip root contains `blender_manifest.toml` and the add-on files. | Modern Blender Extension installs. |

The packager ignores Python cache files and reads each add-on version from `bl_info["version"]`. Manifest tests verify the manifest version stays in sync.

Expected assets:

- `send2ue_<version>.zip`
- `send2ue_extension_<version>.zip`
- `ue2rigify_<version>.zip`
- `ue2rigify_extension_<version>.zip`

## GitHub Actions Release Flow

The release workflow is defined in `.github/workflows/release.yml` as `Create Release`.

It is manually triggered from GitHub Actions with `addons` and `package_formats` inputs:

| Input | Effect |
| --- | --- |
| `send2ue` | Package and release only Send to Unreal. |
| `ue2rigify` | Package and release only UE to Rigify. |
| `send2ue,ue2rigify` | Package and release both add-ons. |

| Package format input | Effect |
| --- | --- |
| `legacy` | Build only legacy add-on zips. |
| `extension` | Build only Blender Extension zips. |
| `legacy,extension` | Build both package layouts. |

The workflow:

1. Checks out the repository.
1. Sets up Python 3.11.
1. Installs `requirements.txt`.
1. Exports `REPO`, `GITHUB_TOKEN`, `BLENDER_ADDONS`, and `BLENDER_PACKAGE_FORMATS`.
1. Runs `python3 scripts/create_release.py`.

The script packages selected add-ons into the `release` folder, creates a GitHub Release for each add-on/version title if needed, then uploads any missing package assets to that release.

Release details:

- Release titles are derived from the add-on name and version, such as `Send to Unreal 2.6.8` or `UE to Rigify 1.7.6`.
- Release bodies are read from the add-on's `release_notes.md` file.
- Release tags are generated from the current UTC timestamp.
- Releases are created directly by the script; they are not drafts.

## Required Secrets and Permissions

The workflow expects `secrets.GH_PAT` to be available and valid for creating releases and uploading assets to the repository.

Before running the workflow, confirm:

1. GitHub Actions is enabled for the repository.
1. The `Create Release` workflow is available under Actions.
1. `GH_PAT` has permission to create releases and upload release assets.
1. The selected add-on release title does not already exist.

## Preparing a Release

For each add-on included in the release:

1. Finish compatibility validation and record the result in the upgrade plan.
1. Update `bl_info["version"]` in the add-on `__init__.py`.
1. Update `version` in the add-on `blender_manifest.toml`.
1. Update the add-on `release_notes.md` with user-facing changes, compatibility notes, and known limitations.
1. Build the docs with `mkdocs build --strict`.
1. Run the manifest tests with `python -m unittest tests/test_addon_manifests.py`.
1. Package the add-on locally and inspect the zip contents.
1. Install the packaged zip into a clean Blender profile and confirm the add-on enables.
1. Push the final release-preparation commit.

## Local Packaging Smoke Test

You can package add-ons locally without creating GitHub releases by calling the packaging helper from Python:

```shell
.venv\Scripts\python.exe -c "from scripts.create_release import package_addons; package_addons('release')"
```

This recreates the local `release` folder and writes zip files for the add-ons selected by `BLENDER_ADDONS`. If `BLENDER_ADDONS` is not set, both add-ons are packaged.

By default, local packaging writes both legacy and extension zips. Set `BLENDER_PACKAGE_FORMATS` to `legacy`, `extension`, or `legacy,extension` to choose a subset.

Examples:

```shell
$env:BLENDER_ADDONS = 'send2ue'
$env:BLENDER_PACKAGE_FORMATS = 'legacy,extension'
.venv\Scripts\python.exe -c "from scripts.create_release import package_addons; package_addons('release')"
```

```shell
$env:BLENDER_ADDONS = 'send2ue,ue2rigify'
$env:BLENDER_PACKAGE_FORMATS = 'extension'
.venv\Scripts\python.exe -c "from scripts.create_release import package_addons; package_addons('release')"
```

Inspect the generated zip files before releasing:

1. Confirm the zip names include the expected versions.
1. Confirm each legacy zip contains exactly one top-level add-on folder, such as `send2ue/` or `ue2rigify/`.
1. Confirm each extension zip contains `blender_manifest.toml` at the zip root.
1. Confirm `__pycache__` and `*.pyc` files are absent.
1. Install the zip in Blender with `Edit > Preferences > Add-ons > Install`.
1. Enable the add-on and confirm it registers without errors.

## Creating a GitHub Release

When the release is ready:

1. Open the repository on GitHub.
1. Go to `Actions`.
1. Select `Create Release`.
1. Click `Run workflow`.
1. Choose the `addons` value for the add-ons being released.
1. Run the workflow.
1. After it completes, open the repository's Releases page.
1. Confirm each release title, release body, tag, and uploaded zip asset.
1. Download each zip asset and do a final clean Blender install smoke test.

If a release with the same title already exists, `scripts/create_release.py` reuses it and uploads any missing package assets. It skips an asset only when a file with the same name is already attached.

## Post-Release Checks

After publishing:

1. Confirm each add-on zip can be downloaded from the Releases page.
1. Install the published zip into a clean Blender profile.
1. Enable the add-on and verify the expected menu or panel appears.
1. For Send to Unreal, run a simple static-mesh smoke workflow against the target Unreal version.
1. For UE to Rigify, enable Rigify and run a basic template or conversion smoke workflow.
1. Update any release checklist or support-matrix notes that changed during final validation.