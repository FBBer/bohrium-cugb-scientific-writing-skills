"""Create an original teaching case in a new directory and run the public skill entry points."""
from pathlib import Path
import argparse,csv,json,sys,subprocess

def table(file,cols,rows):
    with file.open('w',encoding='utf-8',newline='') as fp:
        w=csv.writer(fp,delimiter='\t' if file.suffix=='.tsv' else ',');w.writerow(cols);w.writerows(rows)

def create(folder):
    raw=folder/'input';raw.mkdir(parents=True,exist_ok=False)
    work=folder/'work';out=folder/'output'
    data={'case_id':'teaching-raw-example','output_contract':{'type':'object','required':['case_id','status','sources','artifacts','uncertainty']}}
    (raw/'case.json').write_text(json.dumps(data,ensure_ascii=False))
    from pptx import Presentation
    from pptx.util import Inches
    title='Transfer a native table to a wider master'
    src=Presentation();sl=src.slides.add_slide(src.slide_layouts[5]);sl.shapes.title.text='Readings'
    t=sl.shapes.add_table(2,2,Inches(1),Inches(2),Inches(5),Inches(2)).table
    for r,line in enumerate([['Mark','Offset (mm)'],['A','4']]):
        for c,value in enumerate(line):t.cell(r,c).text=value
    sl.notes_slide.notes_text_frame.text='One teaching record.';src.save(raw/'original.pptx')
    dest=Presentation();dest.slide_width=Inches(13.33);dest.slide_height=Inches(7.5);dest.save(raw/'target.pptx')
    opts=['--deck','original.pptx','--template','target.pptx','--language','en']
    (raw/'task.md').write_text('# '+title+'\n',encoding='utf-8')
    app=Path(__file__).resolve().with_name('run.py')
    for stage in ('inspect','draft','build','finish'):
        flags=['--input',str(raw),'--work',str(work)]
        flags+=opts if stage=='draft' else ['--output',str(out)]
        subprocess.run([sys.executable,str(app),stage,*flags],check=True)
    print(out/'result.json')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('new_folder',type=Path)
    create(p.parse_args().new_folder.resolve())
