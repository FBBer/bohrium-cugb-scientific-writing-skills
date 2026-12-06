from pathlib import Path
import shutil
import subprocess
import sys

here=Path(__file__).resolve().parent
target=Path(sys.argv[1] if len(sys.argv)>1 else "source-review-example").resolve()
if target==here or here in target.parents:
    raise SystemExit("Choose an output directory outside the skill source")
target.mkdir(parents=True,exist_ok=True)
original=target/"input"
shutil.copytree(here/"example"/"input",original,dirs_exist_ok=True)
prepare=here/"example"/"prepare.py"
if prepare.exists():
    subprocess.run([sys.executable,str(prepare),str(original)],check=True)
options=["--input",str(original),"--plan",str(here/"example"/"plan.json"),"--work",str(target/"work"),"--out",str(target/"output")]
for step in ("inventory","build","check"):
    subprocess.run([sys.executable,str(here/"run.py"),step,*options],check=True)
