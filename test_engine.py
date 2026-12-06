import gzip
import unittest
from engine import demo, sponge_v2

class EngineTests(unittest.TestCase):
    def test_demo(self):
        s=demo()
        w,h,d=s["size"]
        self.assertEqual(len(s["blocks"]),w*h*d)
        self.assertEqual(s["non_air"],sum(v!=0 for v in s["blocks"]))
        self.assertTrue(all(0<=v<len(s["palette"]) for v in s["blocks"]))
    def test_export(self):
        raw=gzip.decompress(sponge_v2(demo()))
        self.assertEqual(raw[:12],b"\x0a\x00\x09Schematic")
        self.assertIn(b"BlockData",raw)
        self.assertIn(b"minecraft:stone_bricks",raw)
        self.assertEqual(raw[-1],0)
if __name__=="__main__":
    unittest.main()
