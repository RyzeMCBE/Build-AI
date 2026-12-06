"""Private single-owner CLI workflow. Never read or transfer account credentials."""
import json
import os
import signal
import time
import subprocess
import tempfile
import logging
from pathlib import Path
from architect import KINDS, Plan, prompt_for
from provider_errors import ProviderError, InvalidPlanError

def configured():
    path=os.getenv("BUILD_STUDIO_CODEX")
    return bool(path and os.path.isabs(path) and os.access(path,os.X_OK)
                and os.getenv("BUILD_STUDIO_PASSWORD")
                and (os.geteuid()!=0 or os.getenv("BUILD_STUDIO_ROOT_CLI")=="1"))

def request_plan(description,size,height,previous=None,cancel=None):
    if not configured():
        raise ProviderError("El motor detallado no está configurado.")
    # Small portable strict output schema; stricter limits are checked by Plan.
    xyz={"type":"array","items":{"type":"integer"}}
    operation={"type":"object","additionalProperties":False,
        "properties":{"kind":{"type":"string","enum":list(KINDS)},
                      "start":xyz,"end":xyz,"block":{"type":"integer"}},
        "required":["kind","start","end","block"]}
    schema={"type":"object","additionalProperties":False,
        "properties":{"title":{"type":"string"},"size":{"type":"integer"},"height":{"type":"integer"},
                      "operations":{"type":"array","items":operation}},
        "required":["title","size","height","operations"]}
    with tempfile.TemporaryDirectory(prefix="studio-") as directory:
        folder=Path(directory)
        schema_path=folder/"schema.json"
        schema_path.write_text(json.dumps(schema),encoding="utf-8")
        output=folder/"plan.json"
        prompt=prompt_for(description,size,height,previous)
        prompt+="\nProduce solo datos JSON. No uses herramientas, archivos, shell, red ni otros servicios. No ejecutes acciones. Verifica coordenadas y presupuesto."
        env={k:v for k,v in os.environ.items() if k in ("HOME","PATH","LANG","LC_ALL","CODEX_HOME","SSL_CERT_FILE","SSL_CERT_DIR")}
        args=[os.environ["BUILD_STUDIO_CODEX"],"-a","never","exec",
              "--sandbox","read-only","--skip-git-repo-check","--ephemeral",
              "--ignore-user-config","--disable","shell_tool","--disable","unified_exec",
              "--disable","apps","-c",'web_search="disabled"',
              "-c",'model_reasoning_effort="medium"',
              "--output-schema",str(schema_path),"--output-last-message",str(output),"-"]
        try:
            with subprocess.Popen(args,cwd=folder,env=env,stdin=subprocess.PIPE,
                     stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                     start_new_session=True,text=True) as proc:
                try:
                    deadline=time.monotonic()+300
                    while True:
                        if cancel is not None and cancel.is_set():
                            os.killpg(proc.pid,signal.SIGKILL)
                            proc.communicate()
                            raise InterruptedError()
                        try:
                            proc.communicate(prompt,timeout=1)
                            break
                        except subprocess.TimeoutExpired:
                            prompt=None
                            if time.monotonic()>=deadline: raise
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid,signal.SIGKILL)
                    proc.communicate()
                    raise ProviderError("Codex agotó el tiempo máximo de 300 segundos. Intenta una descripción más acotada.") from None
                if proc.returncode!=0 or not output.is_file():
                    logging.getLogger(__name__).warning("CLI generation failed (exit=%s)",proc.returncode)
                    raise ProviderError(f"Codex no completó el plano (código de salida: {proc.returncode}). Comprueba su sesión y límites en la VPS.")
            if output.stat().st_size>180000:
                raise ValueError("large result")
            plan=Plan.model_validate_json(output.read_text(encoding="utf-8"))
            if (plan.size,plan.height)!=(size,height):
                raise ValueError("wrong dimensions")
            return plan
        except InterruptedError:
            raise
        except ValueError:
            raise InvalidPlanError("Codex devolvió un plano inválido: formato, dimensiones o límites incorrectos.") from None
        except OSError:
            raise ProviderError("No se pudo iniciar o leer la respuesta de Codex en la VPS.") from None
