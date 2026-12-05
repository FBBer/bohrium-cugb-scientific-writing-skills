"""Build and check the distributed original example in a new local project."""

from pathlib import Path
from shutil import copytree
import runpy
import subprocess
import sys


def main():
    root = Path(sys.argv[1]).resolve()
    here = Path(__file__).resolve().parent
    sample = here / "example"
    dest = root / "input"
    copytree(sample / "input", dest, dirs_exist_ok=True)
    helper = sample / "prepare.py"
    if helper.exists():
        runpy.run_path(str(helper))["prepare"](dest)
    for step in ("inspect", "build", "check"):
        subprocess.run(
            [
                sys.executable,
                str(here / "run.py"),
                step,
                "--input",
                str(dest),
                "--work",
                str(root / "work"),
                "--out",
                str(root / "output"),
                "--plan",
                str(sample / "plan.json"),
            ],
            check=True,
        )


if __name__ == "__main__":
    main()
