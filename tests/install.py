#!/usr/bin/env python3

import os
import importlib.util
import subprocess
import tempfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
PROGRAM = "GnuChanSoundRecord"
DESKTOP_FILE = "gnuchansoundrecord.desktop"


def check_default_action() -> None:
    source = ROOT / "src" / "makefile.py"
    spec = importlib.util.spec_from_file_location("soundrecord_makefile", source)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    with patch.object(module, "run_make") as run_make, \
            patch.object(module, "install") as install:
        assert module.main([]) == 0
    run_make.assert_called_once_with("build")
    install.assert_called_once_with()


def run_installer(action: str, prefix: str, destdir: str) -> None:
    environment = {
        **os.environ,
        "PREFIX": prefix,
        "DESTDIR": destdir,
    }
    subprocess.run(
        ["python3", str(ROOT / "src" / "makefile.py"), action],
        cwd=ROOT,
        env=environment,
        check=True,
    )


def main() -> None:
    check_default_action()
    with tempfile.TemporaryDirectory(prefix="sound-record-install-") as stage:
        run_installer("install", "/usr", stage)
        installed_binary = Path(stage) / "usr" / "bin" / PROGRAM
        desktop_entry = (
            Path(stage) / "usr" / "share" / "applications" / DESKTOP_FILE
        )
        assert installed_binary.is_file() and os.access(installed_binary, os.X_OK)
        assert not (Path(stage) / "usr" / "bin" / "gnuchan-sound-record").exists()
        assert desktop_entry.is_file()
        assert "Name=GnuChan Sound Record" in desktop_entry.read_text()

        run_installer("uninstall", "/usr", stage)
        assert not installed_binary.exists()
        assert not (Path(stage) / "usr" / "bin" / "gnuchan-sound-record").exists()
        assert not desktop_entry.exists()
    print("install layout check: ok")


if __name__ == "__main__":
    main()
