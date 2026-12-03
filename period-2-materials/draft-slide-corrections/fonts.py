"""Find a real available family, including its file for renderer-local font discovery."""
from functools import lru_cache
from pathlib import Path
import shutil,subprocess
@lru_cache(maxsize=16)
def choose(preferred=None):
    names=[n for n in [preferred,'Noto Sans CJK SC','Source Han Sans SC','Arial Unicode MS','PingFang SC','WenQuanYi Zen Hei','DejaVu Sans'] if n]
    if shutil.which('fc-match'):
        for name in names:
            result=subprocess.run(['fc-match','-f','%{family}|%{file}',name],capture_output=True,text=True,timeout=8)
            fam,sep,path=result.stdout.partition('|')
            if sep and name.casefold() in [s.strip().casefold() for s in fam.split(',')] and Path(path).is_file():return name,path
    return names[0],None
