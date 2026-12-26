# Releasing

Releases are zip files attached to [GitHub Releases](https://github.com/Tzeentchnet/BlenderTools-Revamped/releases). They are created by a workflow that is started by hand.

## Versions

Each add-on has its own version, which is only stored in its `blender_manifest.toml`.

| Part | Use for |
| --- | --- |
| Major | Changes that break existing setups, or drop a Blender version. |
| Minor | New workflows, or behavior changes that keep existing setups working. |
| Patch | Bug fixes, documentation, and packaging. |

## Prepare a release

For each add-on in the release:

1. Update `version` in `blender_manifest.toml`.
2. Update `release_notes.md`. It starts with the new version, and becomes the text of the release. A name with an `@` in front sends that person a notification.
3. Make a new header image for the README. Copy the newest `docs/images/notifications/whats-new-<version>.html`, change the version and the text, and follow the comment at the top to turn it into a PNG file with the same name. Then change the image in `README.md`. Keep the older ones, and link to them in the list below.
4. Run the [tests](testing.md), including the ones with Unreal for Send to Unreal.
5. Build the zip files and install them in a clean Blender:

   ```shell
   python scripts/create_release.py --package-only
   blender --command extension validate release/send2ue-<version>.zip
   blender --command extension validate release/ue2rigify-<version>.zip
   ```

   They are written to the `release` folder. The environment variable `BLENDER_ADDONS` selects the add-ons, for example `send2ue`. The default is `send2ue,ue2rigify`.

### Header images

- [3.0.0](../images/notifications/whats-new-3.0.0.png): Send to Unreal 3.0.0 and UE to Rigify 2.0.0

## Create a release

1. Open `Actions` in the repository on GitHub, and select `Create Release`.
2. Click `Run workflow` and choose the add-ons.
3. Check the title, text, and zip files on the Releases page.
4. Download the zip files and install them once more.

The workflow runs `scripts/create_release.py`. For each add-on it creates a release with a tag like `send2ue-3.0.0`, and uploads the zip file. If the release already exists, only a missing zip file is added. It uses the token that GitHub gives to every workflow, so you don't have to add a secret.
