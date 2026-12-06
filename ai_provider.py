"""Optional paid OpenAI Responses API. No ChatGPT session cookies or tokens."""
import json
import os
import urllib.request
import urllib.error
from architect import Plan, prompt_for
from provider_errors import ProviderError, InvalidPlanError

def configured():
    return bool(os.getenv("OPENAI_API_KEY") and os.getenv("BUILD_AI_ADMIN_TOKEN"))

def request_plan(description,size,height,previous=None):
    payload={"model":os.getenv("OPENAI_MODEL","gpt-5.4-mini"),
             "input":prompt_for(description,size,height,previous),
             "store":False,"max_output_tokens":16000,
             "text":{"format":{"type":"json_schema","name":"minecraft_plan","strict":True,
                               "schema":Plan.model_json_schema()}}}
    req=urllib.request.Request("https://api.openai.com/v1/responses",
        data=json.dumps(payload).encode(),headers={"Authorization":"Bearer "+os.environ["OPENAI_API_KEY"],
        "Content-Type":"application/json"},method="POST")
    try:
        with urllib.request.urlopen(req,timeout=150) as response:
            raw=response.read(2_000_001)
        if len(raw)>2_000_000: raise ValueError("Respuesta demasiado grande")
        result=json.loads(raw)
        if result.get("status")!="completed": raise ValueError("Respuesta incompleta")
        text="".join(c.get("text","") for item in result.get("output",[]) if item.get("type")=="message"
                     for c in item.get("content",[]) if c.get("type")=="output_text")
        plan=Plan.model_validate_json(text)
        if (plan.size,plan.height)!=(size,height): raise ValueError("Dimensiones incorrectas")
        return plan
    except (ValueError,KeyError):
        raise InvalidPlanError("OpenAI no devolvió un plano válido o completo.") from None
    except OSError:
        # Do not leak provider responses, prompts, API keys or authorization headers.
        raise ProviderError("No se pudo completar la solicitud a OpenAI; comprueba acceso, saldo y modelo.") from None
