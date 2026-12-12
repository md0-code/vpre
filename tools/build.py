"""Build the standalone executable and package it.

    python tools/build.py

Increments the build number shown in the window title (src/version.py), builds VPre.exe with PyInstaller, and
fills, for the current platform:
- dist/            the unpacked package: VPre.exe, README.md, LICENSE, docs/
- dist/releases/   VPre-<version>-<os>-<arch>.zip (Windows), current version only

The version is src/VERSION (tools/version.py). Needs PyInstaller (pip install -r requirements-dev.txt); UPX on PATH
compresses the executable. No tests are run.
"""

from __future__ import annotations

import platform
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from increment_build import increment_build  # noqa: E402

SRC = ROOT / "src"
ASSETS = ROOT / "assets"
DIST = ROOT / "dist"
BUILD = ROOT / "build"
NAME = "VPre"
DOCS = ["README.md", "LICENSE", "docs/CHANGELOG.md", "docs/NOTES.md", "docs/THIRD_PARTY.md"]


def _platform_tag() -> tuple[str, str]:
    os_name = "windows" if sys.platform.startswith("win") else "macos" if sys.platform == "darwin" else "linux"
    arch = {"amd64": "x64", "x86_64": "x64", "arm64": "arm64", "aarch64": "arm64"}.get(
        platform.machine().lower(), platform.machine().lower()
    )
    return os_name, arch


def _package(exe_name: str, version: str) -> Path:
    """Fill dist/ with the unpacked package and write the archive into dist/releases/."""
    for rel in DOCS:
        source = ROOT / rel
        if source.exists():
            (DIST / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, DIST / rel)

    members = [exe_name, *[rel for rel in DOCS if (DIST / rel).exists()]]
    releases = DIST / "releases"
    shutil.rmtree(releases, ignore_errors=True)
    releases.mkdir()
    os_name, arch = _platform_tag()
    archive = releases / f"{NAME}-{version}-{os_name}-{arch}.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zf:
        for member in members:
            zf.write(DIST / member, member)
    return archive


def run() -> int:
    version = (SRC / "VERSION").read_text(encoding="ascii").strip()
    exe_name = f"{NAME}.exe" if sys.platform.startswith("win") else NAME

    print(f"Build number incremented to {increment_build()}")

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--windowed",
        "--name",
        NAME,
        "--icon",
        str(ASSETS / "vpre_icon.ico"),
        "--add-data",
        f"{ASSETS / 'vpre_icon.png'}{';' if sys.platform.startswith('win') else ':'}.",
        "--add-data",
        f"{ASSETS / 'vpre_icon.ico'}{';' if sys.platform.startswith('win') else ':'}.",
        "--distpath",
        str(DIST),
        "--workpath",
        str(BUILD / "pyinstaller"),
        "--specpath",
        str(BUILD),
        str(SRC / "main.py"),
    ]

    print("Running:", " ".join(cmd))
    result = subprocess.run(cmd, cwd=str(ROOT)).returncode
    if result != 0:
        return result

    archive = _package(exe_name, version)
    print("Packaged:", archive)
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
