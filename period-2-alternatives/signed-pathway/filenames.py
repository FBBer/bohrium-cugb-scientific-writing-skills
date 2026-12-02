"""Map default artifacts to requested names and update structured path references together."""
from pathlib import Path
from casework import read,write
def relocate(folder,names,product,rendered):
    if not names:return product,rendered
    files={p.relative_to(folder).as_posix() for p in folder.rglob('*') if p.is_file()}
    if set(names)-files:raise ValueError('Unknown output to rename: '+str(set(names)-files))
    targets=[names.get(n,n) for n in files]
    if len(set(targets))!=len(targets):raise ValueError('Output names collide')
    for n in targets:
        path=Path(n)
        if path.is_absolute() or '..' in path.parts or n in ('','result.json'):raise ValueError('Choose a distinct relative output path.')
    def remap(v):
        if isinstance(v,str):return names.get(v,v)
        if isinstance(v,list):return [remap(x) for x in v]
        if isinstance(v,dict):return {k:remap(x) for k,x in v.items()}
        return v
    import tempfile,os
    with tempfile.TemporaryDirectory(dir=folder) as t:
        for j,src in enumerate(sorted(names)):os.replace(folder/src,Path(t)/str(j))
        for j,src in enumerate(sorted(names)):
            dst=folder/names[src];dst.parent.mkdir(parents=True,exist_ok=True);os.replace(Path(t)/str(j),dst)
    for key in ['render-check.json']:
        path=folder/names.get(key,key)
        if path.exists():write(path,remap(read(path)))
    return remap(product),remap(rendered)
