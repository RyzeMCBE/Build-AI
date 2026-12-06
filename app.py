from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from engine import demo, sponge_v2

BASE = Path(__file__).resolve().parent
app = FastAPI(title="Build-AI", version="0.1.0")
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")

@app.get("/")
def home():
    return FileResponse(BASE / "static" / "index.html")

@app.get("/api/health")
def health():
    return {"status": "ok", "mode": "demo"}

@app.get("/api/demo")
def preview():
    return demo()

@app.post("/api/demo/export")
def export():
    return Response(sponge_v2(demo()), media_type="application/octet-stream",
                    headers={"Content-Disposition": 'attachment; filename="build-ai-demo.schem"'})
