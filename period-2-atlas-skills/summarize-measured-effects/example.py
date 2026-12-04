"""Construct the raw materials of a small teaching example and run the skill."""
import argparse,csv,json,subprocess,sys
from pathlib import Path


def jsonfile(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8')


def textfile(root,name,rows):
    (root/name).write_text('\n'.join(rows)+'\n',encoding='utf8')
    return [{'path':name,'line':i,'quote':text} for i,text in enumerate(rows,1)]


def sheetfile(root,name,columns,rows):
    with (root/name).open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f);w.writerow(columns);w.writerows(rows)


def example_plan(root):
    obs=[('遮阴',10),('遮阴',12),('遮阴',14),('遮阴',16),('无遮阴',14),('无遮阴',17),('无遮阴',19),('无遮阴',20),('无遮阴','')]
    sheetfile(root,'surface.csv',['cover','temp_C'],obs)
    method,bound=textfile(root,'conditions.txt',['同一时段记录遮阴与无遮阴两处地表温度。','教学用观测。组间差异只描述本次记录。'])
    return {'title':'两处地表的温度分布','study':{'text':method['quote'],'ref':method},'scope':{'text':bound['quote'],'ref':bound},
       'measurements':{'path':'surface.csv','kind':'distribution','x':'cover','y':'temp_C','y_label':'地表温度 (°C)','unit':'°C','groups':['遮阴','无遮阴']}}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('directory',type=Path)
    parser.add_argument('--prepare',action='store_true');args=parser.parse_args()
    target=args.directory.resolve()
    if target.exists() and any(target.iterdir()):raise ValueError('Use an empty teaching folder.')
    root=target/'input';work=target/'work'
    root.mkdir(parents=True,exist_ok=True);work.mkdir(parents=True,exist_ok=True)
    here=Path(__file__).resolve().parent
    plan=example_plan(root)
    jsonfile(root/'case.json',{'case_id':target.name,'output_contract':{'type':'object','required':['case_id','status','main_result','artifacts','sources','uncertainty','change_records'],
              'properties':{'case_id':{'type':'string'},'status':{'enum':['success','partial']},'artifacts':{'type':'array','minItems':4},'sources':{'type':'array','minItems':1}}}})
    textfile(root,'task.md',['使用本目录教学原件交付可编辑结果、原始来源与实际渲染。'])
    jsonfile(work/'design.json',plan)
    if not args.prepare:
        for action in ('read','create','check'):
            subprocess.run([sys.executable,str(here/'atlas.py'),action,'--input',str(root),'--work',str(work),'--output',str(target/'output')],check=True)


if __name__=='__main__':main()
