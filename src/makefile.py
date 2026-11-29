#!/usr/bin/env python3
"""Build, run, test, install, and uninstall GnuChanSoundRecord."""

from __future__ import annotations

import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROGRAM = "GnuChanSoundRecord"
DESKTOP_FILE = "gnuchansoundrecord.desktop"
SOURCES = [ROOT / "src" / "main.c", ROOT / "src" / "gnuchan_lang.c"]
PACKAGES = ["gtk+-3.0", "gio-unix-2.0"]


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


def run(cmd: list[str], **kwargs) -> subprocess.CompletedProcess:
    printable = " ".join(shlex.quote(str(c)) for c in cmd)
    print("+", printable, flush=True)
    result = subprocess.run(cmd, check=False, **kwargs)
    if result.returncode != 0:
        raise SystemExit(result.returncode)
    return result


def pkg_flags() -> list[str]:
    pkg = os.environ.get("PKG_CONFIG", "pkg-config")
    probe = subprocess.run([pkg, "--exists", *PACKAGES], check=False)
    if probe.returncode != 0:
        raise SystemExit("error: install build-essential, pkg-config, libgtk-3-dev, and libglib2.0-dev")
    out = subprocess.check_output([pkg, "--cflags", "--libs", *PACKAGES], text=True)
    return shlex.split(out.strip())


def build() -> Path:
    cc = os.environ.get("CC", "cc")
    cflags = shlex.split(os.environ.get("CFLAGS", "-O2 -g"))
    flags = pkg_flags()
    version = (ROOT / "version.txt").read_text(encoding="utf-8").strip()
    output = ROOT / "build" / PROGRAM
    output.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        cc, "-std=c11", "-Wall", "-Wextra", "-Wpedantic", *cflags,
        f'-DGNUCHAN_SOUND_RECORD_VERSION="{version}"',
        *[str(s) for s in SOURCES],
        "-o", str(output),
        *flags, "-lm",
    ]
    run(cmd, cwd=ROOT)
    output.chmod(0o755)
    return output


# Backward-compatible name used by tests/install.py
def run_make(target: str) -> None:
    if target == "build":
        build()
    elif target == "check":
        check()
    else:
        raise SystemExit(f"unsupported target: {target}")


def check() -> None:
    binary = build()
    run([str(binary), "--version"], cwd=ROOT)
    run([str(binary), "--self-test"], cwd=ROOT)
    run([str(binary), "--check-dependencies"], cwd=ROOT)
    test_script = ROOT / "tests" / "install.py"
    if test_script.exists():
        run([sys.executable, str(test_script)], cwd=ROOT)


def install() -> None:
    ensure_root("install")
    binary = ROOT / "build" / PROGRAM
    if not binary.is_file():
        build()
        binary = ROOT / "build" / PROGRAM
    desktop = ROOT / DESKTOP_FILE
    if not binary.is_file():
        raise SystemExit(f"error: built executable not found: {binary}")
    if not desktop.is_file():
        raise SystemExit(f"error: desktop entry not found: {desktop}")

    prefix = Path(os.environ.get("PREFIX", "/usr/local"))
    destdir = Path(os.environ["DESTDIR"]) if os.environ.get("DESTDIR") else None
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
        binary = build()
        os.execv(str(binary), [str(binary)])
    elif action == "check":
        check()
    elif action == "install":
        run_make("build")
        install()
    else:
        uninstall()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
