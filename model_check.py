"""Replay model metrics from group counts or regrade private JSONL."""
from collections import Counter, defaultdict
from pathlib import Path
from random import Random
import argparse

if not __debug__:
    raise RuntimeError('Validation requires assertions. Remove -O or PYTHONOPTIMIZE.')
import json
import hashlib


from qrb2.grade import score
from qrb2.protocol import prompt
from run_models import PINS

ROOT = Path(__file__).resolve().parent
EVIDENCE = ROOT / 'model_evidence.json'
SEEDS = [0, 29, 71]


def unique(entries):
    if len(entries) != len(dict(entries)):
        raise ValueError('duplicate key')
    return dict(entries)


def reject(_):
    raise ValueError('nonstandard constant')


def decode(text):
    try:
        return json.loads(text, object_pairs_hook=unique, parse_constant=reject)
    except (ValueError, TypeError, RecursionError):
        return None


EOS = dict(smol17={2}, mistral7={2}, phi35={32007,32001,32000},
           **{m: {151645,151643} for m in ('qwen15','qwen3','qwen7')})
KEYS = ('valid','decision','exact','supported','unsupported','missed','codes','at_limit')
GROUPS = {'family': 'approvals inventory invoices orders receipts revisions support training'.split(),
          'level': 'short filtered mixed dense'.split()}


def truncated(name, tokens):
    # Each batch pads completed rows to the longest generated sequence.
    assert 0 < len(tokens) <= 128
    if EOS[name].isdisjoint(tokens):
        assert len(tokens) == 128, 'early termination without a stop token'
        return True
    return False


def aggregate(rows, ordered):
    expected = [(seed, case) for seed in SEEDS for case in ordered]
    assert [(r['seed'], r['id']) for r in rows] == expected
    assert len(set(ordered)) == len(ordered) == 32
    by_id = {(r['id'], r['seed']):r for r in rows}
    identity = {}
    switches = dict.fromkeys(GROUPS['family'], 0)
    for case in ordered:
        trio = [by_id[case,s] for s in SEEDS]
        assert len({(r['family'],r['level'],r['supported'] + r['missed']) for r in trio}) == 1
        first = trio[0]
        identity[case] = (first['family'],first['level'],first['supported'] + first['missed'])
        switches[first['family']] += len({r['exact'] for r in trio}) > 1
    assert len({t[:2] for t in identity.values()}) == 32
    records = []
    for seed in SEEDS:
        for group, values in GROUPS.items():
            for value in values:
                sample = [r for r in rows if r['seed']==seed and r[group]==value]
                records.append(dict(seed=seed, group=group, value=value, n=len(sample),
                                    **{k:sum(r[k] for r in sample) for k in KEYS}))
    return identity, records, switches


def regrade(folder):
    from private.v2.audit import audit, load, level
    audit()
    selected = json.loads((folder / 'quality.json').read_bytes())
    lookup = {c['case_id']: (c, ref) for c, ref in load('heldout')}
    assert len(selected) == 32
    ordered = [row['id'] for row in selected]
    assert (ROOT / 'MODEL_PROTOCOL.md').read_text().rstrip().endswith(' '.join(ordered))
    cells = set()
    for row in selected:
        case, _ = lookup[row['id']]
        assert prompt(case) == row['text']
        cells.add((case['family'], level(case)))
    assert len(cells) == 32
    results = {}
    identity = None
    for name, pin in PINS.items():
        path = folder / ('quality-' + name + '.jsonl')
        lines = [json.loads(line) for line in path.read_bytes().splitlines()]
        meta = lines.pop(0)['meta']
        assert (meta['model'], meta['revision']) == pin
        assert meta['source'] == hashlib.sha256((folder / 'quality.json').read_bytes()).hexdigest()
        assert meta['script'] == hashlib.sha256((ROOT / 'run_models.py').read_bytes()).hexdigest()
        assert [(x['seed'], x['id']) for x in lines] == [(s, i) for s in SEEDS for i in ordered]
        checks = []
        for item in lines:
            case, key = lookup[item['id']]
            assert item['prompt_sha'] == hashlib.sha256(prompt(case).encode()).hexdigest()
            cut = truncated(name,item['tokens'])
            answer = None if cut else decode(item['text'])
            record = score(key, answer)
            checks.append(dict(id=item['id'], family=case['family'], level=level(case),
                               seed=item['seed'], at_limit=int(cut), **record))
        mapping, records, switches = aggregate(checks,ordered)
        if identity is None:
            identity = mapping
        assert identity == mapping
        results[name] = dict(meta=meta, records=records, switches=switches)
    EVIDENCE.write_text(json.dumps(results, separators=(',', ':')) + '\n', encoding='utf8')


def summary(rows):
    n = sum(r['n'] for r in rows)
    totals = {k:sum(r[k] for r in rows) for k in KEYS}
    reported = {k:totals[k]/n for k in ('valid','decision','exact')}
    hits = totals['supported']
    predicted = hits + totals['unsupported']
    required = hits + totals['missed']
    reported.update(n=n, unsupported=totals['unsupported'], missed=totals['missed'],
                    precision=hits/predicted if predicted else None,
                    recall=hits/required if required else None,
                    code_recall=totals['codes']/required if required else None)
    return reported


def analyze():
    data = json.loads(EVIDENCE.read_bytes(),object_pairs_hook=unique)
    assert set(data) == set(PINS)
    report = {}
    required = {}
    script = hashlib.sha256((ROOT/'run_models.py').read_bytes().replace(b'\r\n',b'\n')).hexdigest()
    for name, model in data.items():
        meta = model['meta']
        assert (meta['model'],meta['revision']) == PINS[name]
        assert meta['source'] == 'a5da2c887975e7411f99164eb1faa714e796edd6e66b35740ed157c3a0a61f91'
        assert meta['script'] == script and meta['batch'] == 8
        assert meta['precision'] == ('nf4' if name in ('mistral7','qwen7') else 'bf16')
        rows = model['records']
        assert len(rows) == 36
        table = {(r['seed'],r['group'],r['value']):r for r in rows}
        out = {}
        for s,label in zip(SEEDS,('greedy','draw29','draw71')):
            sums = []
            for group, values in GROUPS.items():
                subset = [table[s,group,v] for v in values]
                for r in subset:
                    assert set(r)==set(KEYS)|{'n','seed','group','value'}
                    assert all(type(r[k]) is int and r[k]>=0 for k in KEYS)
                    assert r['n']==32//len(values)
                    assert r['exact']<=r['decision']<=r['valid']<=r['n']-r['at_limit']
                    target = r['supported']+r['missed']
                    assert r['supported']<=r['codes']<=target
                    assert required.setdefault((group,r['value']),target)==target
                sums.append([sum(r[k] for r in subset) for k in KEYS])
                if not s:
                    out[group]={r['value']:summary([r]) for r in subset}
            assert sums[0]==sums[1]
            out[label] = dict(summary(subset),at_limit=sums[0][-1])
        counts = [table[0,'family',f]['exact'] for f in GROUPS['family']]
        rng = Random(1781)
        draws = sorted(sum(rng.choices(counts,k=8))/32 for _ in range(5000))
        out['exact_cluster_interval'] = [draws[125],draws[4874]]
        assert set(model['switches']) == set(GROUPS['family'])
        for f,k in model['switches'].items():
            x = [table[s,'family',f]['exact'] for s in SEEDS]
            assert type(k) is int and max(x)-min(x)<=k<=min(4,sum(x),12-sum(x))
        out['exact_credit_switches'] = sum(model['switches'].values())
        report[name] = out
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--private-run', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    if args.private_run:
        regrade(args.private_run)
    results = analyze()
    reference = ROOT / 'model_summary.json'
    if args.check:
        assert json.loads(reference.read_bytes()) == results
    else:
        reference.write_text(json.dumps(results, indent=2) + '\n', encoding='utf8')
    for name, values in results.items():
        print(name, values['greedy'], [values[x]['exact'] for x in ['draw29', 'draw71']])
