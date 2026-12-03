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
    import fitz
    from io import BytesIO
    from PIL import Image,ImageDraw
    title='Reference marks in one teaching session'
    im=Image.new('RGB',(690,290),'white');p=ImageDraw.Draw(im);p.line([(65,30),(65,240),(655,240)],fill='black',width=2)
    for left,top,text in [(150,145,'A'),(320,95,'B'),(490,119,'C')]:
        p.rectangle((left,top,left+70,239),fill='#286574');p.text((left+28,251),text,fill='black')
    buf=BytesIO();im.save(buf,'PNG');doc=fitz.open();pg=doc.new_page(width=480,height=400)
    pg.insert_image(fitz.Rect(42,55,437,222),stream=buf.getvalue())
    pg.insert_text((45,238),'Figure 1. Offsets for three reference marks in one session.',fontsize=10)
    pg.insert_text((45,280),'Recorded offsets were 4, 6 and 5 mm (Fig. 1).',fontsize=10)
    doc.save(raw/'teaching.pdf');doc.close()
    opts=['--source','teaching.pdf','--figures','Figure 1','--seconds','40','--language','en']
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
