"""Construct the raw materials of a small teaching example and run the skill."""
import argparse,csv,json,subprocess,sys
from pathlib import Path


def jsonfile(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8')


def textfile(root,name,rows):
    (root/name).write_text('\n'.join(rows)+'\n',encoding='utf8')
    return [{'path':name,'line':i,'quote':text} for i,text in enumerate(rows,1)]


def example_plan(root):
    s=textfile(root,'field-notes.txt',[
        '记录仪每次保留观测时刻，照片保留独立的拍摄时刻。','记录仪的时钟由校时记录核验。',
        '照片时间依据画面时间牌核对。','两份独立记录仅在同一时段进行比对。'])
    return {'title':'潮滩观测的时间如何核对','columns':['观测原件','校时依据','可比较记录'],'lanes':['仪器','影像'],
        'items':[{'key':'logger','label':'潮位记录仪','col':1,'lane':1,'ref':s[0],
                  'members':[{'key':'stamp','label':'采样时刻','ref':s[0]}]},
                 {'key':'camera','label':'相机原片','col':1,'lane':2,'ref':s[0]},
                 {'key':'check','label':'仪器校时表','col':2,'lane':1,'ref':s[1]},
                 {'key':'board','label':'画面时间牌','col':2,'lane':2,'ref':s[2]},
                 {'key':'pair','label':'同时段记录','col':3,'lane':1,'ref':s[3]}],
        'connections':[{'source':'stamp','target':'check','kind':'sequence','ref':s[1]},
                       {'source':'camera','target':'board','kind':'sequence','ref':s[2]},
                       {'source':'check','target':'pair','kind':'evidence','ref':s[3]},
                       {'source':'board','target':'pair','kind':'evidence','ref':s[3]}],
        'caption':{'text':s[3]['quote'],'ref':s[3]}}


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
