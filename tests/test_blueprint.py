"""Generate, build and inspect the default template outside the checkout."""

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from build import ROOT
from tools.blueprint import actor, check_actor
from tools.ue import STUDIO, find_tool


class BlueprintTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name).resolve()
        self.project = self.work / "含空格 project"
        subprocess.run(
            [sys.executable, ROOT / "new.py", self.project, "--id", "RigTest"],
            check=True, cwd=self.work, capture_output=True,
        )

    def test_default_project_is_standalone(self):
        files = {p.relative_to(self.project).as_posix() for p in self.project.rglob("*")}
        self.assertIn("src/InitCave.kms", files)
        self.assertIn("docs/troubleshooting.md", files)
        self.assertFalse(files & {"runtime", "package.json", "src/mod.js", "bridge/actor.json", ".bin"})
        self.assertEqual(json.loads((self.project / "mod.json").read_bytes())["type"], "blueprint")

    def test_invalid_event_and_package_identity(self):
        path = "/Game/RigTest/InitCave"
        data = actor(self.project, path, "InitCave")
        check_actor(data, path, "InitCave")
        other = actor(self.project, "/Game/Other/InitCave", "InitCave")
        self.assertNotEqual(data["PackageGuid"], other["PackageGuid"])
        data["Exports"][2]["ClassIndex"] = 0
        with self.assertRaisesRegex(ValueError, "ReceiveBeginPlay"):
            check_actor(data, path, "InitCave")

    def test_two_maps_and_rejected_edit(self):
        try:
            repak, studio = find_tool("repak"), find_tool(STUDIO)
        except FileNotFoundError as error:
            self.skipTest(str(error))
        env = dict(os.environ, DRG_TOOLS=str(Path(repak).parent),
                   PATH=str(Path(studio).parent) + os.pathsep + os.environ["PATH"])
        cave = self.project / "src/InitCave.kms"
        rig = self.project / "src/InitSpacerig.kms"
        rig.write_text(cave.read_text().replace("InitCave_C", "InitSpacerig_C"))
        command = [sys.executable, self.project / "build.py"]
        package = self.project / "dist/RigTest-1.0.0.zip"

        def build_package():
            subprocess.run(command, check=True, cwd=self.work, env=env, stdout=subprocess.PIPE)
            return package.read_bytes()

        original = build_package()
        self.assertEqual(build_package(), original)
        with ZipFile(package) as archive:
            self.assertEqual(archive.namelist(), ["RigTest_P.pak"])
            archive.extractall(self.work)
        subprocess.run([repak, "unpack", "RigTest_P.pak", "-o", "read"], cwd=self.work,
                       check=True, capture_output=True)
        for entry in ("InitCave", "InitSpacerig"):
            asset = self.work / "read/FSD/Content/RigTest" / (entry + ".uasset")
            subprocess.run([studio, "json", asset, "--out", "read.json"], cwd=self.work,
                           check=True, capture_output=True)
            data = json.loads((self.work / "read.json").read_bytes())
            self.assertIn("IsDedicatedServer", data["NameMap"])
            self.assertFalse(any("_ModHub" in v for v in data["NameMap"]))
            for event, value in (("ReceiveBeginPlay", "True"), ("ReceiveEndPlay", "False")):
                index = dict(data["Exports"][0]["FuncMap"])[event]
                code = data["Exports"][index - 1]["ScriptBytecode"]
                self.assertIn("EX_" + value, json.dumps(code))
        rig.write_bytes(cave.read_bytes())
        failed = subprocess.run(command, cwd=self.work, env=env, capture_output=True)
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn(b"InitSpacerig_C", failed.stderr)
        self.assertEqual(package.read_bytes(), original)
