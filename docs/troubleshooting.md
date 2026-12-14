# Troubleshooting

**The patcher cannot find the DLL.** Use the folder containing `MoM.exe`, not the Wine prefix. For a wrapper with multiple installations, specify the exact `MoM_Data/Managed/Assembly-CSharp.dll`. The utility refuses a symlink as the DLL itself.

**Unsupported build.** Run `--check` and compare the SHA-256 with the README. Game updates, mods and other releases may change the assembly. Do not bypass verification. A launcher repair can also revert a patched game to the original.

**Already patched but the world is still flooded.** Check the assembly path printed by the utility against the game actually launched. Try a new world immediately after a fresh launch. Old saves can reuse generated geometry via the experimental Faster Loading option. Back up the whole profile before changing settings. Try disabling Faster Loading and restarting before loading the old save. Do not remove saves or rely on the DLL backup to restore profiles.

**Critical error when starting a world after loading a save.** One test session hit `ProtoLibrary.Clear` during cache cleanup. Quit fully and try New Game first. This is not a confirmed symptom of the patch.

**Missing or conflicting backup.** The utility will not overwrite an unrelated backup. Keep it separate and use the launcher to verify or restore the game if necessary. The backup contains the original game assembly; do not share it.

**Access denied or security alert.** Quit the game and launcher. Confirm you have permission to modify this installation. If endpoint security flags a file, stop and request review rather than disabling protection.

**Reporting a problem.** Include macOS version, CPU, game build/store, Wine runner, renderer, the hash from `--check`, and whether a new game reproduces it. Redact personal paths and account IDs. Do not attach DLLs or save files.
