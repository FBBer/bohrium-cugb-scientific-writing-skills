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
    title='Three reference marks in one session'
    deck=Presentation();deck.save(raw/'reference-template.pptx')
    (raw/'readings.md').write_text('One reference scale was used.\n\nThe three offsets were 4, 6 and 5 mm.\n',encoding='utf8')
    table(raw/'agenda.tsv',['title','claim','notes','seconds','layout'],[['One scale under observation','Three marks were read using the same scale.','Describe the conditions.',28,'Title Only'],['Recorded offsets','The offsets were 4, 6 and 5 mm.','Discuss only this session.',47,'Title Only']])
    table(raw/'references.tsv',['slide','file','loc','quote','kind'],[[1,'readings.md','L1-1','One reference scale was used.','text'],[2,'readings.md','L3-3','The three offsets were 4, 6 and 5 mm.','text']])
    opts=['--source','agenda.tsv','--template','reference-template.pptx','--references','references.tsv','--slide-count','2','--seconds','75','--language','en']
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
