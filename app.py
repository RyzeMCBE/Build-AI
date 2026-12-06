from contextlib import asynccontextmanager
import logging
import projects
from workload import WorkloadLimits
from planner import complete
from provider_errors import ProviderError, InvalidPlanError
from quality import hcf_checks, inspect
from pathlib import Path
from base64 import b64encode
from typing import Literal
import hmac
import os
import threading
import base64
import time
import secrets
from codex_provider import configured as local_configured, request_plan as local_request
from fastapi import Request
from architect import Plan, build_plan, prompt_for
from ai_provider import configured, request_plan
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.gzip import GZipMiddleware
from pydantic import BaseModel, Field, ConfigDict, ValidationError
from engine import demo, sponge_v2
from procedural import Spec, generate, revision

BASE = Path(__file__).resolve().parent
@asynccontextmanager
async def lifespan(app):
    resume_generation()
    yield

app = FastAPI(title="Build-AI", version="0.5.2", lifespan=lifespan)
app.add_middleware(WorkloadLimits)
app.add_middleware(GZipMiddleware, minimum_size=1024)
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")

def local_http_enabled():
    return os.getenv("BUILD_STUDIO_LOCAL_HTTP")=="1" and local_configured()

def detailed_access(request):
    return bool(os.getenv("BUILD_STUDIO_PASSWORD") and (request.url.scheme=="https" or local_http_enabled()))

@app.middleware("http")
async def private_access(request: Request, call_next):
    password=os.getenv("BUILD_STUDIO_PASSWORD")
    if password:
        if request.url.scheme!="https" and not local_http_enabled() and not (request.client and request.client.host in ("127.0.0.1","::1") and request.url.hostname in ("127.0.0.1","localhost","::1")):
            return Response("HTTPS requerido",status_code=403)
        auth=request.headers.get("Authorization","")
        try:
            user,secret=base64.b64decode(auth.removeprefix("Basic "),validate=True).decode().split(":",1)
            valid=auth.startswith("Basic ") and hmac.compare_digest(user.encode(),b"studio") and hmac.compare_digest(secret.encode(),password.encode())
        except (ValueError,UnicodeError):
            valid=False
        if not valid:
            return Response("Acceso privado",status_code=401,headers={"WWW-Authenticate":'Basic realm="Build Studio", charset="UTF-8"'})
        # Protect state-changing requests from cross-site browser submissions.
        if request.method=="POST" and request.headers.get("X-Studio-Request")!="1":
            return Response("Solicitud no autorizada",status_code=403)
    response=await call_next(request)
    if password:
        response.headers["Cache-Control"]="no-store"
    response.headers["X-Content-Type-Options"]="nosniff"
    response.headers["Referrer-Policy"]="no-referrer"
    return response

class BuildSpec(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    size: int = Field(default=150, ge=64, le=200)
    height: int = Field(default=40, ge=20, le=64)
    layout: Literal["hcf","general"]="hcf"
    theme: Literal["nordic","medieval","oriental","dark"] = "nordic"
    seed: int = Field(default=42, ge=0, le=2147483647)
    castle: bool = True
    walls: bool = True
    roads: bool = True
    crates: bool = True
    trees: bool = True

class Approval(BaseModel):
    model_config = ConfigDict(extra="forbid")
    spec: BuildSpec
    revision: str = Field(pattern=r"^[0-9a-f]{64}$")

@app.get("/")
def home():
    return FileResponse(BASE / "static" / "index.html")

@app.get("/api/health")
def health(request: Request):
    return {"status":"ok","mode":"studio","version":"0.5.2","projects":bool(os.getenv("BUILD_STUDIO_PASSWORD")),"automatic":bool(detailed_access(request) and (local_configured() or (request.url.scheme=="https" and configured())))}

@app.post("/api/build")
def build(spec: BuildSpec):
    scene=generate(Spec(**spec.model_dump()))
    if spec.layout=="hcf":
        hcf_checks(scene,"HCF" if spec.crates else "HCF sin crates, NPCs, tiendas, reparación, encantamientos ni pociones")
    return {"spawn":scene.get("spawn"),"exits":scene.get("exits",[]),"zones":scene.get("zones",{}),"size":scene["size"],"palette":scene["palette"],"non_air":scene["non_air"],
            "blocks_b64":b64encode(scene["blocks"]).decode("ascii"),
            "revision":revision(scene),"spec":spec.model_dump()}

@app.post("/api/export")
def export(approval: Approval):
    scene=generate(Spec(**approval.spec.model_dump()))
    actual=revision(scene)
    if actual!=approval.revision:
        raise HTTPException(409,"El diseño cambió. Genera y revisa la vista antes de exportar.")
    name=f'build-ai-{actual[:12]}.schem'
    return Response(sponge_v2(scene),media_type="application/octet-stream",
                    headers={"Content-Disposition":f'attachment; filename="{name}"',
                             "X-Build-Revision":actual})

@app.get("/api/demo")
def old_demo():
    return demo()

@app.post("/api/demo/export")
def old_demo_export():
    return Response(sponge_v2(demo()),media_type="application/octet-stream",
                    headers={"Content-Disposition":'attachment; filename="build-ai-demo.schem"'})


class ArchitectRequest(BaseModel):
    model_config = ConfigDict(extra="forbid",strict=True)
    description: str = Field(min_length=1,max_length=3000)
    size: int = Field(ge=64,le=200)
    height: int = Field(ge=20,le=64)
    previous: Plan | None = None
    project_id: str | None = Field(default=None,pattern=r"^[0-9a-f]{24}$")
    sequence: int | None = Field(default=None,ge=1)

class PlanApproval(BaseModel):
    model_config = ConfigDict(extra="forbid")
    plan: Plan
    revision: str = Field(pattern=r"^[0-9a-f]{64}$")

def plan_scene(plan):
    try:
        return build_plan(plan)
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from None

def plan_preview(plan,description=None):
    scene=plan_scene(plan)
    try:
        if description:
            plan,scene,_=complete(plan,scene,description)
            hcf_checks(scene,description)
        report=inspect(scene,plan)
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from None
    return {"quality":report,"spawn":scene.get("spawn"),"exits":scene.get("exits",[]),"zones":scene.get("zones",{}),"size":scene["size"],"palette":scene["palette"],"non_air":scene["non_air"],
            "blocks_b64":b64encode(scene["blocks"]).decode("ascii"),
            "revision":revision(scene),"plan":plan.model_dump()}

@app.post("/api/architect/prompt")
def architect_prompt(data: ArchitectRequest):
    return {"prompt":prompt_for(data.description,data.size,data.height,data.previous)}

@app.post("/api/architect/preview")
def architect_preview(plan: Plan):
    return plan_preview(plan)

@app.post("/api/architect/export")
def architect_export(approval: PlanApproval):
    scene=plan_scene(approval.plan)
    actual=revision(scene)
    if not hmac.compare_digest(actual,approval.revision):
        raise HTTPException(409,"La revisión cambió. Genera otra vista.")
    return Response(sponge_v2(scene),media_type="application/octet-stream",
        headers={"Content-Disposition":f'attachment; filename="build-ai-{actual[:12]}.schem"',
                 "X-Build-Revision":actual})

_ai_lock=threading.Lock()
@app.post("/api/architect/automatic")
def architect_automatic(data: ArchitectRequest,request: Request):
    # Require real HTTPS at a trusted local reverse proxy and an independent secret.
    if not configured():
        raise HTTPException(503,"API automática desactivada")
    if request.url.scheme!="https":
        raise HTTPException(403,"La generación automática requiere HTTPS")
    if not hmac.compare_digest(request.headers.get("X-Build-AI-Token","").encode(),
                               os.environ["BUILD_AI_ADMIN_TOKEN"].encode()):
        raise HTTPException(401,"Token de administrador incorrecto")
    if not _ai_lock.acquire(blocking=False):
        raise HTTPException(429,"Ya hay una generación automática activa")
    try:
        try:
            plan=request_plan(data.description,data.size,data.height,data.previous)
        except RuntimeError as exc:
            raise HTTPException(502,str(exc)) from None
        return plan_preview(plan,data.description)
    finally:
        _ai_lock.release()


_jobs_lock=threading.Lock()
_jobs={}
_cancel={}
def _run_job(job_id,data,provider):
    cancel=_cancel[job_id]
    def stage(label):
        with _jobs_lock:
            if cancel.is_set(): raise InterruptedError()
            _jobs[job_id]["stage"]=label
    try:
        prompt=data.description
        brief=data.description
        prior=data.previous
        if data.project_id:
            saved=projects.current(data.project_id)
            if saved["sequence"]!=data.sequence: raise ValueError("La revisión del proyecto cambió")
            if not prior and saved.get("spec"):
                prompt+="\nDiseño rápido de partida: "+str(saved["spec"])
            # Carry existing design requirements into an edit, unless its new instructions replace them.
            if saved.get("description"):
                brief=saved.get("brief",saved["description"])+"\nModificación: "+data.description
                prompt="Descripción original: "+saved.get("brief",saved["description"])+"\nModificación solicitada: "+prompt
        for attempt in range(2):
            stage("Planificación y distribución" if not attempt else "Corrección del plano")
            try:
                if provider is local_request:
                    plan=provider(prompt,data.size,data.height,prior,cancel=cancel)
                else:
                    plan=provider(prompt,data.size,data.height,prior)
            except InvalidPlanError:
                if attempt: raise
                prompt+="\nEl plano anterior no cumplió el formato o los límites. Devuelve un JSON completo y válido, con las dimensiones exactas y menos de 400 operaciones. Conserva todos los requisitos."
                continue
            stage("Construcción de geometrías")
            try:
                scene=build_plan(plan)
                stage("Validación de accesos y zonas")
                plan,scene,repairs=complete(plan,scene,brief)
                report=inspect(scene,plan)
                report["plan_repairs"]=repairs
                hcf_checks(scene,brief)
                break
            except ValueError as exc:
                if attempt: raise
                prompt=prompt+"\nCorrige este defecto medido en el volumen: "+str(exc)
                prior=plan
        stage("Guardado de la revisión")
        result={"size":scene["size"],"palette":scene["palette"],"non_air":scene["non_air"],
                "blocks_b64":b64encode(scene["blocks"]).decode("ascii"),"zones":scene["zones"],
                "quality":report,"exits":scene.get("exits",[]),"spawn":scene.get("spawn"),"revision":revision(scene),"plan":plan.model_dump(),
                "description":data.description,"brief":brief[-6000:]}
        with _jobs_lock:
            if cancel.is_set(): raise InterruptedError()
            result=projects.save(result,data.project_id,data.sequence,job_id)
            _jobs[job_id].update(state="ready",result=result)
    except InterruptedError:
        with _jobs_lock: _jobs[job_id].update(state="cancelled")
    except Exception as exc:
        with _jobs_lock:
            current_stage=_jobs[job_id].get("stage","Generación")
            message=(str(exc) if isinstance(exc,(ProviderError,ValueError)) and not isinstance(exc,ValidationError)
                     else "Error interno durante la generación. Consulta el registro del servicio.")
            logging.getLogger(__name__).warning("Generation failed job=%s stage=%s type=%s",job_id,current_stage,type(exc).__name__)
            _jobs[job_id].update(state="cancelled" if cancel.is_set() else "error",
                error=f"{current_stage}: {message} (ID: {job_id[:8]})")
    finally:
        with _jobs_lock:
            state=_jobs[job_id]["state"]
            _cancel.pop(job_id,None)
            _jobs[job_id]["finished"]=time.monotonic()
        try:
            if state!="ready": projects.finish_job(job_id,state)
        finally:
            _ai_lock.release()

def resume_generation():
    if not os.getenv("BUILD_STUDIO_PASSWORD"): return
    for row in projects.interrupted_jobs():
        provider=local_request if row["provider"]=="local" and local_configured() else request_plan if row["provider"]=="api" and configured() else None
        if provider is None or not _ai_lock.acquire(blocking=False):
            projects.finish_job(row["id"],"error")
            continue
        key=row["id"]
        try:
            data=ArchitectRequest.model_validate_json(row["request"])
            _jobs[key]={"state":"working","stage":"Recuperación"}
            _cancel[key]=threading.Event()
            threading.Thread(target=_run_job,args=(key,data,provider),daemon=True).start()
        except Exception:
            projects.finish_job(key,"error")
            _ai_lock.release()

@app.post("/api/studio/generate",status_code=202)
def studio_generate(data: ArchitectRequest,request: Request):
    if not detailed_access(request):
        raise HTTPException(403,"El modo detallado requiere acceso privado.")
    if local_configured():
        provider=local_request
    elif request.url.scheme=="https" and configured():
        provider=request_plan
    else:
        raise HTTPException(503,"Motor detallado no disponible.")
    if (data.project_id is None)!=(data.sequence is None):
        raise HTTPException(422,"La modificación requiere un proyecto y su revisión")
    if not _ai_lock.acquire(blocking=False):
        raise HTTPException(429,"Ya hay un diseño en proceso.")
    job_id=secrets.token_hex(16)
    try:
        with _jobs_lock:
            now=time.monotonic()
            for key in list(_jobs):
                if now-_jobs[key].get("finished",now)>1800:
                    del _jobs[key]
            while len(_jobs)>=4:
                del _jobs[next(iter(_jobs))]
            _jobs[job_id]={"state":"working","stage":"Interpretación"}
            _cancel[job_id]=threading.Event()
        projects.queue_job(job_id,data.model_dump_json(),"local" if provider is local_request else "api")
        threading.Thread(target=_run_job,args=(job_id,data,provider),daemon=True).start()
    except Exception:
        with _jobs_lock:
            _jobs.pop(job_id,None)
            _cancel.pop(job_id,None)
        _ai_lock.release()
        raise
    return {"id":job_id}

@app.get("/api/studio/jobs/{job_id}")
def studio_job(job_id: str,request: Request):
    if not detailed_access(request):
        raise HTTPException(403,"Acceso privado requerido.")
    with _jobs_lock:
        if job_id not in _jobs:
            try: return projects.job_status(job_id)
            except KeyError: raise HTTPException(404,"El trabajo ya no está disponible.") from None
        return dict(_jobs[job_id])

@app.post("/api/studio/jobs/{job_id}/cancel")
def cancel_job(job_id:str,request:Request):
    if not detailed_access(request): raise HTTPException(403)
    with _jobs_lock:
        if job_id not in _jobs: raise HTTPException(404)
        if job_id in _cancel: _cancel[job_id].set()
    return {"ok":True}

def private_projects(request):
    if not os.getenv("BUILD_STUDIO_PASSWORD"): raise HTTPException(403,"Los proyectos requieren acceso privado")

@app.get("/api/studio/projects")
def project_list(request:Request):
    private_projects(request)
    return projects.catalog()

class ProjectAction(BaseModel):
    action: Literal["open","rename","duplicate","delete","undo","redo","history","restore","export"]
    name: str = Field(default="",max_length=120)

@app.post("/api/studio/projects/{key}")
def project_action(key:str,body:ProjectAction,request:Request):
    private_projects(request)
    if body.action=="rename" and not body.name.strip(): raise HTTPException(422,"Escribe un nombre")
    try:
        result=projects.current(key,"open" if body.action=="export" else body.action,body.name)
    except KeyError: raise HTTPException(404,"Proyecto no disponible") from None
    except ValueError as exc: raise HTTPException(409,str(exc)) from None
    if body.action=="export":
        result["blocks"]=base64.b64decode(result["blocks_b64"])
        if body.name!=revision(result): raise HTTPException(409,"El proyecto cambió")
        return Response(sponge_v2(result),media_type="application/octet-stream",headers={"X-Build-Revision":body.name})
    return result

class SavePreview(BaseModel):
    spec: BuildSpec | None=None
    plan: Plan | None=None
    description:str=Field(default="",max_length=3000)

@app.post("/api/studio/save-preview")
def save_preview(body:SavePreview,request:Request):
    private_projects(request)
    if bool(body.plan)==bool(body.spec): raise HTTPException(422)
    result=plan_preview(body.plan) if body.plan else build(body.spec)
    result["description"]=body.description
    try: return projects.save(result)
    except ValueError as exc: raise HTTPException(409,str(exc)) from None
