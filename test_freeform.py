import unittest
from collections import deque

from architect import Plan, build_plan, prompt_for
from quality import inspect


def operation(kind, low, high, block):
    return dict(kind=kind,start=low,end=high,block=block)


def plan(kind, edits=()):
    return Plan.model_validate(dict(title="Astillero",size=64,height=24,operations=[
        operation(kind,[9,2,15],[39,16,29],8),*edits]))


class FreeformTests(unittest.TestCase):
    def test_interior_has_no_path_to_exterior(self):
        for kind in ("shell","tube_x","tube_y","tube_z"):
            with self.subTest(kind=kind):
                p=plan(kind)
                scene=build_plan(p)
                blocks=scene["blocks"]
                center=(24,9,22)
                def block(x,y,z):
                    return blocks[(y*64+z)*64+x]
                self.assertEqual(block(*center),0)
                queue=deque([center])
                seen={center}
                while queue:
                    x,y,z=queue.popleft()
                    self.assertTrue(9<=x<=39 and 2<=y<=16 and 15<=z<=29)
                    for step in ((x+1,y,z),(x-1,y,z),(x,y+1,z),(x,y-1,z),(x,y,z+1),(x,y,z-1)):
                        if step not in seen and not block(*step):
                            seen.add(step)
                            queue.append(step)
                self.assertGreater(len(seen),500)
                self.assertEqual(inspect(scene,p)["checked_skins"],1)

    def test_porthole_and_accidental_breach(self):
        for kind in ("fill","opening"):
            p=plan("tube_x",[operation(kind,[9,8,21],[9,10,23],0)])
            scene=build_plan(p)
            self.assertFalse(scene["blocks"][(9*64+22)*64+9])
            if kind=="fill":
                with self.assertRaisesRegex(ValueError,"perforada"): inspect(scene,p)
            else:
                inspect(scene,p)

    def test_early_opening_does_not_hide_a_later_defect(self):
        data=plan("tube_x",[operation("fill",[9,9,22],[9,9,22],0)]).model_dump()
        data["operations"].insert(0,operation("opening",[9,9,22],[9,9,22],0))
        p=Plan.model_validate(data)
        with self.assertRaisesRegex(ValueError,"perforada"): inspect(build_plan(p),p)

    def test_design_guidance(self):
        self.assertNotIn("Usa las seis estaciones",prompt_for("un submarino de exploración",100,32))
        self.assertIn("Usa las seis estaciones",prompt_for("un spawn HCF",100,32))
