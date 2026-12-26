"""Fast, offline tests. No image, codec or inference library is imported."""
import copy
import json
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from clearance import (
    EXPORTED, check_catalog, check_inlay, check_rights, fingerprint, load_catalog,
    verify_exports, verify_script
)
from editorial import ROOT, Script
from merch import examples, sample_check
from theatre import Film, SCENES


class EditorialTests(unittest.TestCase):
    def setUp(self):
        self.s=Script.load()

    def test_ready(self):
        verify_script(self.s)
        self.assertEqual(self.s.frames,1440)
        self.assertEqual(self.s.shot(7.2499)[0],'alert')
        self.assertEqual(self.s.shot(7.25),('wick',0))
        self.assertEqual(self.s.dialogue(7.25)['speaker'],'zhaowan')
        self.assertEqual(self.s.dialogue(12.94)['speaker'],'tinghui')
        self.assertIsNone(self.s.dialogue(12.95))
        self.assertEqual(self.s.dialogue(51.64)['speaker'],'tinghui')
        self.assertIsNone(self.s.dialogue(51.65))
        self.assertEqual(len(SCENES),19)

    def test_bad_edits_blocked(self):
        mutations=[
            lambda d:d['dialogue'][1].update(start=7.79),
            lambda d:d['dialogue'][1].update(speaker='unregistered'),
            lambda d:d['dialogue'][3].update(end=float('nan')),
            lambda d:d['shots'][1].update(at=4.001),
            lambda d:d['beats'][4].update(at=38.24),
            lambda d:d['beats'].pop(0),
            lambda d:d['credits'].pop(),
        ]
        for change in mutations:
            with self.subTest(change=change), self.assertRaises(ValueError):
                d=copy.deepcopy(self.s.story)
                change(d)
                Script(d)

    def test_unknown_scene(self):
        d=copy.deepcopy(self.s.story)
        d['shots'][1]['scene']='missing_shot'
        with self.assertRaisesRegex(ValueError,'镜头实现'):
            Film(Script(d))

    def test_outside_episode(self):
        for t in (-1,60,float('nan')):
            with self.assertRaises(ValueError):
                self.s.shot(t)


class ClearanceTests(unittest.TestCase):
    def setUp(self):
        self.catalog=load_catalog()

    def test_all_declared_sources_and_exports(self):
        self.assertEqual(check_catalog(self.catalog),13)
        self.assertEqual(verify_exports(),15)
        self.assertTrue((ROOT/'assets/inlay.png').is_file())

    def test_missing_and_invalid_scope(self):
        base=self.catalog['materials'][0]
        for missing in ('title','source','scope','confirmed','review'):
            with self.subTest(missing=missing), self.assertRaises(ValueError):
                check_rights({k:v for k,v in base.items() if k!=missing},'demo')
        for patch in ({'source':' '},{'scope':[]},{'confirmed':1},
                      {'review':'pending'},{'scope':'demo'},{'scope':['commercial']}):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                check_rights({**base,**patch},'demo')

    def test_release_or_exclusive_claim_blocked(self):
        with self.assertRaises(ValueError):
            check_catalog(self.catalog,'commercial')
        for edit in ({'public_release':True},{'merchandising':True},{'excluded':[]},
                     {'disclosures':{**self.catalog['disclosures'],'real_people':True}}):
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                check_catalog({**self.catalog,**edit})

    def test_material_drift_or_traversal_blocked(self):
        for files in ({'episode.json':'1'*64},{'episode.json':'0'*64,'../outside':'0'*64}):
            bad=copy.deepcopy(self.catalog)
            bad['materials'][0]['files']=files
            with self.assertRaises(ValueError):
                check_catalog(bad,verify_digests=len(files)==1)

    def test_separate_inlay_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=ROOT/'assets/inlay.png'
            receipt=Path(tmp)/'inlay-rights.json'
            row={**self.catalog['materials'][0],'sha256':fingerprint(p),
                 'fiction_only':True,'ai_disclosed':True}
            receipt.write_text(json.dumps(row),encoding='utf-8')
            check_inlay(p,receipt)
            receipt.write_text(json.dumps({**row,'sha256':'1'*64}),encoding='utf-8')
            with self.assertRaises(ValueError):
                check_inlay(p,receipt)

    def test_transparent_svg_has_no_external_fetches(self):
        for name in EXPORTED:
            if not name.endswith('.svg'):
                continue
            with self.subTest(name=name):
                root=ET.parse(ROOT/'assets'/name).getroot()
                self.assertEqual(root.attrib['viewBox'],'0 0 1000 1000')
                for el in root.iter():
                    self.assertNotIn(el.tag.split('}')[-1],['script','foreignObject'])
                    for key,val in el.attrib.items():
                        if key.endswith('href'):
                            self.assertTrue(val.startswith(('#','data:image/png;base64,')))


class ProductTests(unittest.TestCase):
    def setUp(self):
        self.record=json.loads((ROOT/'rights/pendant-example.json').read_text(encoding='utf-8'))

    def test_positive_and_negative_for_each_category(self):
        rows=examples()
        self.assertEqual(sum(r['state']=='REVIEW' for r in rows),4)
        self.assertEqual(sum(r['state']=='HOLD' for r in rows),4)
        self.assertTrue(all(r['production_allowed'] is False for r in rows))

    def test_numeric_boundary_and_evidence(self):
        self.assertEqual(sample_check(self.record)['state'],'REVIEW')
        for patch in ({'profile_error_mm':.20001},{'sharp_edges':-1},{'sharp_edges':.1},
                      {'profile_error_mm':float('inf')},{'sharp_edges':False},
                      {'sharp_edges':'0'},{'metal_report':1},{'safety_file':None}):
            record=copy.deepcopy(self.record)
            record['data'].update(patch)
            with self.subTest(patch=patch):
                self.assertEqual(sample_check(record)['state'],'HOLD')
        del self.record['data']['joint_report']
        self.assertEqual(sample_check(self.record)['issues'][0]['field'],'joint_report')


if __name__=='__main__':
    unittest.main()
