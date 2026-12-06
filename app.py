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
from pydantic import BaseModel, Field, ConfigDict
from engine import demo, sponge_v2
from procedural import Spec, generate, revision

BASE = Path(__file__).resolve().parent
app = FastAPI(title="Build-AI", version="0.4.1")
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
    return {"status":"ok","mode":"studio","version":"0.4.1","automatic":bool(detailed_access(request) and (local_configured() or (request.url.scheme=="https" and configured())))}

@app.post("/api/build")
def build(spec: BuildSpec):
    scene=generate(Spec(**spec.model_dump()))
    return {"size":scene["size"],"palette":scene["palette"],"non_air":scene["non_air"],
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

class PlanApproval(BaseModel):
    model_config = ConfigDict(extra="forbid")
    plan: Plan
    revision: str = Field(pattern=r"^[0-9a-f]{64}$")

def plan_scene(plan):
    try:
        return build_plan(plan)
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from None

def plan_preview(plan):
    scene=plan_scene(plan)
    return {"size":scene["size"],"palette":scene["palette"],"non_air":scene["non_air"],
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
        return plan_preview(plan)
    finally:
        _ai_lock.release()


_jobs_lock=threading.Lock()
_jobs={}
def _run_job(job_id,data,provider):
    try:
        plan=provider(data.description,data.size,data.height,data.previous)
        result=plan_preview(plan)
        with _jobs_lock:
            _jobs[job_id].update(state="ready",result=result)
    except Exception:
        with _jobs_lock:
            _jobs[job_id].update(state="error",error="No se pudo completar el diseño. Revisa la sesión, los límites o prueba una descripción más sencilla.")
    finally:
        with _jobs_lock:
            _jobs[job_id]["finished"]=time.monotonic()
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
            _jobs[job_id]={"state":"working"}
        threading.Thread(target=_run_job,args=(job_id,data,provider),daemon=True).start()
    except Exception:
        _ai_lock.release()
        raise
    return {"id":job_id}

@app.get("/api/studio/jobs/{job_id}")
def studio_job(job_id: str,request: Request):
    if not detailed_access(request):
        raise HTTPException(403,"Acceso privado requerido.")
    with _jobs_lock:
        if job_id not in _jobs:
            raise HTTPException(404,"El trabajo ya no está disponible.")
        return dict(_jobs[job_id])
