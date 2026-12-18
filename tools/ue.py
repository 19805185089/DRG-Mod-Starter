"""Small, platform-independent adapter for repak and UAssetStudio."""

import argparse
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

BIN = Path(__file__).resolve().parents[1] / ".bin"
STUDIO = "UAssetStudio.Cli"


def find_tool(name: str) -> str:
    """Return an absolute executable path, including when the working directory changes."""
    if os.name == "nt":
        name += ".exe"
    for folder in (os.environ.get("DRG_TOOLS"), BIN):
        if folder:
            path = Path(folder).expanduser() / name
            if path.is_file() and os.access(path, os.X_OK):
                return str(path.resolve())
    path = shutil.which(name)
    if path:
        return str(Path(path).resolve())
    raise FileNotFoundError(f"找不到 {name}。请配置 DRG_TOOLS、项目 .bin 或 PATH，见 docs/toolchain.md")


def run_tool(work, *args):
    """Keep Studio scratch files local and repak's write order deterministic."""
    env = dict(os.environ, RAYON_NUM_THREADS="1") if args[1] == "pack" else None
    result = subprocess.run(args, cwd=work, capture_output=True, env=env)
    if result.returncode:
        detail = ((result.stdout or b"") + (result.stderr or b"")).decode(errors="replace").strip()
        raise RuntimeError(f"{Path(args[0]).name} {args[1]} 失败 ({result.returncode}) {detail}")
    return (result.stdout or b"").decode(errors="replace")


def doctor():
    errors = []
    for name in ("repak", STUDIO):
        try:
            tool = find_tool(name)
            version = subprocess.check_output([tool, "--version"], text=True).strip()
            print(f"{name}  {version}  {tool}")
        except (OSError, subprocess.CalledProcessError) as exc:
            errors.append(str(exc))
    if errors:
        raise RuntimeError("\n".join(errors))


def require_file(path: Path, *extensions: str) -> Path:
    if not path.is_file() or path.suffix.lower() not in extensions:
        raise ValueError(f"请指定有效的 {' 或 '.join(extensions)} 文件：{path}")
    return path.resolve()


def commands_for(args, result: Path):
    """Build argument lists without invoking a shell or changing the caller's cwd."""
    source = args.source.resolve()
    if args.command == "pack":
        if not source.is_dir() or args.output.suffix.lower() != ".pak":
            raise ValueError("打包需要一个源目录和一个新的 .pak 文件路径")
        return [[find_tool("repak"), "pack", source, result]]
    if args.command == "unpack":
        require_file(source, ".pak")
        return [[find_tool("repak"), "unpack", source, "-o", result]]

    require_file(source, ".uasset", ".umap")
    options = ["--ue-version", args.ue_version]
    if args.mappings:
        options.extend(["--mappings", require_file(args.mappings, ".usmap")])
    studio = find_tool(STUDIO)
    result.mkdir()
    if args.command == "verify":
        return [[studio, "verify", source, *options, "--outdir", result]]
    return [
        [studio, "json", source, *options, "--out", result / f"{source.stem}.json"],
        [studio, "decompile", source, *options, "--outdir", result, "--meta"],
        [studio, "cfg", source, *options, "--outdir", result],
    ]


def run_job(args):
    target = args.output.absolute()
    if target.exists() or target.is_symlink():
        raise FileExistsError(f"输出已存在，请换一个路径：{target}")

    if args.command == "pack" and args.source.resolve() in target.resolve().parents:
        raise ValueError("请把 .pak 输出到源目录外")

    # Some Studio versions write old.json and new.json in the current directory.
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as stage:
        result = Path(stage) / ("result.pak" if args.command == "pack" else "result")
        for cmd in commands_for(args, result):
            run_tool(stage, *cmd)
        result.rename(target)
    print(target)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True, dest="command")
    commands.add_parser("doctor", help="检查两个工具能否启动")
    for command, help_text in (
        ("pack", "目录 → PAK"),
        ("unpack", "PAK → 目录"),
        ("analyze", "蓝图 → JSON、KMS、元数据和控制流图"),
        ("verify", "反编译并回编译蓝图，执行上游校验"),
    ):
        sub = commands.add_parser(command, help=help_text)
        sub.add_argument("source", type=Path)
        sub.add_argument("output", type=Path, help="新的输出路径")
        if command in ("analyze", "verify"):
            sub.add_argument("--ue-version", default="VER_UE4_27")
            sub.add_argument("--mappings", type=Path, help="与游戏版本匹配的 .usmap")
    args = parser.parse_args(argv)
    try:
        if args.command == "doctor":
            doctor()
        else:
            run_job(args)
    except (OSError, RuntimeError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
