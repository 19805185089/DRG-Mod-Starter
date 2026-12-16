"""Generate a UE 4.27 menu bridge and an independent HUD widget for one mod."""

import hashlib
import json
import os
import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID

TEMPLATES = Path(__file__).resolve().parents[1] / "bridge"
ASSETS = {
    "InitSpacerig": "actor",
    "InitCave": "actor",
    "SettingsPage": "page",
    "Overlay": "overlay",
}
# Match *whole* JSON string values in the template, never text supplied by a user.
SLOT = re.compile(r'"\{\{([A-Za-z]+)\}\}"')


def render_asset(manifest: dict, asset: str) -> dict:
    package = f"/Game/{manifest['id']}/{asset}"

    def key(field: str) -> str:
        return hashlib.sha256(f"{package}/{field}".encode()).hexdigest()[:32].upper()

    values = {
        "packagePath": package,
        "className": f"{asset}_C",
        "defaultObject": f"Default__{asset}_C",
        "ubergraph": f"ExecuteUbergraph_{asset}",
    }
    for field in ("name", "author", "version", "pageTitle"):
        values[field] = manifest[field]
        values[field + "Key"] = key(field)

    template = (TEMPLATES / f"{ASSETS[asset]}.json").read_text(encoding="utf-8")
    body = SLOT.sub(lambda match: json.dumps(values[match[1]], ensure_ascii=False), template)
    data = json.loads((TEMPLATES / "ue427.json").read_text(encoding="utf-8"))
    data.update(json.loads(body))
    data["PackageGuid"] = "{" + str(UUID(key("package"))).upper() + "}"
    return data


def build_bridge(manifest: dict, output: Path, *, repak: str, studio: str) -> None:
    """Build in isolation so failed conversions cannot publish a partial bridge."""
    mod_id = manifest["id"]
    if not re.fullmatch(r"[A-Z][A-Za-z0-9]*", mod_id):
        raise ValueError(f"Invalid Unreal package ID: {mod_id!r}")

    output = output.absolute()
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as temp:
        root = Path(temp)
        content = root / "stage" / "FSD" / "Content" / mod_id
        content.mkdir(parents=True)

        def run(*args, env=None):
            result = subprocess.run(args, cwd=root, capture_output=True, env=env)
            if result.returncode:
                detail = (result.stderr or result.stdout).decode(errors="replace").strip()
                raise RuntimeError(f"{Path(args[0]).name} {args[1]} failed: {detail}")
            return result.stdout.decode("utf-8", errors="replace")

        for asset in ASSETS:
            source = root / f"{asset}.json"
            source.write_text(json.dumps(render_asset(manifest, asset), ensure_ascii=False), encoding="utf-8")
            run(studio, "json", source, "--ue-version", "VER_UE4_27", "--out", content / f"{asset}.uasset")

        pak = root / "bridge.pak"
        # repak writes entries in worker completion order. A single worker preserves sorted paths.
        env = dict(os.environ, RAYON_NUM_THREADS="1")
        run(repak, "pack", root / "stage", pak, "--version", "V8B", env=env)
        expected = {f"FSD/Content/{mod_id}/{asset}.{ext}" for asset in ASSETS for ext in ("uasset", "uexp")}
        if set(run(repak, "list", pak).splitlines()) != expected:
            raise RuntimeError("Unexpected menu bridge PAK contents")
        pak.replace(output)
