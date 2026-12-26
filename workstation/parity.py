"""Compare the reader's explanations with independent grading on valid submissions."""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from qrb2.grade import score

def answers(ref):
    yield ref
    yield dict(decision='READY', findings=[])
    yield dict(decision='REVIEW', findings=[dict(code='NA', evidence_id='none')])
    if ref['findings']:
        yield dict(ref,findings=[dict(f,evidence_id='different') for f in ref['findings']])
        yield dict(ref,decision='HOLD' if ref['decision']=='REVIEW' else 'REVIEW')


script = """
global.window={};
require('./workstation/practice.js');
require('./workstation/review.js');
const {cases, problems} = window.QRBReview.load(window.PRACTICE);
if (problems.length || cases.length!==8) throw Error('Broken practice package');
const output = JSON.parse(require('fs').readFileSync(0,'utf8')).map(([i,answer])=>{
  const r=window.QRBReview.score(cases[i].reference,answer);
  return [+r.decisionMatch,+r.exactMatch,r.matched.length,
          r.unsupported.length+r.different.length,r.missed.length+r.different.length];
});
console.log(JSON.stringify(output));
"""
if __name__=='__main__':
    inputs,expected=[],[]
    for i,item in enumerate(json.loads((ROOT/'practice/v2.json').read_bytes())):
        key=item['reference']
        for answer in answers(key):
            s=score(key,answer)
            assert s['valid']
            inputs.append([i,answer])
            expected.append([s[k] for k in ('decision','exact','supported','unsupported','missed')])
    received=subprocess.check_output(['node','-e',script],cwd=ROOT,input=json.dumps(inputs).encode())
    if json.loads(received)!=expected:
        raise ValueError('Browser and Python grading differ')
    print('Verified',len(inputs),'submissions across eight packages')
