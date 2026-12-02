"""Index the actual case folders for the topic described in topic.json."""
import argparse
import json
from pathlib import Path
from evidence import inspect

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('stage',choices=['inspect'])
    p.add_argument('--input',type=Path,default=Path('/input'))
    p.add_argument('--work',type=Path,default=Path('/app/work'))
    a=p.parse_args()
    print(json.dumps(inspect(a.input.resolve(),a.work.resolve()),ensure_ascii=False))
if __name__=='__main__':
    main()
