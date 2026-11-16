#!/usr/bin/env python3
"""Build, run, test, install, and uninstall GnuChanSoundRecord."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROGRAM = "GnuChanSoundRecord"
DESKTOP_FILE = "gnuchansoundrecord.desktop"


def ensure_root(action: str) -> None:
    if os.environ.get("DESTDIR") or os.geteuid() == 0:
        return
    sudo = shutil.which("sudo")
    if sudo is None:
        raise SystemExit(
            f"error: {action} writes to /usr/local; install sudo or run as root"
        )
    print(f"==> {action.capitalize()} needs administrator privileges; requesting sudo")
    os.execvpe(
        sudo,
        [sudo, sys.executable, str(Path(__file__).resolve()), action],
        os.environ.copy(),
    )


def run_make(target: str) -> None:
    result = subprocess.run(["make", "-C", str(ROOT), target], check=False)
    if result.returncode:
        raise SystemExit(result.returncode)


def install() -> None:
    ensure_root("install")
    prefix = Path(os.environ.get("PREFIX", "/usr/local"))
    destdir = Path(os.environ["DESTDIR"]) if os.environ.get("DESTDIR") else None

    binary = ROOT / "build" / PROGRAM
    desktop = ROOT / DESKTOP_FILE
    if not binary.is_file():
        raise SystemExit(f"error: built executable not found: {binary}")
    if not desktop.is_file():
        raise SystemExit(f"error: desktop entry not found: {desktop}")

    bin_dir = prefix / "bin"
    app_dir = prefix / "share" / "applications"
    if destdir is not None:
        bin_dir = destdir / bin_dir.relative_to("/")
        app_dir = destdir / app_dir.relative_to("/")
    bin_dir.mkdir(parents=True, exist_ok=True)
    app_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(binary, bin_dir / PROGRAM)
    (bin_dir / PROGRAM).chmod(0o755)
    shutil.copy2(desktop, app_dir / DESKTOP_FILE)
    (app_dir / DESKTOP_FILE).chmod(0o644)
    print(f"Installed {PROGRAM} to {bin_dir / PROGRAM}")


def uninstall() -> None:
    ensure_root("uninstall")
    prefix = Path(os.environ.get("PREFIX", "/usr/local"))
    destdir = Path(os.environ["DESTDIR"]) if os.environ.get("DESTDIR") else None
    bin_dir = prefix / "bin"
    app_dir = prefix / "share" / "applications"
    if destdir is not None:
        bin_dir = destdir / bin_dir.relative_to("/")
        app_dir = destdir / app_dir.relative_to("/")
    for path in (
        bin_dir / PROGRAM,
        bin_dir / "gnuchan-sound-record",
        app_dir / DESKTOP_FILE,
    ):
        path.unlink(missing_ok=True)
    print(f"Removed {PROGRAM} and its desktop entry")


def main(arguments: list[str]) -> int:
    action = arguments[0] if arguments else "install"
    if len(arguments) > 1 or action not in {
        "build", "run", "check", "install", "uninstall"
    }:
        print(
            f"Usage: {Path(__file__).name} [build|run|check|install|uninstall]",
            file=sys.stderr,
        )
        return 2
    if action == "build":
        run_make("build")
    elif action == "run":
        run_make("build")
        executable = ROOT / "build" / PROGRAM
        os.execv(executable, [str(executable)])
    elif action == "check":
        run_make("check")
    elif action == "install":
        run_make("build")
        install()
    else:
        uninstall()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
