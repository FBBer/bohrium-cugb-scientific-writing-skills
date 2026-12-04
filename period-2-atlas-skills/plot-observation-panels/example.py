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
    sheetfile(root,'field.csv',['site','period','error_mm'],[('坡顶','春',0),('坡顶','夏',2),('坡顶','秋',-1),
               ('坡腰','春',1),('坡腰','夏',''),('坡腰','秋',3),('坡脚','春',-2),('坡脚','夏',1),('坡脚','秋',0)])
    r=textfile(root,'legend.txt',['暖季坡面水位偏差。零表示与基准齐平，NA 表示缺测。'])[0]
    return {'title':'坡位与季节的观测偏差','measurements':{'kind':'heatmap','path':'field.csv','x':'period','y':'site',
           'value':'error_mm','value_label':'水位偏差 (mm)','x_label':'季节','y_label':'坡位','unit':'mm'},
           'caption':{'text':r['quote'],'ref':r}}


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
