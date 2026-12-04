"""Construct the raw materials of a small teaching example and run the skill."""
import argparse,csv,json,subprocess,sys
from pathlib import Path


def jsonfile(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8')


def textfile(root,name,rows):
    (root/name).write_text('\n'.join(rows)+'\n',encoding='utf8')
    return [{'path':name,'line':i,'quote':text} for i,text in enumerate(rows,1)]


def example_plan(root):
    f=textfile(root,'optical-bench.txt',['白光源经透镜照向固定样片，光电探头读取透射信号。',
           '探头电信号进入记录器；控制器提供独立的时间触发。','先核对空白位置，再放入样片，最后保存两路时间记录。'])
    rows=[('lamp','白光源',1,1,'emitter',0),('lens','透镜',2,1,'lens',0),('sample','固定样片',3,1,'',0),
          ('trigger','时序控制器',1,2,'controller',1),('det','光电探头',3,2,'detector',0),('log','记录器',2,2,'controller',1)]
    return {'title':'透射测量的光路与采集顺序','columns':['照明与触发','整形与记录','样片与探测'],'lanes':['光路','采集'],
        'items':[{'key':k,'label':s,'col':c,'lane':r,'symbol':g,'ref':f[h]} for k,s,c,r,g,h in rows],
        'connections':[{'source':a,'target':b,'kind':k,'ref':f[j]} for a,b,k,j in [
                    ('lamp','lens','transport',0),('lens','sample','transport',0),('sample','det','sample',0),('det','log','signal',1),('trigger','log','signal',1)]],
        'steps':[{'order':i,'label':s,'ref':f[2]} for i,s in [(1,'核对空白位置'),(2,'放入样片'),(3,'保存两路时间记录')]],
        'size_mm':[178,116]}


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
