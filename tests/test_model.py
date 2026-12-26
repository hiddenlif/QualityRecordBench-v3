import json
import unittest
from model_check import aggregate, analyze, truncated, decode, GROUPS, SEEDS
from fence_check import unwrap


class ModelChecks(unittest.TestCase):
    def test_first_stop_ends_answer(self):
        for name, stop in [('qwen15',151643),('phi35',32001),('mistral7',2)]:
            self.assertFalse(truncated(name,[44,stop]+[0]*126))
            self.assertFalse(truncated(name,[44]*127+[stop]))
            self.assertTrue(truncated(name,[44]*128))
            with self.assertRaises(AssertionError):
                truncated(name,[44]*120)

    def test_no_repair(self):
        for example in ['{"decision":1,"decision":2}', 'NaN', '{} ok', '```json\n{}\n```']:
            self.assertIsNone(decode(example))
        self.assertEqual(decode(unwrap('```json\n{}\n```')), {})
        self.assertIsNone(decode(unwrap('ok\n```json\n{}\n```')))

    def test_grid(self):
        cells = [(f,d) for f in GROUPS['family'] for d in GROUPS['level']]
        ids = list(range(32))
        rows = [dict(seed=s,id=i,family=f,level=d,exact=int(i==7 and s==29),
                     missed=1,supported=0,codes=0,unsupported=0,decision=1,valid=1,at_limit=0)
                for s in SEEDS for i,(f,d) in enumerate(cells)]
        identity, groups, switches = aggregate(rows,ids)
        self.assertEqual(sum(switches.values()),1)
        self.assertEqual(switches[cells[7][0]],1)
        self.assertEqual(len(groups),36)
        self.assertTrue(all(r['n'] in (4,8) and 'id' not in r for r in groups))
        rows[34],rows[35]=rows[35],rows[34]
        with self.assertRaises(AssertionError):
            aggregate(rows,ids)
        rows[34]=rows[35]
        with self.assertRaises(AssertionError):
            aggregate(rows,ids)

    def test_public_replay(self):
        self.assertEqual(len(analyze()),6)
