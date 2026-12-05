"""Run the offline example in the directory supplied by the user."""

from pathlib import Path
import shutil, subprocess, sys


def main():
    here = Path(__file__).resolve().parent
    root = Path(sys.argv[1]).resolve()
    inputs = root / "input"
    shutil.copytree(here / "example/input", inputs, dirs_exist_ok=True)
    helper = here / "example/prepare.py"
    if helper.is_file():
        import runpy

        runpy.run_path(str(helper))["prepare"](inputs)
    for step in ("inspect", "build", "check"):
        subprocess.run(
            [
                sys.executable,
                str(here / "run.py"),
                step,
                "--input",
                str(inputs),
                "--work",
                str(root / "work"),
                "--out",
                str(root / "output"),
                "--plan",
                str(here / "example/plan.json"),
            ],
            check=True,
        )


if __name__ == "__main__":
    main()
