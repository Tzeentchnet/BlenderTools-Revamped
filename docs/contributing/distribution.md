# Distribution

Releases are zip files attached to GitHub Releases. They are created by a workflow that is started by hand.

## Versioning

Each add-on has its own version, which is only stored in its `blender_manifest.toml`.

| Part | Use for |
| --- | --- |
| Major | Changes that break existing setups, or drop a Blender version. |
| Minor | New workflows, or behavior changes that keep existing setups working. |
| Patch | Bug fixes, documentation, and packaging. |

## Preparing a Release

For each add-on in the release:

1. Update `version` in `blender_manifest.toml`.
1. Update `release_notes.md`. It starts with the new version, and becomes the text of the release. A name with an `@` in front sends that person a notification.
1. Run the [tests](testing.md), including the ones with Unreal for Send to Unreal.
1. Build the zip files and install them in a clean Blender:

```shell
python scripts/create_release.py --package-only
blender --command extension validate release/send2ue-<version>.zip
blender --command extension validate release/ue2rigify-<version>.zip
```

The zip files are written to the `release` folder. `BLENDER_ADDONS` selects the add-ons, for example `send2ue`. The default is `send2ue,ue2rigify`.

## Creating a Release

1. Open `Actions` in the repository on GitHub, and select `Create Release`.
1. Click `Run workflow` and choose the add-ons.
1. Check the title, text, and zip files on the Releases page.
1. Download the zip files and install them once more.

The workflow runs `scripts/create_release.py`. For each add-on it creates a release named like `Send to Unreal 3.0.0`, and uploads the zip file. If the release already exists, only a missing zip file is added.

!!! note

    The workflow needs a secret named `GH_PAT`: a token that can create releases in the repository.
