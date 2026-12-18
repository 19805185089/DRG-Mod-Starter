"""Smoke-test independent projects and the actual modules inside their installers."""

import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

from build import build, validate
from new import create
from tools.ue import find_tool

MOD = dict(id="RigHint", name="钻台提示", author="Example", version="1.0.0", pageTitle="设置", ui=True)


class ScaffoldTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.project = self.work / "含空格 test"

    def test_generated_script_installs_without_tools_and_ignores_unrelated_files(self):
        create(self.project, dict(MOD, ui=False))
        self.assertFalse((self.project / ".bin").exists())
        script = self.project / "src"
        (script / "private.txt").write_text("local")
        (script / ".scratch.js").write_text("local")
        (script / "extra").mkdir()
        (script / "extra/helper.js").write_text("export const value = 3;")
        subprocess.run(
            [sys.executable, self.project / "build.py"],
            cwd=self.work,
            check=True,
            stdout=subprocess.PIPE,
            env=dict(os.environ, PATH="", DRG_TOOLS=""),
        )
        with ZipFile(self.project / "dist/RigHint-1.0.0.zip") as archive:
            self.assertEqual(
                set(archive.namelist()),
                {
                    "js/main.js",
                    "js/src/mod.js",
                    "js/src/extra/helper.js",
                    "js/runtime/app.js",
                    "js/runtime/unreal.js",
                    "js/runtime/settings.js",
                },
            )
            archive.extractall(self.work / "install")
        if shutil.which("node"):
            entry = self.work / "install"
            (entry / "package.json").write_text('{"type":"module"}')
            subprocess.run(
                [
                    "node",
                    "--input-type=module",
                    "-e",
                    """
                const noop = () => {};
                Object.assign(globalThis, {
                  RegisterLoadMapPreHook: noop, RegisterLoadMapPostHook: noop,
                  getGameDirectory: () => "FSD", setInterval: noop, print: noop,
                });
                await import("./js/main.js");
            """,
                ],
                cwd=entry,
                check=True,
            )

    def test_invalid_manifest_or_existing_destination_is_not_written(self):
        for attrs in ({"id": "Bad/Name"}, {"id": "Nul"}, {"ui": "false"}, {"version": "../bad"}):
            with self.assertRaises(ValueError):
                validate(dict(MOD, **attrs))
        self.project.mkdir()
        with self.assertRaises(FileExistsError):
            create(self.project, MOD)
        self.assertEqual(list(self.project.iterdir()), [])

    @unittest.skipIf(os.name == "nt", "Directory symlinks require privileges on Windows")
    def test_link_tools_with_symlinked_parent(self):
        nested = self.work / "deep" / "real"
        nested.mkdir(parents=True)
        alias = self.work / "alias"
        alias.symlink_to(nested, target_is_directory=True)
        template = self.work / "template"
        create(template, dict(MOD, ui=False))
        (template / ".bin").mkdir()
        with patch("new.ROOT", template):
            create(alias / MOD["id"], dict(MOD, ui=False), link_tools=True)
        self.assertTrue((nested / MOD["id"] / ".bin").samefile(template / ".bin"))

    def test_rejected_input_preserves_last_successful_package(self):
        create(self.project, dict(MOD, ui=False))
        package = build(self.project)
        original = package.read_bytes()
        (self.project / "src/mod.js").unlink()
        with self.assertRaises(FileNotFoundError):
            build(self.project)
        self.assertEqual(package.read_bytes(), original)

    def test_ui_installer_is_reproducible_and_isolated(self):
        try:
            tools = {name: find_tool(name) for name in ("repak", "UAssetStudio.Cli")}
        except FileNotFoundError as error:
            self.skipTest(str(error))
        create(self.project, MOD)
        with patch("build.find_tool", side_effect=tools.__getitem__):
            first = build(self.project).read_bytes()
            package = build(self.project)
        self.assertEqual(first, package.read_bytes())
        with ZipFile(package) as archive:
            self.assertIn("RigHint_P.pak", archive.namelist())
            self.assertIn("js/runtime/menu.js", archive.namelist())
            self.assertIn("js/runtime/hud.js", archive.namelist())
            self.assertNotIn(b"LocalClock", archive.read("js/main.js"))
            self.assertIn(b"RigHint", archive.read("js/main.js"))
            self.assertIsNone(archive.testzip())
