#!/usr/bin/env python3
"""Apply the Master of Magic (MuHa) Apple Silicon terrain workaround.

Close the game first. Use --check to inspect without writing, or --restore
for rollback. Only the exact tested assembly is supported. No dependencies.
"""

import argparse
import hashlib
import os
import shutil
import tempfile
from pathlib import Path

ORIGINAL = "6c8d750e592c5020ed95afd9d8b2693140a9f27567f274808cbfe0535f5679a9"
PATCHED = "cf8200cfc2962de0e783d76c40a50063506793590ec9b1fc009426c8a24b8465"
DLL = "Assembly-CSharp.dll"
GAME_DLL = Path("MoM_Data") / "Managed" / DLL


def digest(data):
    return hashlib.sha256(data).hexdigest()


def locate(path):
    path = path.expanduser()
    if path.is_dir():
        if path.suffix.lower() == ".app":
            drive = path / "Contents/SharedSupport/prefix/drive_c"
            matches = [
                exe.parent / GAME_DLL
                for exe in drive.rglob("MoM.exe")
                if (exe.parent / GAME_DLL).is_file()
            ]
            if len(matches) != 1:
                raise ValueError(
                    "Expected one MoM installation in the wrapper; pass the exact DLL path instead."
                )
            path = matches[0]
        else:
            path = path / GAME_DLL
    if path.name != DLL or not path.is_file() or path.is_symlink():
        raise ValueError(f"Expected a regular, non-symlink {DLL} at {path}")
    return path.resolve()


def corrected(original):
    # WorldCode.MeshCell.GetHeightAndMixerFor, method body after the IL header.
    # Compute magnitude first, reusing local 5 for distance. Move the 1.3f
    # constant to its use site so the instruction count and body size stay fixed.
    start = 375240
    il = original[start : start + 172]
    reordered = (
        il[:81]
        + il[159:166]
        + il[86:88]
        + il[88:97]
        + il[81:86]
        + il[99:159]
        + il[97:99]
        + il[166:]
    )
    result = original[:start] + reordered + original[start + len(il) :]
    if digest(result) != PATCHED:
        raise ValueError(
            "Patch did not produce the verified C10 assembly. No changes made."
        )
    return result


def replace_verified(path, before, after):
    # Stage on the same filesystem so replacement is atomic, even on interruption.
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
    try:
        shutil.copy2(path, temp)
        with temp.open("wb") as stream:
            stream.write(after)
            stream.flush()
            os.fsync(stream.fileno())
        if temp.read_bytes() != after or path.read_bytes() != before:
            raise ValueError(
                "Staged file failed validation or target changed. Aborting."
            )
        os.replace(temp, path)
    finally:
        if temp.exists():
            temp.unlink()
    if path.read_bytes() != after:
        raise ValueError(
            "Post-install verification failed. Keep the backup and check the DLL."
        )


def run(path, check, restore):
    backup = path.with_name(path.name + ".mom-original.bak")
    before = path.read_bytes()
    current = digest(before)
    print(f"Assembly: {path}\nSHA-256: {current}")
    if current not in (ORIGINAL, PATCHED):
        raise ValueError("Unsupported game build or modified DLL. No changes made.")
    print("Status:", "patched (C10)" if current == PATCHED else "original (supported)")
    if check:
        return
    if current == (ORIGINAL if restore else PATCHED):
        print("Already in the requested state. No changes made.")
        return
    if backup.is_symlink():
        raise ValueError(f"Refusing symlink backup: {backup}")
    if restore:
        if not backup.is_file():
            raise ValueError(f"Original backup not found: {backup}")
        after = backup.read_bytes()
        if digest(after) != ORIGINAL:
            raise ValueError(
                "Backup is not the verified original. Refusing to restore."
            )
    else:
        after = corrected(before)
        if not backup.exists():
            with backup.open("xb") as stream:
                stream.write(before)
                stream.flush()
                os.fsync(stream.fileno())
        if not backup.is_file() or backup.read_bytes() != before:
            raise ValueError(
                f"Conflicting backup; neither file was overwritten: {backup}"
            )
    print(f"Backup: {backup}")
    replace_verified(path, before, after)
    print(
        "Original restored and verified."
        if restore
        else "Terrain fix applied and verified against C10."
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "target", type=Path, help="Game folder, Sikarugir .app, or Assembly-CSharp.dll"
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--check",
        action="store_true",
        help="Report the installed version without changing files",
    )
    mode.add_argument(
        "--restore",
        action="store_true",
        help="Restore the verified backup instead of applying the patch",
    )
    args = parser.parse_args()
    try:
        run(locate(args.target), args.check, args.restore)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Error: {exc}\n")


if __name__ == "__main__":
    main()
