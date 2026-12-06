import os
import tempfile
import unittest
from unittest.mock import patch
from architect import Plan,build_plan
from geometry import roof,STATIONS
from procedural import Volume,Spec,generate
from quality import hcf_checks
import projects


class QualityTests(unittest.TestCase):
    def test_roof_coverage_and_face_contact(self):
        for kind in ("gable_x","gable_z","pyramid"):
            for width,depth,height in ((42,37,4),(9,10,19),(16,18,1)):
                v=Volume(48,22)
                roof(v,(1,1,1),(width,height,depth),3,kind)
                for x in range(1,width+1):
                    for z in range(1,depth+1):
                        self.assertTrue(any(v.blocks[(y*48+z)*48+x] for y in range(1,height+1)))
                for y in range(1,height):
                    self.assertTrue(any(a and b for a,b in zip(v.blocks[y*48**2:(y+1)*48**2],
                                                             v.blocks[(y+1)*48**2:(y+2)*48**2])))
    def test_functional_quick_spawns(self):
        for n in (64,150,200):
            scene=generate(Spec(size=n))
            hcf_checks(scene,"Spawn HCF")
            self.assertEqual(set(scene["zones"]),set(STATIONS))
            for kind,points in scene["zones"].items():
                for x,y,z in points:
                    self.assertEqual(scene["blocks"][((y-1)*n+z)*n+x],STATIONS[kind])
    def test_missing_and_unreachable(self):
        scene=generate(Spec(size=64,crates=False))
        hcf_checks(scene,"Templo")
        with self.assertRaisesRegex(ValueError,"Faltan"): hcf_checks(scene,"HCF")
        scene=generate(Spec(size=64))
        for y in range(1,scene["size"][1]):
            for z in range(64): scene["blocks"][(y*64+z)*64]=1
        with self.assertRaisesRegex(ValueError,"3 bordes"): hcf_checks(scene,"HCF")
    def test_overwritten_pedestal(self):
        plan=Plan.model_validate({"title":"Prueba","size":64,"height":20,"operations":[
            dict(kind="crates",start=[4,0,4],end=[14,8,14],block=3),
            dict(kind="fill",start=[6,2,9],end=[6,3,9],block=1)]})
        with self.assertRaisesRegex(ValueError,"obstruida"): build_plan(plan)
    def test_storage(self):
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,BUILD_STUDIO_DATA=d):
            a=projects.save({"description":"uno"})
            key=a["project_id"]
            projects.save({"description":"dos"},key,1)
            self.assertEqual(projects.current(key,"undo")["description"],"uno")
            clone=projects.current(key,"duplicate")["project_id"]
            projects.current(key,"redo")
            with self.assertRaises(ValueError): projects.save({},key,1)
            projects.current(key,"delete")
            self.assertEqual(projects.current(clone)["sequence"],1)
            self.assertEqual(projects.current(clone,"redo")["description"],"dos")

    def test_recover_once_and_commit_result(self):
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,BUILD_STUDIO_DATA=d):
            projects.queue_job("a","{}","local")
            self.assertEqual(projects.interrupted_jobs()[0]["id"],"a")
            self.assertEqual(projects.interrupted_jobs(),[])
            self.assertEqual(projects.job_status("a")["state"],"error")
            projects.queue_job("b","{}","local")
            saved=projects.save({"description":"recovered"},job_id="b")
            self.assertEqual(projects.job_status("b")["result"],saved)
    def test_general_layout_has_no_hcf_reservations(self):
        scene=generate(Spec(layout="general",size=64))
        self.assertFalse(scene["zones"])
    def test_final_roof_inspection(self):
        from quality import inspect
        plan=Plan.model_validate({"title":"Prueba","size":64,"height":20,"operations":[
            dict(kind="gable_z",start=[4,2,4],end=[18,8,14],block=3),
            dict(kind="fill",start=[6,2,9],end=[6,9,9],block=0)]})
        with self.assertRaisesRegex(ValueError,"perforada"): inspect(build_plan(plan),plan)

    def test_complete_measured_empty_hall_and_missing_zones(self):
        from planner import complete
        from procedural import revision
        plan=Plan.model_validate({"title":"Puerto","size":64,"height":20,"operations":[
            dict(kind="walls",start=[25,1,21],end=[37,6,34],block=1),
            dict(kind="gable_z",start=[24,7,20],end=[38,12,35],block=3)]})
        repaired,scene,count=complete(plan,build_plan(plan),"HCF sin tiendas")
        self.assertGreater(count,0)
        self.assertNotIn("shop",scene["zones"])
        self.assertEqual(len(scene["zones"]),5)
        self.assertEqual(scene["blocks"][(1*64+21)*64+31],0)
        self.assertEqual(revision(scene),revision(build_plan(repaired)))

    def test_single_gate_cannot_count_as_four_exits(self):
        scene=generate(Spec(size=64,walls=False))
        n=64
        for y in range(1,6):
            for p in range(2,n-2):
                for x,z in ((2,p),(n-3,p),(p,2),(p,n-3)):
                    if z==2 and abs(x-n//2)<=2: continue
                    scene["blocks"][(y*n+z)*n+x]=1
        with self.assertRaisesRegex(ValueError,"1 bordes"): hcf_checks(scene,"spawn HCF")

    def test_excluded_zones_and_exit_count(self):
        scene=generate(Spec(size=64,crates=False))
        hcf_checks(scene,"HCF con dos salidas, sin crates, NPCs, tiendas, reparación, encantamientos ni pociones")
        self.assertIsNotNone(scene.get("spawn"))

    def test_detached_elements_get_replayable_supports(self):
        from planner import complete
        plan=Plan.model_validate({"title":"Bosque","size":64,"height":20,"operations":[
            dict(kind="fill",start=[10,5,10],end=[13,5,10],block=13)]})
        fixed,scene,count=complete(plan,build_plan(plan),"Bosque")
        self.assertEqual(count,1)
        self.assertEqual(fixed.operations[-1].end,[10,4,10])
        self.assertEqual(scene["blocks"][(3*64+10)*64+10],13)
        self.assertEqual(complete(plan,build_plan(plan),"Isla flotante")[2],0)

    def test_worker_replans_failed_structure_then_persists(self):
        import app
        import threading
        blocked=Plan.model_validate({"title":"Puerto","size":64,"height":20,"operations":[
            dict(kind="fill",start=[0,1,0],end=[63,19,63],block=1)]})
        valid=Plan.model_validate({"title":"Puerto","size":64,"height":20,"operations":[
            dict(kind="hall",start=[4,0,4],end=[20,12,20],block=1)]})
        calls=[]
        def provider(description,*args):
            calls.append(description)
            return blocked if len(calls)==1 else valid
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,BUILD_STUDIO_DATA=d):
            key="unit-job"
            request=app.ArchitectRequest(size=64,height=20,description="Puerto HCF")
            projects.queue_job(key,request.model_dump_json(),"api")
            app._jobs[key]={"state":"working"}
            app._cancel[key]=threading.Event()
            self.assertTrue(app._ai_lock.acquire(False))
            try:
                app._run_job(key,request,provider)
                self.assertEqual(len(calls),2)
                self.assertIn("defecto medido",calls[1])
                result=projects.job_status(key)["result"]
                self.assertEqual(len(result["exits"]),4)
                self.assertEqual(set(result["zones"]),set(STATIONS))
            finally:
                app._jobs.pop(key,None)

    def test_secondary_route_replays_without_paving_through_walls(self):
        from planner import complete
        plan=Plan.model_validate({"title":"Puerto","size":64,"height":20,"operations":[
            dict(kind="crates",start=[10,0,10],end=[20,7,20],block=3),
            dict(kind="fill",start=[25,1,1],end=[25,3,28],block=1)]})
        fixed,scene,count=complete(plan,build_plan(plan),"HCF")
        self.assertIn("hcf_paths",[op.kind for op in fixed.operations])
        self.assertEqual(scene["blocks"][15*64+25],4)
        self.assertTrue(any(scene["blocks"][c*64+15]==8 for c in (9,21)))
        self.assertEqual(scene["blocks"],build_plan(fixed)["blocks"])
