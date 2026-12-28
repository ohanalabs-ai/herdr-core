import csv
import json
from pathlib import Path
import unittest

import inventory as inv

HERE = Path(__file__).resolve().parent
ENTRY = dict(fullName='team/tool', path='ui', headCommit='d' * 40, pushedAt='2026-11-30T14:00:00Z',
             name='A Kanban', blurb='handoff to Kubernetes', stars=1,
             previewUrl='https://assets.herdr.dev/previews/' + 'b'*64 + '.png')
DATE = '2026-12-01T15:00:00Z'


class Inventory(unittest.TestCase):
    def test_scoring(self):
        item = inv.item('mod', ENTRY, DATE, {})
        self.assertEqual(item['id'], 'mod:team/tool:ui')
        self.assertEqual(item['url'], 'https://github.com/team/tool/blob/' + 'd'*40 + '/ui/RECIPE.md')
        self.assertEqual(set(item['roles']), {'kanban', 'handoff', 'platform'})
        self.assertEqual(item['score'], 75)
        self.assertEqual(inv.item('mod', dict(ENTRY, stars=100000), DATE, {}), item)
        self.assertEqual(inv.score(['kanban', 'dev', 'leadership'], 'source', 1, True, True), 100)
        self.assertEqual(inv.score(['other'], 'index', 91, False, False), 0)
        self.assertEqual(inv.score(['visual'], 'recipe', 15, True, False), 50)

    def test_invalid_references(self):
        row = dict(ENTRY, headCommit='b' * 64, previewUrl='https://not-herdr.invalid/image.png')
        item = inv.item('layout', row, DATE, {})
        self.assertEqual(item['url'], 'https://github.com/team/tool')
        self.assertIn('pin-unverified', item['flags'])
        self.assertEqual(item['preview'], '')
        for key, val in [('fullName','te@am/tool'), ('path','../b'), ('path','x/%0d')]:
            with self.assertRaises(ValueError):
                inv.item('mod', dict(ENTRY, **{key:val}), DATE, {})

    def test_trust_boundaries(self):
        self.assertEqual(inv.cell(' =1+2'), "' =1+2")
        self.assertEqual(inv.cell('a@b'), 'a@b')
        item = inv.item('mod', ENTRY, DATE, {})
        stale = {item['id']: dict(headCommit='a'*40, note='old review')}
        self.assertEqual(inv.item('mod', ENTRY, DATE, stale), item)

    def test_combined_search_and_protocol(self):
        rows = [inv.item('mod', dict(ENTRY, name='Terminal', blurb=b), DATE, {})
                for b in ('agent-written markdown', 'A2UI control panel', 'AG-UI events')]
        self.assertNotIn('generated-ui', rows[0]['roles'])
        self.assertIn('generated-ui', rows[2]['roles'])
        self.assertEqual(list(inv.query(rows, 'generated-ui', 'mod', 'index', 'a2ui')), rows[1:2])
        self.assertFalse(list(inv.query(rows, kind='layout')))

    def test_reproducibility(self):
        reviews = json.loads((HERE/'reviews.json').read_text(encoding='utf-8'))
        replay, _ = inv.build(inv.load_inputs(HERE/'snapshots'), reviews)
        self.assertEqual(replay, json.loads((HERE/'gallery.json').read_text(encoding='utf-8')))

    def test_frozen_exports(self):
        gallery = json.loads((HERE/'gallery.json').read_text(encoding='utf-8'))
        items, meta = gallery['items'], gallery['meta']
        self.assertEqual((meta['mods'], meta['layouts']), (1948, 966))
        self.assertEqual(len(items), meta['mods'] + meta['layouts'])
        self.assertEqual(len(set(i['id'] for i in items)), len(items))
        self.assertEqual(items, sorted(items,key=lambda i:(-i['score'], i['id'])))
        reviews = json.loads((HERE/'reviews.json').read_text(encoding='utf-8'))
        self.assertEqual(len(reviews), 56)
        self.assertEqual({i['id'] for i in items if i['review'] != 'index'}, set(reviews))
        with (HERE/'inventory.csv').open(encoding='utf-8',newline='') as f:
            csv_items = list(csv.DictReader(f))
        self.assertEqual([x['id'] for x in csv_items], [i['id'] for i in items])
        for i, row in zip(items, csv_items):
            self.assertLessEqual(i['score'],100)
            self.assertGreaterEqual(i['score'],0)
            self.assertEqual(i['score'],int(row['score']))
            if i['review'] != 'index':
                r = reviews[i['id']]
                self.assertIn(r['headCommit'],i['url'])
                self.assertRegex(r['recipeSha256'],r'^[0-9a-f]{64}$')
                if i['review']=='source':
                    self.assertRegex(r['sourceSha256'],r'^[0-9a-f]{64}$')
                    self.assertIn(r['source'], row['sourceUrl'])
        for role in inv.ROLES:
            self.assertTrue(any(role in i['roles'] and i['review']=='source' for i in items), role)


if __name__ == '__main__':
    unittest.main()
