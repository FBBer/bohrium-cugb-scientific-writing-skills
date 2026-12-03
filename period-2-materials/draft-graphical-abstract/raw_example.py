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
    title='Paired offsets from a calibration exercise'
    table(raw/'readings.tsv',['point','session','reading'],[['A','before',3],['A','after',2],['B','before',1],['B','after',4],['C','before',0],['C','after',0],['D','before',5],['D','after','']])
    opts=['--source','readings.tsv','--graph','paired','--pair','point','--condition','session','--levels','before','after','--y','reading','--unit','mm','--language','en']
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
