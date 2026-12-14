import contextlib
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import patch_mom as mom


class PatchTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.game = self.root / "Test Wrapper.app/Contents/SharedSupport/prefix/drive_c/Game Folder"
        self.dll = self.game / mom.GAME_DLL
        self.dll.parent.mkdir(parents=True)
        (self.game / "MoM.exe").touch()
        self.backup = self.dll.with_name(mom.DLL + ".mom-original.bak")
        # Distinct synthetic bytes make every moved range observable without a DLL.
        self.original = bytes(375240) + bytes(range(172)) + b"suffix"
        order = [*range(81), *range(159, 166), 86, 87, *range(88, 97),
                 *range(81, 86), *range(99, 159), 97, 98, *range(166, 172)]
        self.expected = bytes(375240) + bytes(order) + b"suffix"
        self.dll.write_bytes(self.original)
        hashes = patch.multiple(mom, ORIGINAL=mom.digest(self.original), PATCHED=mom.digest(self.expected))
        hashes.start()
        self.addCleanup(hashes.stop)

    def invoke(self, check=False, restore=False):
        with contextlib.redirect_stdout(io.StringIO()):
            mom.run(self.dll, check, restore)

    def test_paths_and_ambiguous_wrapper(self):
        app = self.root / "Test Wrapper.app"
        for path in (app, self.game, self.dll):
            self.assertEqual(mom.locate(path), self.dll)
        second = self.game.parent / "Other"
        (second / mom.GAME_DLL).parent.mkdir(parents=True)
        (second / mom.GAME_DLL).touch()
        (second / "MoM.exe").touch()
        with self.assertRaises(ValueError):
            mom.locate(app)

    def test_check_is_read_only(self):
        self.invoke(check=True)
        self.assertFalse(self.backup.exists())
        self.assertEqual(self.dll.read_bytes(), self.original)

    def test_round_trip_and_repeated_runs(self):
        for restore in (False, False, True, True, False):
            self.invoke(restore=restore)
            self.assertEqual(self.dll.read_bytes(), self.original if restore else self.expected)
            self.assertEqual(self.backup.read_bytes(), self.original)

    def test_unknown_input(self):
        self.dll.write_bytes(b"different version")
        for check, restore in ((True, False), (False, False), (False, True)):
            with self.assertRaises(ValueError):
                self.invoke(check, restore)
        self.assertEqual(self.dll.read_bytes(), b"different version")
        self.assertFalse(self.backup.exists())

    def test_conflicting_backup(self):
        self.backup.write_bytes(b"other")
        with self.assertRaises(ValueError):
            self.invoke()
        self.assertEqual(self.dll.read_bytes(), self.original)
        self.assertEqual(self.backup.read_bytes(), b"other")

    def test_missing_or_bad_restore_source(self):
        self.dll.write_bytes(self.expected)
        for content in (None, b"corrupt"):
            if content is not None:
                self.backup.write_bytes(content)
            with self.assertRaises(ValueError):
                self.invoke(restore=True)
            self.assertEqual(self.dll.read_bytes(), self.expected)

    def test_reject_symlinks(self):
        self.backup.symlink_to(self.dll)
        with self.assertRaises(ValueError):
            self.invoke()
        link = self.root / mom.DLL
        link.symlink_to(self.dll)
        with self.assertRaises(ValueError):
            mom.locate(link)

    def test_failed_replacement_preserves_target(self):
        with patch.object(mom.os, "replace", side_effect=OSError("test")):
            with self.assertRaises(OSError):
                self.invoke()
        self.assertEqual(self.dll.read_bytes(), self.original)
        self.assertEqual(set(self.dll.parent.iterdir()), {self.dll, self.backup})

    def test_wrong_output_hash(self):
        with patch.object(mom, "PATCHED", "wrong"):
            with self.assertRaises(ValueError):
                self.invoke()
        self.assertFalse(self.backup.exists())
        self.assertEqual(self.dll.read_bytes(), self.original)


class LocalAssemblyTests(unittest.TestCase):
    @unittest.skipUnless(os.environ.get("MOM_ORIGINAL_DLL"), "optional local assembly not supplied")
    def test_cli_round_trip(self):
        original = Path(os.environ["MOM_ORIGINAL_DLL"]).expanduser().read_bytes()
        self.assertEqual(mom.digest(original), mom.ORIGINAL)
        with tempfile.TemporaryDirectory() as tmp:
            dll = Path(tmp) / mom.DLL
            dll.write_bytes(original)
            command = [sys.executable, mom.__file__, str(dll)]
            for flags, expected in ((["--check"], mom.ORIGINAL), ([], mom.PATCHED),
                                    ([], mom.PATCHED), (["--restore"], mom.ORIGINAL)):
                subprocess.run(command + flags, check=True, stdout=subprocess.PIPE)
                self.assertEqual(mom.digest(dll.read_bytes()), expected)
            self.assertEqual(dll.read_bytes(), original)
