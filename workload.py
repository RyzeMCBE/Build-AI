"""Bound request bodies before JSON decoding and concurrent preview/export allocations."""
import threading
from starlette.responses import PlainTextResponse


class WorkloadLimits:
    def __init__(self,app):
        self.app=app
        self.allocations=threading.BoundedSemaphore(1)

    async def __call__(self,scope,receive,send):
        if scope["type"]!="http" or scope["method"]!="POST":
            return await self.app(scope,receive,send)
        body=bytearray()
        while True:
            message=await receive()
            if message["type"]=="http.disconnect": return
            chunk=message.get("body",b"")
            if len(body)+len(chunk)>256*1024:
                return await PlainTextResponse("Plano demasiado grande",413)(scope,receive,send)
            body.extend(chunk)
            if not message.get("more_body",False): break
        async def replay():
            nonlocal body
            if body is None: return await receive()
            data=bytes(body)
            body=None
            return {"type":"http.request","body":data,"more_body":False}
        path=scope["path"]
        expensive=path in {"/api/build","/api/export","/api/architect/preview","/api/architect/export",
                           "/api/studio/save-preview"} or path.startswith("/api/studio/projects/")
        if expensive and not self.allocations.acquire(False):
            return await PlainTextResponse("Otra vista se está preparando",429)(scope,replay,send)
        try:
            await self.app(scope,replay,send)
        finally:
            if expensive: self.allocations.release()
