# Troubleshooting: Send to Unreal

## Could not find an open Unreal Editor instance!

Blender can't reach Unreal. Check these in order:

1. Unreal is open, with your project, and isn't playing the game.
2. The `Python Editor Script Plugin` and remote execution are [enabled in this project](../getting-started.md#set-up-your-unreal-project).
3. The `Multicast Bind Address` in Unreal is `127.0.0.1` on Windows, or `0.0.0.0` on macOS and Linux.
4. The `Multicast Group Endpoint` is the same in Unreal and in the [preferences of the add-on](menu-and-preferences.md#unreal-connection). The default is `239.0.0.1:6766`.
5. Turn remote execution off and on again in the project settings.
6. Your firewall doesn't block Blender or Unreal.
7. No other application uses the ports `6766` and `9998`.

To check a port on Windows, run this in PowerShell, first without Unreal and then with your project open:

```powershell
netstat -an | Select-String 6766
```

The first time, nothing should show up. The second time, there should be a line like this:

```text
  UDP    0.0.0.0:6766           *:*
```

If there is a line both times, another application is using the port.

## You do not have a collection "Export" in your outliner

Choose `Pipeline > Utilities > Create Pre-defined Collections`.

## Setting 'Skin Cache Shader Support' is required to import grooms

Turn on the skin cache in your project. See [Getting started](../getting-started.md#3-only-for-grooms-enable-the-skin-cache). If it is on and you still see this message, turn off `Check project settings` in the [validations](settings.md#validations).

## My skeleton or physics asset isn't found

Check the path in the [Paths](settings.md#paths) tab. Right-click the asset in Unreal and choose `Copy Reference` to get the right one. Stop playing in the editor before you send assets.

## Unreal only updates when I click on it

Turn off [Use Less CPU when in Background](../getting-started.md#4-recommended-keep-unreal-updating-in-the-background).

## Can I have more than one Unreal Editor open?

Yes, but you can't choose between them: the first one that answers is used. Give each project another `Multicast Group Endpoint`, and set the one that you want to use in the preferences of the add-on.

## Are my settings saved?

Yes, in the blend file. A new file starts with the defaults. Use a [template](templates.md) to use the same settings in more files.
