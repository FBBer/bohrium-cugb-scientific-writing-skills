"""Serialize writes to an output directory and invalidate an earlier success before a rebuild or recheck."""
from contextlib import contextmanager
from pathlib import Path
import os
from casework import read,write

@contextmanager
def operating(work,out,stage):
    import fcntl
    out.mkdir(parents=True,exist_ok=True);work.mkdir(parents=True,exist_ok=True)
    # Lock the directory inode itself. The output directory gains no bookkeeping file.
    lock=os.open(out,os.O_RDONLY)
    try:
        fcntl.flock(lock,fcntl.LOCK_EX)
        marker=work/'build-state.json'
        prior=read(marker) if marker.is_file() else {}
        if (out/'result.json').is_file():os.replace(out/'result.json',work/'previous-result.json')
        if stage=='finish' and prior.get('stage')=='build' and prior.get('state') in ('started','failed'):
            raise ValueError('The last build did not complete. Rebuild from the corrected input before finishing.')
        write(marker,{'stage':stage,'state':'started'})
        try:yield
        except BaseException as ex:
            write(marker,{'stage':stage,'state':'failed','reason':str(ex)[:700]})
            raise
        else:write(marker,{'stage':stage,'state':'complete'})
    finally:os.close(lock)
