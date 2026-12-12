"""Resolve only numeric workflow runs, never paths or user-supplied expressions."""
import os,re
from pathlib import Path


def resolve(value):
    m=re.fullmatch(r'(?:blogger-auto-v84-(\d+)-([1-9]\d*)|(\d+))',value.strip())
    if not m:
        raise ValueError('HOLD invalid checkpoint ID')
    run=m[1] or m[3]
    return run,'blogger-auto-v84-'+run+'-'+(m[2] or '1')


if __name__=='__main__':
    if os.getenv('EDITOR_MODE')!='AUTO' or os.getenv('DELIVERY')!='preview' or os.getenv('ARTICLE_BRIEF'):
        raise SystemExit('HOLD automatic preview only')
    run,key=resolve(os.environ['CHECKPOINT'])
    with Path(os.environ['GITHUB_OUTPUT']).open('a') as f:
        print('run='+run,'key='+key,sep='\n',file=f)
