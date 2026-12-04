"""Replay the shipped teaching material into a new folder. Formal cases use run.py directly."""
import argparse,json,shutil,subprocess,sys
from pathlib import Path

def original_template(spec,dest):
    from pptx import Presentation
    from pptx.util import Inches
    from pptx.dml.color import RGBColor
    from pptx.enum.dml import MSO_THEME_COLOR
    from pptx.oxml.xmlchemy import OxmlElement
    ppt=Presentation();ppt.slide_width=Inches(spec['inches'][0]);ppt.slide_height=Inches(spec['inches'][1])
    layout=ppt.slide_layouts[5];layout._element.cSld.set('name',spec['layout'])
    ph=layout.placeholders.get(idx=0)
    ph.left=int(ppt.slide_width*.065);ph.top=int(ppt.slide_height*.05)
    ph.width=int(ppt.slide_width*.87);ph.height=int(ppt.slide_height*.13)
    from pptx.util import Pt
    for p in ph.text_frame.paragraphs:p.font.size=Pt(32);p.font.bold=True;p.font.color.rgb=RGBColor.from_string('183C46')
    fill=ppt.slide_master.background.fill;fill.solid();fill.fore_color.rgb=RGBColor.from_string(spec['background'])
    ppt.save(dest)

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('destination',type=Path);args=a.parse_args()
    here=Path(__file__).resolve().parent;root=args.destination.resolve()
    if root.exists() and any(root.iterdir()):raise SystemExit('Choose an empty demonstration directory.')
    root.mkdir(parents=True,exist_ok=True);shutil.copytree(here/'example/input',root/'input');src=here/'example/plan.json';shutil.copyfile(src,root/'plan.json')
    spec=here/'example/template.json'
    if spec.exists():
        vals=json.loads(spec.read_text());original_template(vals,root/'input'/vals['file'])
    for step in ('inspect','make','check'):
        subprocess.run([sys.executable,str(here/'run.py'),step,'--input',str(root/'input'),'--out',str(root/'output'),'--plan',str(root/'plan.json')],check=True)
if __name__=='__main__':main()
