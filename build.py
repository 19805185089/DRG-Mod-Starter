"""Build one MintCat ZIP. Only replace the previous package after validation."""

import hashlib
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from tools.ue import STUDIO, find_tool

ROOT = Path(__file__).resolve().parent


def validate(manifest: dict) -> None:
    if not isinstance(manifest, dict):
        raise ValueError("mod.json 应为对象")
    kind = manifest.get("type", "js")  # Older JS manifests only have ui.
    if kind not in ("blueprint", "js"):
        raise ValueError("type 应为 blueprint 或 js")
    keys = ("id", "version")
    if kind == "js":
        if not isinstance(manifest.get("ui"), bool):
            raise ValueError("JS 模式需要布尔值 ui")
        keys += ("name", "author") + (("pageTitle",) if manifest["ui"] else ())
    for key in keys:
        value = manifest.get(key)
        if not isinstance(value, str) or not value.strip() or not value.isprintable():
            raise ValueError(f"请检查 mod.json 的 {key}")
    if not re.fullmatch(r"[A-Z][A-Za-z0-9]{0,63}", manifest["id"]) or re.fullmatch(
        r"CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9]", manifest["id"], re.I
    ):
        raise ValueError("id 需要以大写英文字母开头，仅含英文字母和数字，且为有效的 Windows 目录名")
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+(?:-[A-Za-z0-9.-]+)?", manifest["version"]):
        raise ValueError("version 应为 1.0.0 或 1.0.0-rc.1 等格式")


def store(package, name, data):
    info = ZipInfo(name)
    info.create_system = 3
    info.external_attr = 0o100644 << 16
    package.writestr(info, data, compress_type=ZIP_DEFLATED)


def package_blueprint(root, mod_id, archive):
    from tools.blueprint import compile_entries, verify_package

    pak = archive.with_name(f"{mod_id}_P.pak")
    repak, studio = find_tool("repak"), find_tool(STUDIO)
    entries = compile_entries(root, mod_id, pak, repak, studio)
    with ZipFile(archive, "w") as package:
        store(package, pak.name, pak.read_bytes())
    verify_package(archive, pak, mod_id, entries, repak, studio)


def package_js(root, manifest, archive):
    from tools.javascript import entrypoint, sources

    with ZipFile(archive, "w") as package:
        store(package, "js/main.js", entrypoint(manifest))
        for path in sources(root, manifest["ui"]):
            store(package, "js/" + path.relative_to(root).as_posix(), path.read_text(encoding="utf-8"))
        if manifest["ui"]:
            from tools.bridge import build_bridge

            pak = archive.with_name(f"{manifest['id']}_P.pak")
            build_bridge(manifest, pak, repak=find_tool("repak"), studio=find_tool(STUDIO))
            store(package, pak.name, pak.read_bytes())


def build(root: Path = ROOT) -> Path:
    manifest = json.loads((root / "mod.json").read_text(encoding="utf-8"))
    validate(manifest)
    target = root / "dist" / f"{manifest['id']}-{manifest['version']}.zip"
    target.parent.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=target.parent) as temp:
        archive = Path(temp) / target.name
        if manifest.get("type") == "blueprint":
            package_blueprint(root, manifest["id"], archive)
        else:
            package_js(root, manifest, archive)
        archive.replace(target)
    return target


if __name__ == "__main__":
    try:
        output = build()
    except (OSError, ValueError, RuntimeError) as error:
        raise SystemExit(str(error)) from None
    print(output)
    print("SHA-256", hashlib.sha256(output.read_bytes()).hexdigest())
