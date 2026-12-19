# -*- coding: utf-8 -*-
# =====================================================================
# REGISTRO MULTI-PROVEEDOR DE IA (todas gratuitas por defecto)
# Todos los proveedores usan la API compatible con OpenAI (chat/completions).
# Cadena de respaldo automática: Ollama local -> Groq -> Gemini ->
# OpenRouter -> HuggingFace -> Together -> DeepSeek -> fallback integrado.
# Las claves NUNCA van en el código: se leen de config.json o del fichero .env.
# =====================================================================
import os
import time
import httpx

DEFAULT_PROVEEDOR = "ollama"

PROVEEDORES = [
    {
        "id": "ollama",
        "nombre": "Ollama Local (gratis, 100% offline)",
        "base": "http://127.0.0.1:11434/v1",
        "modelo": "qwen2.5:3b",
        "clave": False,
        "clave_env": "",
        "gratis": True,
        "local": True,
        "nota": "Modelos abiertos en tu equipo, sin nube: qwen2.5 y qwen2.5-coder (0.5b-32b), llama3, etc.",
        "modelos_recomendados": ["qwen2.5:3b", "qwen2.5:1.5b", "qwen2.5:0.5b",
                                 "qwen2.5-coder:3b", "qwen2.5-coder:1.5b", "qwen2.5-coder:0.5b",
                                 "qwen2.5-coder:7b", "qwen2.5-coder:14b", "qwen2.5-coder:32b", "llama3"],
    },
    {
        "id": "groq",
        "nombre": "Groq Cloud (gratis, muy rápido)",
        "base": "https://api.groq.com/openai/v1",
        "modelo": "llama-3.1-8b-instant",
        "clave": True,
        "clave_env": "GROQ_API_KEY",
        "gratis": True,
        "local": False,
        "nota": "Sin tarjeta. Límites (org, 2026): llama-3.1-8b-instant 14.400 req/dia / 500k tokens/dia; llama-3.3-70b-versatile 1.000 req/dia / 100k tokens/dia.",
        "modelos_recomendados": ["llama-3.1-8b-instant", "llama-3.3-70b-versatile",
                                 "meta-llama/llama-4-scout-17b-16e-instruct",
                                 "moonshotai/kimi-k2-instruct", "qwen/qwen3-32b",
                                 "openai/gpt-oss-120b", "openai/gpt-oss-20b", "groq/compound", "groq/compound-mini"],
    },
    {
        "id": "gemini",
        "nombre": "Google Gemini (gratis)",
        "base": "https://generativelanguage.googleapis.com/v1beta/openai/",
        "modelo": "gemini-3.7-flash",
        "clave": True,
        "clave_env": "GEMINI_API_KEY",
        "gratis": True,
        "local": False,
        "nota": "Clave gratuita desde Google AI Studio (aistudio.google.com/apikey). Compatible con OpenAI.",
        "modelos_recomendados": ["gemini-3.7-flash", "gemini-2.5-flash-image", "gemini-3-pro-image-preview", "gemini-embedding-001"],
    },
    {
        "id": "openrouter",
        "nombre": "OpenRouter (modelos :free)",
        "base": "https://openrouter.ai/api/v1",
        "modelo": "nvidia/nemotron-3-super-120b-a12b:free",
        "clave": True,
        "clave_env": "OPENROUTER_API_KEY",
        "gratis": True,
        "local": False,
        "nota": "430+ modelos; los ':free' son gratuitos (catalogo verificado en vivo).",
        "modelos_recomendados": ["nvidia/nemotron-3-super-120b-a12b:free",
                                 "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free",
                                 "nvidia/nemotron-3.5-lightning:free",
                                 "google/gemma-4-26b-a4b-it:free",
                                 "liquid/lfm-2.5-2.6b:free",
                                 "thinkingmachines/inkling:free",
                                 "poolside/laguna-s-2.1:free",
                                 "nex-agi/nex-n2.5-mini:free"],
    },
    {
        "id": "huggingface",
        "nombre": "HuggingFace Inference Providers",
        "base": "https://router.huggingface.co/v1",
        "modelo": "openai/gpt-oss-120b",
        "clave": True,
        "clave_env": "HF_TOKEN",
        "gratis": True,
        "local": False,
        "nota": "Router OpenAI-compatible con free tier generoso. Token gratis en huggingface.co/settings/tokens.",
        "modelos_recomendados": ["openai/gpt-oss-120b", "black-forest-labs/FLUX.1-dev"],
    },
    {
        "id": "together",
        "nombre": "Together AI (free)",
        "base": "https://api.together.ai/v1",
        "modelo": "Prism-ML/Ternary-Bonsai-27B",
        "clave": True,
        "clave_env": "TOGETHER_API_KEY",
        "gratis": True,
        "local": False,
        "nota": "Catálogo con modelos marcados como Free (p. ej. Prism-ML/Ternary-Bonsai-27B).",
        "modelos_recomendados": ["Prism-ML/Ternary-Bonsai-27B"],
    },
    {
        "id": "deepseek",
        "nombre": "DeepSeek (de pago, muy barato)",
        "base": "https://api.deepseek.com",
        "modelo": "deepseek-v4-flash",
        "clave": True,
        "clave_env": "DEEPSEEK_API_KEY",
        "gratis": False,
        "local": False,
        "nota": "No gratuito pero de coste insignificante. Clave en platform.deepseek.com.",
        "modelos_recomendados": ["deepseek-v4-flash", "deepseek-v4-pro"],
    },
]

_cache_estado = {}


def _cargar_claves(config):
    """Claves desde config['claves'] y variables de entorno / fichero .env."""
    cfg_claves = (config or {}).get("claves", {}) or {}
    env = {}
    base = os.environ.get("IEC_HOME", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    try:
        p = os.path.join(base, ".env")
        if os.path.exists(p):
            with open(p, "r", encoding="utf-8") as f:
                for linea in f:
                    linea = linea.strip()
                    if linea and not linea.startswith("#") and "=" in linea:
                        k, v = linea.split("=", 1)
                        env[k.strip()] = v.strip().strip('"').strip("'")
    except Exception:
        pass
    return cfg_claves, env


def get_proveedor(pid):
    return next((p for p in PROVEEDORES if p["id"] == pid), None)


def _clave_de(prov, config):
    cfg, env = _cargar_claves(config)
    var = prov.get("clave_env", "")
    return env.get(var) or os.environ.get(var) or cfg.get(prov["id"]) or cfg.get(var) or ""


def tiene_clave(pid, config):
    prov = get_proveedor(pid)
    if not prov or not prov.get("clave"):
        return True
    return bool(_clave_de(prov, config))


def estado_proveedor(pid, config, forzar=False):
    prov = get_proveedor(pid)
    if not prov:
        return "desconocido"
    ahora = time.time()
    c = _cache_estado.get(pid)
    if c and not forzar and (ahora - c[0]) < 30:
        return c[1]
    if not tiene_clave(pid, config):
        _cache_estado[pid] = (ahora, "sin_clave")
        return "sin_clave"
    url = prov["base"].rstrip("/") + "/models"
    headers = {}
    clave = _clave_de(prov, config)
    if prov.get("clave") and clave:
        headers["Authorization"] = "Bearer " + clave
    try:
        r = httpx.get(url, headers=headers, timeout=4)
        if r.status_code == 200:
            _cache_estado[pid] = (ahora, "ok"); return "ok"
        if r.status_code in (401, 403):
            _cache_estado[pid] = (ahora, "clave_invalida"); return "clave_invalida"
        _cache_estado[pid] = (ahora, "error"); return "error"
    except Exception:
        _cache_estado[pid] = (ahora, "sin_conexion"); return "sin_conexion"


def cadena_respaldo(config):
    activo = (config or {}).get("proveedor_activo") or DEFAULT_PROVEEDOR
    return [activo] + [p["id"] for p in PROVEEDORES if p["id"] != activo]


def chat(pid, config, modelo=None, sistema="", mensaje="", timeout=180):
    prov = get_proveedor(pid)
    if not prov or not tiene_clave(pid, config):
        return None
    clave = _clave_de(prov, config)
    if prov.get("clave") and not clave:
        return None
    m = modelo or ((config or {}).get("modelos_por_proveedor") or {}).get(pid) or prov["modelo"]
    url = prov["base"].rstrip("/") + "/chat/completions"
    headers = {"Content-Type": "application/json"}
    if clave:
        headers["Authorization"] = "Bearer " + clave
    if pid == "openrouter":
        headers["HTTP-Referer"] = "http://127.0.0.1:8000"
        headers["X-Title"] = "iMAN 10G Ecosistema SaaS Local"
    payload = {"model": m, "messages": [], "temperature": 0.7, "stream": False}
    if sistema:
        payload["messages"].append({"role": "system", "content": sistema})
    payload["messages"].append({"role": "user", "content": mensaje})
    try:
        r = httpx.post(url, json=payload, headers=headers, timeout=timeout)
        if r.status_code == 200:
            j = r.json()
            contenido = (j.get("choices") or [{}])[0].get("message", {}).get("content", "")
            if contenido:
                return {"ok": True, "respuesta": contenido.strip(),
                        "modelo": j.get("model", m), "proveedor": pid, "modo": pid}
    except Exception:
        return None
    return None


def modelos_instalados_ollama():
    try:
        r = httpx.get("http://127.0.0.1:11434/api/tags", timeout=3)
        if r.status_code == 200:
            return [m.get("name", "") for m in r.json().get("models", [])]
    except Exception:
        pass
    return []
