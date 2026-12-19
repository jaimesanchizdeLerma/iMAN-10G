# -*- coding: utf-8 -*-
# =====================================================================
# iMAN MOBILE ENTERPRISE 10G - ECOSISTEMA SAAS LOCAL (BACKEND ÚNICO)
# Une: núcleo OMV, motor IA local gratuito (Ollama), enjambre multi-agente,
# GPT-10, XY-10, RAG vectorial local y panel web Liquid Glass.
# =====================================================================
import os
import sys
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

BASE_DIR = os.environ.get("IEC_HOME", os.path.dirname(os.path.abspath(__file__)))
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "datos")
WEB_DIR = os.path.join(BASE_DIR, "web")
if not os.path.isdir(WEB_DIR):
    WEB_DIR = os.path.join(PROJECT_DIR, "web")
os.makedirs(DATA_DIR, exist_ok=True)
sys.path.insert(0, BASE_DIR)

from core.omv_core import OMVNucleo, init_database
from core.motor_ia import MotorIA
from core import providers_ia
from core.motor_agentes import SwarmAgentes
from core.gpt10_engine import GPT10Engine
from core.xy10_engine import XY10Engine
from core.rag_local import RAGLocal

T_INICIO = time.time()
VERSION = "10.8.0"

# --- Configuración ---
def _cargar_config():
    cfg = {"modelo": "qwen2.5:3b", "puerto": 8000, "host": "127.0.0.1",
           "proveedor_activo": "ollama", "modelos_por_proveedor": {}, "claves": {}}
    try:
        p = os.path.join(BASE_DIR, "config.json")
        if os.path.exists(p):
            import json
            with open(p, "r", encoding="utf-8") as f:
                cfg.update(json.load(f))
    except Exception:
        pass
    return cfg

CONFIG = _cargar_config()

def _guardar_config():
    try:
        import json as _json
        with open(os.path.join(BASE_DIR, "config.json"), "w", encoding="utf-8") as f:
            _json.dump(CONFIG, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

omv = OMVNucleo()
ia = MotorIA(CONFIG)
swarm = SwarmAgentes(ia, omv)
gpt10 = GPT10Engine(DATA_DIR)
xy10 = XY10Engine(omv, DATA_DIR)
rag = RAGLocal(DATA_DIR)

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_database()
    omv.registrar_evento("ARRANQUE_ECOSISTEMA", "127.0.0.1")
    yield

app = FastAPI(title="iMAN Mobile Enterprise 10G - Ecosistema SaaS Local",
              version=VERSION, lifespan=lifespan)
app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")

# ----------------------------- MODELOS API -----------------------------
class ChatRequest(BaseModel):
    mensaje: str = Field(min_length=1, max_length=4000)
    sistema: str = Field(default="Eres el asistente del ecosistema SaaS local iMAN 10G. Responde en español, útil y conciso.", max_length=2000)

class DirectivaRequest(BaseModel):
    directiva: str = Field(min_length=3, max_length=4000)

class AltaRequest(BaseModel):
    nombre: str = Field(min_length=2, max_length=120)
    dni: str = Field(min_length=2, max_length=40)
    telefono: str = Field(min_length=6, max_length=15)
    tarifa: str = Field(default="iMAN 10G Holographic Mesh", max_length=100)

class AgenteRequest(BaseModel):
    tarea: str = Field(min_length=3, max_length=4000)

class XY10Request(BaseModel):
    capability_id: int
    payload: str = "{}"

class RAGIngestRequest(BaseModel):
    titulo: str = Field(min_length=1, max_length=160)
    texto: str = Field(min_length=10, max_length=12000)

# ----------------------------- INTERFAZ -----------------------------
@app.get("/", include_in_schema=False)
def index():
    return FileResponse(os.path.join(WEB_DIR, "index.html"))

@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    return Response(status_code=204)

# ----------------------------- SALUD Y SISTEMA -----------------------------
@app.get("/api/health")
def health():
    return {"estado": "OK", "version": VERSION, "uptime_s": int(time.time() - T_INICIO),
            "ia": ia.comprobar(), "modelo": CONFIG.get("modelo"), "puerto": CONFIG.get("puerto"),
            "proveedor": CONFIG.get("proveedor_activo", "ollama")}

@app.get("/api/sistema/estado")
def estado_sistema():
    st = omv.stats()
    return {
        "version": VERSION,
        "uptime_s": int(time.time() - T_INICIO),
        "ia_disponible": ia.comprobar(),
        "modelo_ia": CONFIG.get("modelo"),
        "modelos_locales": ia.listar_modelos(),
        "lineas_activas": st["lineas_activas"],
        "facturacion_euros": st["facturacion_euros"],
        "nodos_activos": st["nodos_activos"],
        "eventos_auditoria": st["eventos_auditoria"],
        "conversaciones_ia": st["conversaciones_ia"],
        "documentos_rag": rag.total(),
        "termodinamica": st["termodinamica"],
    }

@app.get("/api/capas")
def capas():
    return {"total": 140, "capas": omv.lista_capas()}

# ----------------------------- IA LOCAL -----------------------------
@app.post("/api/ia/chat")
def chat(req: ChatRequest):
    if not req.mensaje.strip():
        raise HTTPException(status_code=400, detail="Mensaje vacío.")
    res = ia.generar(req.mensaje, sistema=req.sistema)
    omv.guardar_conversacion(req.mensaje, res["respuesta"], res["modo"])
    gpt10.process_query(req.mensaje, res["respuesta"])
    return {"respuesta": res["respuesta"], "modelo": res["modelo"], "modo": res["modo"],
            "proveedor": res.get("proveedor", res["modo"]), "ok": res["ok"]}

@app.post("/api/ia/directiva")
def directiva(req: DirectivaRequest):
    res = ia.pensar(req.directiva)
    omv.registrar_evento("DIRECTIVA_ANALIZADA", "127.0.0.1")
    return {"respuesta": res["respuesta"], "modelo": res["modelo"], "modo": res["modo"]}

@app.get("/api/ia/modelos")
def modelos():
    return {"disponible": ia.comprobar(), "modelos": ia.listar_modelos(), "activo": CONFIG.get("modelo")}

# ----------------------------- ENJAMBRE MULTI-AGENTE -----------------------------
@app.post("/api/agentes/ejecutar")
def agentes_ejecutar(req: AgenteRequest):
    return swarm.ejecutar(req.tarea)

@app.get("/api/agentes/estado")
def agentes_estado():
    return {"eventos": omv.ultimos_eventos(20)}

# ----------------------------- NÚCLEO OMV -----------------------------
@app.post("/api/v1/suscriptores/alta", status_code=201)
def alta_suscriptor(req: AltaRequest):
    try:
        return omv.alta(req.nombre, req.dni, req.telefono, req.tarifa)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/v1/suscriptores/stats")
def stats_suscriptores():
    return omv.stats()

@app.get("/api/v1/suscriptores")
def listar_suscriptores():
    return {"suscriptores": omv.listar()}

@app.get("/api/v1/suscriptores/{telefono}")
def consultar_suscriptor(telefono: str):
    datos = omv.consultar(telefono)
    if not datos:
        raise HTTPException(status_code=404, detail="Terminal no localizado en los nodos de borde del OMV.")
    return datos

# ----------------------------- XY-10 -----------------------------
@app.get("/api/xy10/capacidades")
def xy10_listar(q: str = ""):
    return {"total": len(xy10.capacidades), "capacidades": xy10.listar(q)}

@app.post("/api/xy10/ejecutar")
def xy10_ejecutar(req: XY10Request):
    return xy10.execute_capability(req.capability_id, req.payload)

# ----------------------------- GPT-10 -----------------------------
@app.get("/api/gpt10/historial")
def gpt10_historial():
    return {"registros": gpt10.historial(20)}

# ----------------------------- RAG LOCAL -----------------------------
@app.post("/api/rag/ingestar")
def rag_ingestar(req: RAGIngestRequest):
    ok = rag.ingestar(req.texto, req.titulo)
    if not ok:
        raise HTTPException(status_code=400, detail="El texto debe tener al menos 10 caracteres.")
    return {"ok": True, "total_documentos": rag.total()}

@app.get("/api/rag/buscar")
def rag_buscar(q: str, k: int = 4):
    return {"resultados": rag.buscar(q, k)}

# ----------------------------- PROVEEDORES IA -----------------------------
class CambiarProveedorRequest(BaseModel):
    proveedor: str
    modelo: str = ""

@app.get("/api/ia/proveedores")
def proveedores_ia():
    out = []
    for p in providers_ia.PROVEEDORES:
        prov = {k: p[k] for k in ("id", "nombre", "gratis", "local", "nota", "clave_env")}
        prov["estado"] = providers_ia.estado_proveedor(p["id"], CONFIG)
        prov["modelo"] = (CONFIG.get("modelos_por_proveedor") or {}).get(p["id"], p["modelo"])
        prov["clave_necesaria"] = p.get("clave", False)
        prov["clave_presente"] = providers_ia.tiene_clave(p["id"], CONFIG)
        prov["base"] = p["base"]
        prov["modelos_recomendados"] = p.get("modelos_recomendados", [])
        out.append(prov)
    return {"activo": CONFIG.get("proveedor_activo", "ollama"), "proveedores": out}

@app.post("/api/ia/cambiar_proveedor")
def cambiar_proveedor(req: CambiarProveedorRequest):
    prov = providers_ia.get_proveedor(req.proveedor)
    if not prov:
        raise HTTPException(status_code=404, detail="Proveedor no reconocido.")
    CONFIG["proveedor_activo"] = prov["id"]
    if req.modelo:
        CONFIG.setdefault("modelos_por_proveedor", {})[prov["id"]] = req.modelo
        if prov["id"] == "ollama":
            CONFIG["modelo"] = req.modelo
    _guardar_config()
    modelo_act = (CONFIG.get("modelos_por_proveedor") or {}).get(prov["id"], prov["modelo"])
    return {"ok": True, "proveedor": prov["id"], "modelo": modelo_act,
            "estado": providers_ia.estado_proveedor(prov["id"], CONFIG)}

# ----------------------------- ARRANQUE -----------------------------
if __name__ == "__main__":
    import uvicorn
    print("=" * 62)
    print("  iMAN MOBILE ENTERPRISE 10G - ECOSISTEMA SAAS LOCAL v" + VERSION)
    print("=" * 62)
    print(f"  Panel web      : http://127.0.0.1:{CONFIG.get('puerto')}/")
    print(f"  API docs       : http://127.0.0.1:{CONFIG.get('puerto')}/docs")
    print(f"  IA local       : http://127.0.0.1:11434 (Ollama - {CONFIG.get('modelo')})")
    print(f"  Datos          : {DATA_DIR}")
    print("=" * 62)
    uvicorn.run("iec_backend:app", host=CONFIG.get("host", "127.0.0.1"),
                port=int(CONFIG.get("puerto", 8000)), reload=False)
