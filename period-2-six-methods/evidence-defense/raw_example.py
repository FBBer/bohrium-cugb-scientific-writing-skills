"""Create a teaching sample and rerun the same Skill entry points."""
from pathlib import Path
import argparse,csv,json,sys,subprocess

def table(file,headers,rows):
    with file.open('w',encoding='utf8',newline='') as stream:
        writer=csv.writer(stream,delimiter='\t' if file.suffix=='.tsv' else ',')
        writer.writerow(headers);writer.writerows(rows)

def build(folder):
    raw=folder/'input';raw.mkdir(parents=True,exist_ok=False)
    work=folder/'work';out=folder/'output'
    case={'case_id':'teaching-example','output_contract':{'type':'object','required':['case_id','status','source'+'s','artifacts','uncertainty']}}
    (raw/'case.json').write_text(json.dumps(case,ensure_ascii=False),encoding='utf8')
    title='Prepared evidence for one question'
    (raw/'record.txt').write_text('The observations were made on one date.\n',encoding='utf8')
    table(raw/'agenda.tsv',['title','claim','notes'],[['Scope of the data','The observations were made on one date.','Describe the observation period.']])
    table(raw/'questions.tsv',['slide','question','answer','source','loc','quote'],[[1,'How many dates are covered?','One date is documented.','record.txt','L1-1','The observations were made on one date.']])
    opts=['--source','agenda.tsv','--questions','questions.tsv','--slide-count','1','--seconds','45','--language','en']
    (raw/'task.md').write_text('# '+title+'\n',encoding='utf8')
    app=Path(__file__).resolve().with_name('run.py')
    for stage in ('inspect','draft','build','finish'):
        flags=['--input',str(raw),'--work',str(work)]
        flags+=opts if stage=='draft' else ['--output',str(out)]
        subprocess.run([sys.executable,str(app),stage,*flags],check=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    build(parser.parse_args().folder.resolve())
