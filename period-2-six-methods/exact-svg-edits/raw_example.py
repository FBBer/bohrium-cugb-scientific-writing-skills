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
    title='Update one instrument label'
    (raw/'source.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" width="160mm" height="70mm" viewBox="0 0 660 280"><rect width="660" height="280" fill="white"/><rect id="sensor" x="30" y="35" width="250" height="80" fill="#b9dceb"/><text id="reading-label" x="47" y="75" font-size="21">Probe <tspan font-weight="bold">A1</tspan></text><text id="readout" x="340" y="180" font-size="20">Archive sheet</text></svg>',encoding='utf8')
    table(raw/'changes.tsv',['id','property','old','new'],[['reading-label','text','Probe A1','Probe A2']])
    opts=['--source','changes.tsv','--original-svg','source.svg','--language','en']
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
