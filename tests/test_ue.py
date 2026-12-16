import os
import subprocess
import sys
import unittest
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from tools import ue


class ToolchainTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.asset = self.root / "测试 Sample.uasset"
        self.asset.write_bytes(b"test")
        self.output = self.root / "results"

    def test_tool_resolution(self):
        override = self.root / "custom bin"
        local = self.root / ".bin"
        name = "repak.exe" if os.name == "nt" else "repak"
        for folder in (override, local):
            folder.mkdir()
            (folder / name).touch(mode=0o755)
        with patch.dict(os.environ, DRG_TOOLS=str(override)), patch.object(ue, "BIN", local):
            self.assertEqual(ue.find_tool("repak"), str(override / name))
            (override / name).unlink()
            self.assertEqual(ue.find_tool("repak"), str(local / name))
            with self.assertRaises(FileNotFoundError):
                ue.find_tool("missing-test-executable-123456")

    def test_refuses_existing_output_and_packing_inside_input(self):
        self.output.mkdir()
        for args in (["verify", self.asset, self.output], ["pack", self.root, self.root / "out.pak"]):
            with redirect_stderr(StringIO()) as error, self.assertRaises(SystemExit) as failure:
                ue.main(list(map(str, args)))
            self.assertEqual(failure.exception.code, 1)
            self.assertIn("输出", error.getvalue())
        self.assertEqual(list(self.output.iterdir()), [])
        self.assertFalse((self.root / "out.pak").exists())

    def test_partial_analysis_is_not_published(self):
        mapping = self.root / "game.usmap"
        mapping.touch()
        args = ["analyze", self.asset, self.output, "--ue-version", "VER_UE5_6", "--mappings", mapping]
        results = [subprocess.CompletedProcess([], 0), subprocess.CompletedProcess([], 1, b"bad asset")]
        with (
            patch.object(ue, "find_tool", return_value="studio"),
            patch.object(subprocess, "run", side_effect=results) as run,
        ):
            with redirect_stderr(StringIO()) as error, self.assertRaises(SystemExit) as failure:
                ue.main(list(map(str, args)))
        self.assertEqual(failure.exception.code, 1)
        self.assertIn("bad asset", error.getvalue())
        self.assertFalse(self.output.exists())
        for call in run.call_args_list:
            self.assertIn("VER_UE5_6", call.args[0])
            self.assertIn(mapping, call.args[0])
            self.assertFalse(Path(call.kwargs["cwd"]).exists())

    def test_repak_round_trip(self):
        try:
            ue.find_tool("repak")
        except FileNotFoundError as exc:
            self.skipTest(str(exc))
        source = self.root / "stage"
        source.mkdir()
        (source / "sample.txt").write_bytes(b"test")
        pak = self.root / "mod test.pak"
        for args in (["pack", source, pak], ["unpack", pak, self.output]):
            subprocess.run([sys.executable, ue.__file__, *args], check=True, stdout=subprocess.PIPE)
        self.assertEqual((self.output / "sample.txt").read_bytes(), b"test")
