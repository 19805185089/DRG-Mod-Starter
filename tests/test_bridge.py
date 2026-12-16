"""Exercise the generated interfaces, including real asset readback when installed."""

import json
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from tools.bridge import build_bridge, render_asset
from tools.ue import STUDIO, find_tool

MOD = {
    "id": "MapNotes",
    "name": '探险 "{{author}}"',
    "author": "Team \\ A",
    "version": "1.2.3",
    "pageTitle": "选项",
    "ui": True,
}
CLASSES = ("InitSpacerig", "InitCave", "SettingsPage", "Overlay")


def localized_fields(asset):
    """Read the public UE output parameter, value and localization ID for each assignment."""
    for export in asset["Exports"]:
        for instruction in export.get("ScriptBytecode") or ():
            text = instruction.get("Expression", {}).get("Value")
            if isinstance(text, dict) and "LocalizedKey" in text:
                field = instruction["Variable"]["Variable"]["New"]["Path"][0]
                yield field, text["LocalizedSource"]["Value"], text["LocalizedKey"]["Value"]


class BridgeTests(unittest.TestCase):
    def assert_contract(self, data, name, mod):
        self.assertIn(f"/Game/{mod['id']}/{name}", data["NameMap"])
        self.assertIn(name + "_C", [item["ObjectName"] for item in data["Exports"]])
        if name == "Overlay":
            self.assertFalse(any("_ModHub" in x for x in data["NameMap"]))
            expected = {}
        elif name == "SettingsPage":
            expected = {"PageName": mod["pageTitle"]}
        else:
            self.assertIn("SettingsPages", data["NameMap"])
            expected = {"ModName": mod["name"], "ModAuthor": mod["author"], "ModVersion": mod["version"]}
        self.assertEqual({k: value for k, value, _ in localized_fields(data)}, expected)

    def test_text_escaping_and_namespace_isolation(self):
        identities = set()
        for mod in (MOD, dict(MOD, id="SecondMod", author=MOD["name"])):
            for name in CLASSES:
                data = render_asset(mod, name)
                self.assert_contract(data, name, mod)
                self.assertEqual(data, render_asset(mod, name))
                keys = [data["PackageGuid"]] + [key for _, _, key in localized_fields(data)]
                for key in keys:
                    self.assertNotIn(key, identities)
                    identities.add(key)

    def test_invalid_package_id_rejected_before_invoking_tools(self):
        with TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                build_bridge(dict(MOD, id="A/../B"), Path(tmp) / "bad.pak", repak="", studio="")
            self.assertFalse(list(Path(tmp).iterdir()))

    def test_pak_readback(self):
        try:
            repak, studio = find_tool("repak"), find_tool(STUDIO)
        except FileNotFoundError as exc:
            self.skipTest(str(exc))

        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            pak = root / "中文 sample.pak"
            build_bridge(MOD, pak, repak=repak, studio=studio)
            rebuilt = root / "rebuilt.pak"
            build_bridge(MOD, rebuilt, repak=repak, studio=studio)
            self.assertEqual(pak.read_bytes(), rebuilt.read_bytes())
            subprocess.run(
                [repak, "unpack", pak, "-o", "unpacked"], cwd=root, check=True, capture_output=True
            )
            folder = root / "unpacked" / "FSD" / "Content" / MOD["id"]
            for name in CLASSES:
                binary = folder / f"{name}.uasset"
                target = root / f"{name}.json"
                subprocess.run(
                    [studio, "json", binary, "--ue-version", "VER_UE4_27", "--out", target],
                    cwd=root,
                    check=True,
                    capture_output=True,
                )
                self.assert_contract(json.loads(target.read_bytes()), name, MOD)
