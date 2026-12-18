"""Create a standalone MintCat project without copying tools or local output."""

import argparse
import json
import os
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

from build import ROOT, validate
from tools.javascript import RUNTIME, UI

COMMON = (".gitignore", "build.py", "tools/ue.py", "docs/toolchain.md", "tools/mac.patch")
BLUEPRINT = (
    "bridge/ue427.json", "tools/actor.json", "tools/blueprint.py", "src/InitCave.kms",
    "docs/blueprint.md", "docs/troubleshooting.md",
)
JS = (
    "tools/javascript.py", "package.json", "docs/runtime.md",
    *(f"runtime/{name}" for name in RUNTIME),
    "tests/app.test.mjs", "tests/settings.test.mjs",
)
JS_UI = (
    "tools/bridge.py", "bridge/README.md", "bridge/ue427.json",
    "bridge/actor.json", "bridge/page.json", "bridge/overlay.json",
    *(f"runtime/{name}" for name in UI),
    "tests/test_bridge.py", "tests/menu.test.mjs", "tests/hud.test.mjs",
)
SCRIPT = """export default {
  onEnter({ id, log }) {
    log(id + " ready");
  },
};
"""


def create(destination: Path, manifest: dict, link_tools=False):
    validate(manifest)
    if destination.is_symlink() or destination.exists():
        raise FileExistsError(f"目标已存在，请指定一个新目录：{destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as temp:
        project = Path(temp) / "project"
        blueprint = manifest.get("type") == "blueprint"
        files = BLUEPRINT if blueprint else JS + (JS_UI if manifest["ui"] else ())
        for file in COMMON + files:
            path = project / file
            path.parent.mkdir(parents=True, exist_ok=True)
            copyfile(ROOT / file, path)
        if not blueprint:
            (project / "src").mkdir()
            if manifest["ui"]:
                copyfile(ROOT / "examples/clock.js", project / "src/mod.js")
            else:
                (project / "src/mod.js").write_text(SCRIPT, encoding="utf-8")
        config = json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
        (project / "mod.json").write_text(config, encoding="utf-8")
        if link_tools:
            if not (ROOT / ".bin").is_dir():
                raise FileNotFoundError("模板目录没有 .bin，请先配置工具或省略 --link-tools")
            link = os.path.relpath(ROOT / ".bin", destination.resolve())
            (project / ".bin").symlink_to(link, target_is_directory=True)
        project.rename(destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--id", help="默认取新目录名")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--js", action="store_true", help="JS 时钟示例，含设置页和 HUD")
    mode.add_argument("--script-only", action="store_true", help="仅 JS，无菜单或 HUD")
    parser.add_argument("--name", help="JS 模式的菜单名称")
    parser.add_argument("--author", help="JS 模式的作者")
    parser.add_argument("--link-tools", action="store_true", help="链接模板的本地 .bin")
    args = parser.parse_args()
    mod_id = args.id or args.destination.name
    manifest = dict(id=mod_id, version="1.0.0", type="blueprint")
    if args.js or args.script_only:
        manifest.update(type="js", name=args.name or mod_id, author=args.author or "Example",
                        ui=args.js, pageTitle="Settings")
    elif args.name or args.author:
        parser.error("默认生成纯蓝图。要使用旧版 JS 模板，请加 --js 或 --script-only")
    try:
        create(args.destination, manifest, args.link_tools)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(args.destination.resolve())


if __name__ == "__main__":
    main()
