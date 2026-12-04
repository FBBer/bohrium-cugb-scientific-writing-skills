"""Build and run a teaching example into a fresh directory."""

from pathlib import Path
import subprocess, sys
from teaching import teaching

if __name__ == "__main__":
    dest = Path(sys.argv[1]).resolve()
    if dest.exists() and any(dest.iterdir()):
        raise SystemExit("Choose an empty teaching directory.")
    dest.mkdir(parents=True, exist_ok=True)
    teaching(7, dest)
    here = Path(__file__).with_name("workflow.py")
    args = [
        "--input",
        str(dest / "input"),
        "--plan",
        str(dest / "plan.json"),
        "--out",
        str(dest / "output"),
    ]
    for action in ("inspect", "build", "check"):
        subprocess.run(
            [
                sys.executable,
                str(here),
                action,
                *args,
                *(["--inventory", str(dest / "inventory.json")] if action == "inspect" else []),
            ],
            check=True,
        )
