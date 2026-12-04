"""Construct the raw materials of a small teaching example and run the skill."""
import argparse,csv,json,subprocess,sys
from pathlib import Path


def jsonfile(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8')


def textfile(root,name,rows):
    (root/name).write_text('\n'.join(rows)+'\n',encoding='utf8')
    return [{'path':name,'line':i,'quote':text} for i,text in enumerate(rows,1)]


def example_plan(root):
    f=textfile(root,'teaching-record.txt',['示例中记录自然叶片在弱光与强光下的叶绿体位置。',
         '弱光视野记录到聚集分布，强光视野记录到回避分布。','叶肉细胞包含叶绿体，显微记录指向同一批观察叶片。'])
    return {'title':'两种光照下的叶绿体位置','columns':['观察条件','叶片区室','记录到的分布'],'lanes':['弱光','强光'],
         'items':[{'key':'low','label':'弱光视野','col':1,'lane':1,'ref':f[0]},
                  {'key':'high','label':'强光视野','col':1,'lane':2,'ref':f[0]},
                  {'key':'cell','label':'叶肉细胞','col':2,'lane':1,'ref':f[2],'members':[{'key':'organelle','label':'叶绿体','ref':f[2]}]},
                  {'key':'acc','label':'聚集分布','col':3,'lane':1,'ref':f[1]},
                  {'key':'avoid','label':'回避分布','col':3,'lane':2,'ref':f[1]}],
         'connections':[{'source':'low','target':'acc','kind':'association','ref':f[1]},
                        {'source':'high','target':'avoid','kind':'association','ref':f[1]},
                        {'source':'organelle','target':'acc','kind':'evidence','ref':f[2]},
                        {'source':'organelle','target':'avoid','kind':'evidence','ref':f[2]}],
         'caption':{'text':'教学观察。连线标明同批视野中的分布记录。','ref':f[2]}}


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
