import gzip
import unittest
from procedural import Spec, generate, revision, THEMES
from engine import sponge_v2

class ProceduralTests(unittest.TestCase):
    def test_bounds_and_themes(self):
        for n,h in [(64,20),(150,40),(200,64)]:
            for theme in THEMES:
                s=generate(Spec(size=n,height=h,theme=theme))
                self.assertEqual(len(s["blocks"]),n*n*h)
                self.assertEqual(s["non_air"],len(s["blocks"])-s["blocks"].count(0))
                self.assertLess(max(s["blocks"]),len(s["palette"]))
    def test_reproducible_and_changes(self):
        a=generate(Spec())
        self.assertEqual(revision(a),revision(generate(Spec())))
        self.assertNotEqual(revision(a),revision(generate(Spec(walls=False))))
        self.assertNotEqual(revision(a),revision(generate(Spec(theme="dark"))))
    def test_export_exact_order(self):
        scene=generate(Spec(size=64,height=20))
        data=gzip.decompress(sponge_v2(scene))
        key=b"\x07\x00\x09BlockData"
        pos=data.index(key)+len(key)
        length=int.from_bytes(data[pos:pos+4],"big")
        self.assertEqual(data[pos+4:pos+4+length],bytes(scene["blocks"]))
    def test_limits(self):
        for kwargs in ({"size":63},{"height":65},{"theme":"unknown"},{"seed":-1}):
            with self.assertRaises(ValueError):
                Spec(**kwargs)

if __name__=="__main__":
    unittest.main()
