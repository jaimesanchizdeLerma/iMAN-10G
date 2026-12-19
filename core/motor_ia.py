# -*- coding: utf-8 -*-
# =====================================================================
# MOTOR IA MULTI-PROVEEDOR: usa el registro de proveedores gratuitos
# (core/providers_ia.py). Cadena de respaldo automática y modo fallback
# integrado para que el ecosistema funcione siempre, incluso sin red.
# =====================================================================
import time
from core import providers_ia as P


class MotorIA:
    def __init__(self, config=None):
        self.config = config or {}

    def proveedor_activo(self):
        return self.config.get("proveedor_activo") or P.DEFAULT_PROVEEDOR

    def comprobar(self, forzar=False) -> bool:
        """¿Hay algún proveedor de la cadena listo para responder?"""
        for pid in P.cadena_respaldo(self.config):
            if P.estado_proveedor(pid, self.config, forzar=forzar) == "ok":
                return True
        return False

    def listar_modelos(self) -> list:
        return P.modelos_instalados_ollama()

    def generar(self, prompt: str, sistema: str = "") -> dict:
        """Prueba cada proveedor de la cadena; si ninguno responde, fallback integrado."""
        for pid in P.cadena_respaldo(self.config):
            if P.estado_proveedor(pid, self.config) != "ok":
                continue
            res = P.chat(pid, self.config, sistema=sistema, mensaje=prompt)
            if res:
                return res
        return {"ok": False, "respuesta": self._fallback(prompt),
                "modelo": "fallback-embedded", "modo": "fallback_offline", "proveedor": "fallback"}

    def pensar(self, directiva: str) -> dict:
        sistema = ("Eres el analista jefe del ecosistema SaaS local iMAN 10G. "
                   "Desglosa la directiva en: objetivo, pasos concretos, riesgos y resultado esperado. "
                   "Responde en español, breve y estructurado.")
        return self.generar(directiva, sistema=sistema)

    # --- Respuesta integrada sin conexión ---
    def _fallback(self, p: str) -> str:
        low = p.lower()
        if any(k in low for k in ["código", "codigo", "python", "script", "programar", "app"]):
            return ("[Modo sin conexión] No hay proveedor IA disponible (Ollama apagado o claves vacías).\n"
                    "Para activar la IA gratuita local: 1) Ejecuta 'modelos.ps1' (o 'ollama pull qwen2.5:3b' y "
                    "'ollama pull qwen2.5-coder:3b'). También puedes añadir una clave gratuita en '.env' "
                    "(Groq, Gemini, OpenRouter...) y elegirla desde la pestaña 'IA y Proveedores'.")
        if any(k in low for k in ["alta", "línea", "linea", "suscriptor", "tarifa", "esim", "número", "movil", "movil"]):
            return ("[Modo sin conexión] El núcleo OMV está activo. Puedes dar de alta un suscriptor desde la "
                    "pestaña 'Líneas OMV' (POST /api/v1/suscriptores/alta), auditar números (GET /api/v1/suscriptores/{tel}) "
                    "y ver facturación y telemetría en el panel Sistema. Todo se guarda en datos/iman_singularity_core.db.")
        if any(k in low for k in ["agente", "tarea", "automat", "plan", "proyecto"]):
            return ("[Modo sin conexión] El enjambre multi-agente (Orquestador → Ejecutor → Auditor) está listo. "
                    "Puedes lanzar una tarea desde la pestaña 'Agentes'. Con un proveedor IA activo los agentes "
                    "razonan con LLM; sin conexión generan planes y auditorías básicas.")
        return ("[Modo sin conexión] Ecosistema iMAN 10G activo (backend, panel, base de datos y agentes). "
                "Para activar la IA gratuita: arranca Ollama (modelos.ps1) o añade una clave de Groq/Gemini/"
                "OpenRouter en '.env' y actívala en el panel 'IA y Proveedores'.")
