"""Patch cooked UE 4.27 Actors, then inspect the contents of the MintCat ZIP."""

import json
import re
from uuid import NAMESPACE_URL, uuid5
from zipfile import ZipFile

from tools.ue import run_tool

ENTRIES = {"InitCave", "InitSpacerig"}
EVENTS = {"ReceiveBeginPlay", "ReceiveEndPlay"}


def actor(root, package, name):
    template = (root / "tools/actor.json").read_text(encoding="utf-8")
    template = template.replace("{{package}}", package).replace("{{class}}", name + "_C")
    header = json.loads((root / "bridge/ue427.json").read_text(encoding="utf-8"))
    header.update(json.loads(template.replace("{{default}}", f"Default__{name}_C")))
    header["PackageGuid"] = "{" + str(uuid5(NAMESPACE_URL, package)).upper() + "}"
    return header


def compile_entries(root, mod_id, pak, repak, studio):
    source = root / "src"
    files = sorted(source.glob("*.kms"))
    if source.is_symlink() or not files:
        raise ValueError("src/ 下需要 InitCave.kms 或 InitSpacerig.kms")
    work = pak.parent
    folder = work / "stage/FSD/Content" / mod_id
    folder.mkdir(parents=True)
    for script in files:
        name = script.stem
        if script.is_symlink() or not script.is_file() or name not in ENTRIES:
            raise ValueError(f"不支持的入口：{script.name}")
        code = script.read_text(encoding="utf-8-sig")
        if not re.search(rf"^\s*class\s+{name}_C\s*:\s*Actor\b", code, re.M):
            raise ValueError(f"{script.name} 的类名应为 {name}_C")
        data = actor(root, f"/Game/{mod_id}/{name}", name)
        base = work / f"{name}.uasset"
        spec = work / f"{name}.json"
        spec.write_text(json.dumps(data), encoding="utf-8")
        run_tool(work, studio, "json", spec, "--ue-version", "VER_UE4_27", "--out", base)
        run_tool(work, studio, "compile", script.resolve(), "--asset", base, "--out", folder / base.name)
    run_tool(work, repak, "pack", work / "stage", pak, "--version", "V8B", "-m", "../../../")
    return [script.stem for script in files]


def check_actor(data, package, name):
    exports = data.get("Exports")
    if not exports:
        raise ValueError(f"{package} 缺少蓝图导出")
    cls = exports[0]
    if package not in data["NameMap"] or cls["ObjectName"] != name + "_C":
        raise ValueError(f"蓝图路径或类名不符：{package}")
    functions = dict(cls.get("FuncMap") or [])
    for event in EVENTS:
        index = functions.get(event, 0)
        if not 0 < index <= len(exports):
            raise ValueError(f"{package} 缺少 {event}")
        fn = exports[index - 1]
        if (fn["ObjectName"] != event or not fn.get("ClassIndex")
                or fn.get("OuterIndex") != 1 or not fn.get("ScriptBytecode")):
            raise ValueError(f"{package} 的 {event} 无效")


def verify_package(archive, pak, mod_id, entries, repak, studio):
    work = archive.parent
    with ZipFile(archive) as package:
        if package.namelist() != [pak.name]:
            raise ValueError("蓝图 ZIP 根目录应只有一个 PAK")
        pak.write_bytes(package.read(pak.name))
    unpacked = work / "unpacked"
    run_tool(work, repak, "unpack", pak, "-o", unpacked)
    folder = unpacked / "FSD/Content" / mod_id
    expected = {folder / f"{name}.{ext}" for name in entries for ext in ("uasset", "uexp")}
    if {p for p in unpacked.rglob("*") if p.is_file()} != expected:
        raise ValueError("PAK 内的资产清单不符")
    for name in entries:
        asset = folder / f"{name}.uasset"
        decoded = work / f"{name}.read.json"
        run_tool(work, studio, "json", asset, "--out", decoded)
        check_actor(json.loads(decoded.read_bytes()), f"/Game/{mod_id}/{name}", name)
        run_tool(work, studio, "verify", asset, "--outdir", work)
