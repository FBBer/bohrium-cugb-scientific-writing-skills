"""Run the labeled teaching case in a new working directory."""

from pathlib import Path
import shutil, subprocess, sys

root = Path(__file__).resolve().parent
work = Path(sys.argv[1]).resolve()
if work.exists() and any(work.iterdir()):
    raise SystemExit("Use a fresh directory for a teaching run")
work.mkdir(parents=True, exist_ok=True)
shutil.copytree(root / "example/input", work / "input")
shutil.copyfile(root / "example/plan.json", work / "plan.json")
sys.path.insert(0, str(root / "example"))
from native_sources import prepare

prepare(work / "input")
for mode in ("inspect", "build", "check"):
    subprocess.run(
        [
            sys.executable,
            str(root / "make.py"),
            mode,
            "--input",
            str(work / "input"),
            "--out",
            str(work / "output"),
            "--plan",
            str(work / "plan.json"),
            "--inventory",
            str(work / "inventory.json"),
        ],
        check=True,
    )
