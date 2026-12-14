# Master of Magic terrain fix for Apple Silicon

If the world map looks like open water even though the game identifies grassland, hills and forests correctly, this utility may help. It fixes terrain height calculation in one Windows build of **Master of Magic (MuHa Games, 2022)** running under Wine on Apple Silicon. It is not for Master of Magic Classic.

The patch reorders existing instructions in one managed method. It does not change textures, saves, Wine, or your graphics backend. No game files are included. This is an unofficial workaround, not a vendor update.

## Before and after

| Before the fix | After the fix |
| :---: | :---: |
| [![World map with land tiles rendered as open water](screenshots/before.png)](screenshots/before.png) | [![World map with distinct land terrain and coastlines](screenshots/after.png)](screenshots/after.png) |

Select either screenshot to view it at full size.

## Quick start

Use Python 3.9 or newer. No packages to install. Quit the game, back up your saves, and run these commands from the directory containing `patch_mom.py`. Replace the example path with the folder containing `MoM.exe`.

```sh
python3 patch_mom.py --check "~/Games/Heroic/MuHa Master of Magic"
python3 patch_mom.py "~/Games/Heroic/MuHa Master of Magic"
```

`--check` is read-only. Apply the fix only if it reports `original (supported)`. The script expands a leading tilde even inside quotes. You can also drag the game folder from Finder into Terminal to insert its path.

**Sikarugir:** pass the wrapper itself. The script looks for exactly one installation in its Wine prefix.

```sh
python3 patch_mom.py --check "~/Applications/Sikarugir/Master of Magic DXMT.app"
python3 patch_mom.py "~/Applications/Sikarugir/Master of Magic DXMT.app"
```

**Other Wine setups:** pass the game folder or the full path to `MoM_Data/Managed/Assembly-CSharp.dll`. The patcher does not need Wine to run.

Launch normally and start a new world to verify the result. You should see varied terrain with water confined to the ocean. If an old save still shows water, see [Troubleshooting](docs/troubleshooting.md).

## Undo

The first patch creates `Assembly-CSharp.dll.mom-original.bak` beside the DLL. Keep it. To restore, quit the game and pass the same target with `--restore`:

```sh
python3 patch_mom.py --restore "~/Games/Heroic/MuHa Master of Magic"
```

Both operations are safe to repeat. The utility refuses unknown DLLs and conflicting backups, verifies the replacement before and after installation, and uses an atomic file replacement. Do not run it while your launcher is updating the game.

## Compatibility

Tested with the GOG Windows release on an Apple M5 Max running macOS 27.0.1, using Heroic with DXVK/MoltenVK and Sikarugir with D3DMetal. A matching DLL hash, not the storefront or game title, determines eligibility. Steam and other builds have not been independently tested.

| Assembly | SHA-256 |
| --- | --- |
| Original | `6c8d750e592c5020ed95afd9d8b2693140a9f27567f274808cbfe0535f5679a9` |
| Patched (C10) | `cf8200cfc2962de0e783d76c40a50063506793590ec9b1fc009426c8a24b8465` |

## Development

- [How we isolated the bug](docs/investigation.md)
- [Instruction ordering and verification](docs/technical-analysis.md)
- [Troubleshooting and bug reports](docs/troubleshooting.md)

Run the standard-library tests with `python3 -m unittest discover -s tests -v`. For an optional integration test, set `MOM_ORIGINAL_DLL` to a verified original DLL or its backup. The test only writes to a temporary directory.

## License

[MIT](LICENSE) for the utility and its documentation. The game and associated rights belong to their respective owners. Do not submit game binaries, saves, or full logs with issues.
