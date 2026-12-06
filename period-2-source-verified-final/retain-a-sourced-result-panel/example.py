from pathlib import Path
import shutil
import subprocess
import sys

base=Path(__file__).resolve().parent
dest=Path(sys.argv[1] if len(sys.argv)>1 else "scientific-example").resolve()
if base==dest or base in dest.parents:
    raise SystemExit("Give a new output folder outside the skill")
dest.mkdir(parents=True,exist_ok=True)
original=dest/"input"
shutil.copytree(base/"example"/"input",original,dirs_exist_ok=True)
make=base/"example"/"prepare.py"
if make.is_file():
    subprocess.run([sys.executable,str(make),str(original)],check=True)
opts=["--input",str(original),"--plan",str(base/"example"/"plan.json"),"--work",str(dest/"work"),"--out",str(dest/"output")]
for step in ("scan","build","check"):
    subprocess.run([sys.executable,str(base/"run.py"),step,*opts],check=True)
