"""UE4SS JavaScript entrypoint and explicit package inputs."""

import json
from pathlib import Path

RUNTIME = ("app.js", "unreal.js", "settings.js")
UI = ("menu.js", "hud.js")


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
