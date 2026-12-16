"""Package one DRG JavaScript mod from a small, explicit set of inputs."""

import hashlib
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from tools.bridge import build_bridge
from tools.ue import find_tool

ROOT = Path(__file__).resolve().parent
RUNTIME = ("app.js", "unreal.js", "settings.js")
UI = ("menu.js", "hud.js")


def validate(manifest: dict) -> None:
    if not isinstance(manifest, dict) or not isinstance(manifest.get("ui"), bool):
        raise ValueError("mod.json 需要布尔值 ui")
    keys = ("id", "name", "author", "version") + (("pageTitle",) if manifest["ui"] else ())
    for key in keys:
        value = manifest.get(key)
        if not isinstance(value, str) or not value.strip() or not value.isprintable():
            raise ValueError(f"请检查 mod.json 的 {key}")
    mod_id = manifest["id"]
    if not re.fullmatch(r"[A-Z][A-Za-z0-9]{0,63}", mod_id) or re.fullmatch(
        r"CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9]", mod_id, re.I
    ):
        raise ValueError("id 需要以大写英文字母开头，仅含英文字母和数字，且为有效的 Windows 目录名")
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+(?:-[A-Za-z0-9.-]+)?", manifest["version"]):
        raise ValueError("version 应为 1.0.0 或 1.0.0-rc.1 等格式")


def entrypoint(manifest: dict) -> str:
    metadata = json.dumps({key: manifest[key] for key in ("id", "version")})
    lines = [
        'import { start } from "./runtime/app.js";',
        'import mod from "./src/mod.js";',
    ]
    ui = ""
    if manifest["ui"]:
        lines += [
            'import { createMenu } from "./runtime/menu.js";',
            'import { createHud } from "./runtime/hud.js";',
        ]
        ui = ", { createMenu, createHud }"
    return "\n".join([*lines, "", f"start({metadata}, mod{ui});", ""])


def sources(root: Path, ui: bool):
    for name in RUNTIME + (UI if ui else ()):
        yield root / "runtime" / name
    source = root / "src"
    if source.is_symlink():
        raise ValueError("src 需要是项目内的普通目录")
    if not (source / "mod.js").is_file():
        raise FileNotFoundError("缺少 src/mod.js")
    for path in sorted(source.rglob("*.js")):
        relative = path.relative_to(source)
        if any(part.startswith(".") or part == "node_modules" for part in relative.parts):
            continue
        if not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(source.resolve()):
            raise ValueError(f"脚本必须是项目内的普通文件：{relative}")
        yield path


def build(root: Path = ROOT) -> Path:
    manifest = json.loads((root / "mod.json").read_text(encoding="utf-8"))
    validate(manifest)
    mod_id = manifest["id"]
    target = root / "dist" / f"{mod_id}-{manifest['version']}.zip"
    target.parent.mkdir(exist_ok=True)

    with TemporaryDirectory(dir=target.parent) as temp:
        archive = Path(temp) / target.name
        with ZipFile(archive, "w") as package:

            def store(name, data):
                # Stable timestamps and file permissions keep successive builds comparable.
                info = ZipInfo(name)
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                package.writestr(info, data, compress_type=ZIP_DEFLATED)

            store("js/main.js", entrypoint(manifest))
            for path in sources(root, manifest["ui"]):
                store("js/" + path.relative_to(root).as_posix(), path.read_text(encoding="utf-8"))
            if manifest["ui"]:
                pak = Path(temp) / f"{mod_id}_P.pak"
                build_bridge(manifest, pak, repak=find_tool("repak"), studio=find_tool("UAssetStudio.Cli"))
                store(pak.name, pak.read_bytes())
        archive.replace(target)
    return target


if __name__ == "__main__":
    try:
        output = build()
    except (OSError, ValueError, RuntimeError) as error:
        raise SystemExit(str(error)) from None
    print(output)
    print("SHA-256", hashlib.sha256(output.read_bytes()).hexdigest())
