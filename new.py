"""Create a standalone project without inheriting build output or local credentials."""

import argparse
import json
import os
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

from build import ROOT, RUNTIME, UI, validate

# Explicit inputs keep local credentials, build artifacts and example-specific tests out.
PROJECT_FILES = (
    ".gitignore",
    "build.py",
    "package.json",
    "SOURCES.md",
    "tools/ue.py",
    "tools/bridge.py",
    "tools/mac.patch",
    "docs/toolchain.md",
    "docs/runtime.md",
    "bridge/README.md",
    "bridge/ue427.json",
    "bridge/actor.json",
    "bridge/page.json",
    "bridge/overlay.json",
    "tests/test_bridge.py",
    "tests/test_ue.py",
    "tests/menu.test.mjs",
    "tests/app.test.mjs",
    "tests/hud.test.mjs",
    "tests/settings.test.mjs",
    *(f"runtime/{name}" for name in RUNTIME + UI),
)

STARTER = """export default {
  onEnter({ id, log }) {
    log(id + " ready");
  },
};
"""
UI_STARTER = """export default {
  fields: {
    enabled: { type: "toggle", label: "Enabled", default: true },
  },

  onTick({ id, hud, settings }) {
    if (settings.get("enabled")) hud.show(id);
    else hud.hide();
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
        project.mkdir()
        for file in PROJECT_FILES:
            path = project / file
            path.parent.mkdir(parents=True, exist_ok=True)
            copyfile(ROOT / file, path)
        (project / "src").mkdir()
        (project / "src/mod.js").write_text(UI_STARTER if manifest["ui"] else STARTER, encoding="utf-8")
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
    parser.add_argument("--name", help="菜单名称，默认为 id")
    parser.add_argument("--author", required=True)
    parser.add_argument("--script-only", action="store_true", help="安装包仅含 JS")
    parser.add_argument("--link-tools", action="store_true", help="链接模板的本地 .bin")
    args = parser.parse_args()
    mod_id = args.id or args.destination.name
    manifest = dict(
        id=mod_id,
        name=args.name or mod_id,
        author=args.author,
        version="1.0.0",
        ui=not args.script_only,
        pageTitle="Settings",
    )
    try:
        create(args.destination, manifest, args.link_tools)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(args.destination.resolve())


if __name__ == "__main__":
    main()
