import unittest
import gzip
from pydantic import ValidationError
from architect import Plan, build_plan, prompt_for
from procedural import revision
from engine import sponge_v2
from unittest.mock import patch
from ai_provider import configured

def sample():
    return {"title":"HCF","size":64,"height":20,"operations":[
        {"kind":"fill","start":[20,1,20],"end":[40,1,40],"block":1},
        {"kind":"walls","start":[20,2,20],"end":[40,8,40],"block":1},
        {"kind":"fill","start":[29,2,20],"end":[31,5,20],"block":0},
        {"kind":"gable_x","start":[19,9,19],"end":[41,15,41],"block":3},
        {"kind":"ring","start":[5,1,5],"end":[15,10,15],"block":2},
        {"kind":"ellipsoid","start":[45,4,45],"end":[51,11,51],"block":14}
    ]}

class ArchitectTests(unittest.TestCase):
    def test_same_revision_and_export(self):
        p=Plan.model_validate(sample())
        a=build_plan(p)
        self.assertEqual(revision(a),revision(build_plan(p)))
        self.assertGreater(a["non_air"],64*64)
        raw=gzip.decompress(sponge_v2(a))
        tag=b"\x07\x00\x09BlockData"
        i=raw.index(tag)+len(tag)
        self.assertEqual(raw[i+4:i+4+int.from_bytes(raw[i:i+4],"big")],bytes(a["blocks"]))
        self.assertEqual(a["blocks"][(2*64+20)*64+30],0)
    def test_out_of_bounds(self):
        data=sample();data["operations"][0]["end"]=[64,2,20]
        with self.assertRaises(ValueError): build_plan(Plan.model_validate(data))
    def test_reject_code_and_wrong_material(self):
        data=sample();data["operations"][0]["kind"]="exec"
        with self.assertRaises(ValidationError): Plan.model_validate(data)
        data=sample();data["operations"][0]["block"]=999
        with self.assertRaises(ValidationError): Plan.model_validate(data)
    def test_budget(self):
        data=sample();data["operations"]=[{"kind":"fill","start":[0,0,0],"end":[63,19,63],"block":1}]*100
        with self.assertRaises(ValueError): build_plan(Plan.model_validate(data))
    def test_prompt_and_disabled_provider(self):
        self.assertIn("150",prompt_for("spawn HCF",150,40))
        with patch.dict("os.environ",{},clear=True):
            self.assertFalse(configured())
