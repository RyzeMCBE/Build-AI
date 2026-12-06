from pathlib import Path
from base64 import b64encode
from typing import Literal
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.gzip import GZipMiddleware
from pydantic import BaseModel, Field, ConfigDict
from engine import demo, sponge_v2
from procedural import Spec, generate, revision

BASE = Path(__file__).resolve().parent
app = FastAPI(title="Build-AI", version="0.2.0")
app.add_middleware(GZipMiddleware, minimum_size=1024)
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")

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
def health():
    return {"status":"ok","mode":"procedural","version":"0.2.0"}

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
