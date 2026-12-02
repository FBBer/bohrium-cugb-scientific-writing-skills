"""Materialize only the documented interface example in a new directory."""
import argparse,json
from pathlib import Path
from casework import write
def create(base):
    e=json.loads(Path(__file__).with_name('example.json').read_text())
    src=base/'input';src.mkdir(parents=True,exist_ok=False)
    write(src/'case.json',e['case']);(src/'task.md').write_text(e['task'])
    for name,text in e['files'].items():(src/name).write_text(text,encoding='utf-8')
    p=e['plan']
    if 'template' in p:
        from teaching import sample_template
        sample_template(src/p['template'])
    if 'starting_deck' in p:
        from demo_sources import chart_deck
        chart_deck(src,p['starting_deck'],bool(p.get('chart_edits')))
    if any(s.get('picture',{}).get('file')=='brief.pdf' for s in p.get('slides',[])):
        from demo_sources import brief
        brief(src)
    write(base/'work'/'plan.json',p)
    return src
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('new_directory',type=Path);args=ap.parse_args()
    print(create(args.new_directory))
