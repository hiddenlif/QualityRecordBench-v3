"""Post hoc diagnostic only. Never changes the prespecified parser or scores."""
import argparse

if not __debug__:
    raise RuntimeError('Validation requires assertions. Remove -O or PYTHONOPTIMIZE.')
from collections import Counter
import json
from pathlib import Path
import re

from model_check import decode, EVIDENCE, ROOT, score, truncated, regrade


def unwrap(text):
    pattern = r'\s*\x60{3}(?:json)?[ \t]*\r?\n(.*?)\r?\n\x60{3}\s*'
    match = re.fullmatch(pattern, text, re.DOTALL)
    return match[1] if match else text


def analyze(folder):
    from private.v2.audit import audit, load
    audit()
    keys = {c['case_id']: k for c,k in load('heldout')}
    data = json.loads(EVIDENCE.read_bytes())
    result = {}
    for name,item in data.items():
        records = [json.loads(row) for row in (folder / f'quality-{name}.jsonl').read_bytes().splitlines()][1:]
        flags = []
        for row in records:
            if row['seed'] != 0:
                continue
            cut = truncated(name,row['tokens'])
            txt = row['text']
            transformed = unwrap(txt)
            primary = score(keys[row['id']], None if cut else decode(txt))
            secondary = score(keys[row['id']], None if cut else decode(transformed))
            flags.append(dict(wrapped=int(txt != transformed),
                              **{k:secondary[k] for k in ('valid','decision','exact')},
                              **{'gain_'+k:secondary[k]-primary[k] for k in ('valid','decision','exact')}))
        assert len(flags)==32
        result[name] = {k:sum(r[k] for r in flags) for k in flags[0]}
    return result


def check():
    primary = json.loads(EVIDENCE.read_bytes())
    flags = json.loads((ROOT/'fence_flags.json').read_bytes())
    assert set(primary) == set(flags)
    for model,r in flags.items():
        base = [b for b in primary[model]['records'] if b['seed']==0 and b['group']=='family']
        assert 0<=r['exact']<=r['decision']<=r['valid']<=32
        for k in ('valid','decision','exact'):
            assert 0<=r['gain_'+k]==r[k]-sum(b[k] for b in base)<=r['wrapped']<=32
        print(model,*(r[k] for k in ('wrapped','valid','decision','exact')))


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--private-run',type=Path)
    opts=ap.parse_args()
    if opts.private_run:
        regrade(opts.private_run)
        (ROOT/'fence_flags.json').write_bytes((json.dumps(analyze(opts.private_run),separators=(',',':'))+'\n').encode())
    check()
